#include "usb_midi_host.h"
#include "launchpad_legacy.h"
#include "config.h"
#include "bench_profile.h"
#include "shift_bus.h"
#include <algorithm>
#include <array>
#include <atomic>
#include <cstring>
#include <cstddef>
#include "esp_intr_alloc.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "usb/usb_host.h"

namespace {
const char* TAG = "usb_midi";
constexpr int kTxQueueLength = 256;
constexpr int kClientEvents = 8;

struct MidiPacket { uint8_t b[4]; };

struct State {
  usb_host_client_handle_t client = nullptr;
  usb_device_handle_t device = nullptr;
  usb_transfer_t* in_xfer = nullptr;
  usb_transfer_t* out_xfer = nullptr;
  QueueHandle_t tx_queue = nullptr;
  usb_midi_host::MidiCallback callback = nullptr;
  uint8_t pending_address = 0;
  uint8_t interface_number = 0xff;
  uint8_t alternate_setting = 0;
  uint8_t ep_in = 0;
  uint8_t ep_out = 0;
  uint16_t in_mps = 0;
  uint16_t out_mps = 0;
  std::atomic<bool> ready{false};
  std::atomic<bool> out_busy{false};
  std::atomic<bool> close_requested{false};
  std::atomic<bool> host_installed{false};
  std::atomic<bool> client_registered{false};
  std::atomic<bool> overcurrent{false};
  std::atomic<uint16_t> vid{0};
  std::atomic<uint16_t> pid{0};
} g;

bool is_midi_data_endpoint(const usb_ep_desc_t* ep) {
  const uint8_t type = ep->bmAttributes & USB_BM_ATTRIBUTES_XFERTYPE_MASK;
  // Certains Launchpad Legacy déclarent leurs endpoints USB-MIDI en
  // Interrupt plutôt qu'en Bulk. La pile ESP-IDF accepte les deux types.
  return type == USB_BM_ATTRIBUTES_XFER_BULK ||
         type == USB_BM_ATTRIBUTES_XFER_INT;
}

bool find_midi_streaming(const usb_config_desc_t* cfg) {
  const uint8_t* p = cfg->val;
  const uint8_t* end = p + cfg->wTotalLength;
  bool in_midi = false;
  uint8_t candidate_if = 0xff, candidate_alt = 0;
  uint8_t ep_in = 0, ep_out = 0;
  uint16_t in_mps = 0, out_mps = 0;

  while (p + 2 <= end) {
    const auto* std_desc = reinterpret_cast<const usb_standard_desc_t*>(p);
    if (std_desc->bLength < 2 || p + std_desc->bLength > end) break;
    if (std_desc->bDescriptorType == USB_B_DESCRIPTOR_TYPE_INTERFACE &&
        std_desc->bLength >= sizeof(usb_intf_desc_t)) {
      const auto* itf = reinterpret_cast<const usb_intf_desc_t*>(p);
      if (in_midi && ep_in && ep_out) break;
      in_midi = itf->bInterfaceClass == USB_CLASS_AUDIO &&
                itf->bInterfaceSubClass == 0x03;  // MIDIStreaming
      if (in_midi) {
        candidate_if = itf->bInterfaceNumber;
        candidate_alt = itf->bAlternateSetting;
        ep_in = ep_out = 0;
        in_mps = out_mps = 0;
      }
    } else if (in_midi && std_desc->bDescriptorType == USB_B_DESCRIPTOR_TYPE_ENDPOINT &&
               std_desc->bLength >= sizeof(usb_ep_desc_t)) {
      const auto* ep = reinterpret_cast<const usb_ep_desc_t*>(p);
      if (is_midi_data_endpoint(ep)) {
        const uint16_t mps = USB_EP_DESC_GET_MPS(ep);
        if (ep->bEndpointAddress & USB_B_ENDPOINT_ADDRESS_EP_DIR_MASK) {
          ep_in = ep->bEndpointAddress; in_mps = mps;
        } else {
          ep_out = ep->bEndpointAddress; out_mps = mps;
        }
      }
    }
    p += std_desc->bLength;
  }

  if (candidate_if == 0xff || !ep_in || !ep_out || !in_mps || !out_mps)
    return false;
  g.interface_number = candidate_if;
  g.alternate_setting = candidate_alt;
  g.ep_in = ep_in; g.ep_out = ep_out;
  g.in_mps = in_mps; g.out_mps = out_mps;
  return true;
}

void in_transfer_cb(usb_transfer_t* t) {
  if (t->status == USB_TRANSFER_STATUS_COMPLETED && g.ready.load()) {
    const int n = t->actual_num_bytes - (t->actual_num_bytes % 4);
    for (int i = 0; i < n; i += 4) {
      const uint8_t status = t->data_buffer[i + 1];
      if (status && g.callback) g.callback(status, t->data_buffer[i + 2], t->data_buffer[i + 3]);
    }
  }
  if (g.ready.load() && !g.close_requested.load()) {
    t->num_bytes = int(g.in_mps);
    const esp_err_t err = usb_host_transfer_submit(t);
    if (err != ESP_OK) ESP_LOGW(TAG, "re-soumission IN impossible: %s", esp_err_to_name(err));
  }
}

void out_transfer_cb(usb_transfer_t*) { g.out_busy.store(false); }

void release_device() {
  g.ready.store(false);
  g.close_requested.store(true);
  if (g.device) {
    if (g.interface_number != 0xff) {
      const esp_err_t r = usb_host_interface_release(g.client, g.device, g.interface_number);
      if (r != ESP_OK && r != ESP_ERR_NOT_FOUND)
        ESP_LOGW(TAG, "release interface: %s", esp_err_to_name(r));
    }
    const esp_err_t c = usb_host_device_close(g.client, g.device);
    if (c != ESP_OK) ESP_LOGW(TAG, "close device: %s", esp_err_to_name(c));
  }
  usb_host_transfer_free(g.in_xfer); usb_host_transfer_free(g.out_xfer);
  g.in_xfer = g.out_xfer = nullptr;
  g.device = nullptr;
  g.interface_number = 0xff;
  g.ep_in = g.ep_out = 0;
  g.in_mps = g.out_mps = 0;
  g.vid.store(0); g.pid.store(0);
  g.out_busy.store(false);
  g.close_requested.store(false);
  xQueueReset(g.tx_queue);
  ESP_LOGI(TAG, "Launchpad déconnecté");
}

bool product_is_launchpad(usb_device_handle_t device, uint16_t pid) {
  usb_device_info_t info{};
  if (usb_host_device_info(device, &info) != ESP_OK) return false;
  // PIDs constatés pour Launchpad Mini Legacy. Le test par chaîne reste
  // prioritaire afin de tolérer les variantes de firmware Novation.
  const bool known_legacy_pid = pid == 0x0036 || pid == 0x0037;
  if (!info.str_desc_product) return known_legacy_pid;
  const usb_str_desc_t* str = info.str_desc_product;
  const int chars = std::max(0, (int(str->bLength) - 2) / 2);
  constexpr char kNeedle[] = "launchpad";
  int matched = 0;
  for (int i = 0; i < chars; ++i) {
    char ch = char(str->wData[i] & 0xffu);
    if (ch >= 'A' && ch <= 'Z') ch = char(ch - 'A' + 'a');
    if (ch == kNeedle[matched]) {
      if (++matched == int(sizeof(kNeedle) - 1)) return true;
    } else {
      matched = (ch == kNeedle[0]) ? 1 : 0;
    }
  }
  return known_legacy_pid;
}

bool open_device(uint8_t address) {
  if (g.device) return false;
  if (usb_host_device_open(g.client, address, &g.device) != ESP_OK) return false;

  const usb_device_desc_t* desc = nullptr;
  if (usb_host_get_device_descriptor(g.device, &desc) != ESP_OK || !desc) {
    release_device(); return false;
  }
  g.vid.store(desc->idVendor); g.pid.store(desc->idProduct);
  if (desc->idVendor != launchpad_legacy::kNovationVendorId || !product_is_launchpad(g.device, desc->idProduct)) {
    ESP_LOGI(TAG, "USB ignoré: périphérique non Launchpad VID=%04x PID=%04x",
             desc->idVendor, desc->idProduct);
    release_device(); return false;
  }

  const usb_config_desc_t* cfg = nullptr;
  if (usb_host_get_active_config_descriptor(g.device, &cfg) != ESP_OK || !cfg ||
      !find_midi_streaming(cfg)) {
    ESP_LOGW(TAG, "Novation détecté mais interface USB-MIDI introuvable");
    release_device(); return false;
  }
  if (usb_host_interface_claim(g.client, g.device, g.interface_number,
                               g.alternate_setting) != ESP_OK) {
    release_device(); return false;
  }

  if (usb_host_transfer_alloc(g.in_mps, 0, &g.in_xfer) != ESP_OK ||
      usb_host_transfer_alloc(g.out_mps, 0, &g.out_xfer) != ESP_OK) {
    release_device(); return false;
  }
  g.in_xfer->device_handle = g.device;
  g.in_xfer->bEndpointAddress = g.ep_in;
  g.in_xfer->callback = in_transfer_cb;
  g.in_xfer->context = nullptr;
  g.in_xfer->num_bytes = g.in_mps;

  g.out_xfer->device_handle = g.device;
  g.out_xfer->bEndpointAddress = g.ep_out;
  g.out_xfer->callback = out_transfer_cb;
  g.out_xfer->context = nullptr;

  g.close_requested.store(false);
  g.ready.store(true);
  if (usb_host_transfer_submit(g.in_xfer) != ESP_OK) {
    release_device(); return false;
  }
  ESP_LOGI(TAG, "Launchpad USB-MIDI prêt VID=%04x PID=%04x, IF=%u, IN=%02x OUT=%02x",
           desc->idVendor, desc->idProduct, g.interface_number, g.ep_in, g.ep_out);
  return true;
}

void pump_tx() {
  if (!g.ready.load() || !g.out_xfer || g.out_busy.load()) return;
  const int max_packets = std::max(1, int(g.out_mps) / 4);
  int count = 0;
  MidiPacket packet{};
  while (count < max_packets && xQueueReceive(g.tx_queue, &packet, 0) == pdTRUE) {
    std::memcpy(g.out_xfer->data_buffer + count * 4, packet.b, 4);
    ++count;
  }
  if (!count) return;
  g.out_xfer->num_bytes = count * 4;
  g.out_busy.store(true);
  const esp_err_t err = usb_host_transfer_submit(g.out_xfer);
  if (err != ESP_OK) {
    g.out_busy.store(false);
    ESP_LOGW(TAG, "transfert OUT impossible: %s", esp_err_to_name(err));
  }
}

void client_event_cb(const usb_host_client_event_msg_t* event, void*) {
  if (event->event == USB_HOST_CLIENT_EVENT_NEW_DEV) {
    if (!g.device) g.pending_address = event->new_dev.address;
  } else if (event->event == USB_HOST_CLIENT_EVENT_DEV_GONE) {
    if (event->dev_gone.dev_hdl == g.device) g.close_requested.store(true);
  }
}

void host_daemon_task(void* parent) {
  usb_host_config_t cfg{};
  cfg.skip_phy_setup = false;
  cfg.intr_flags = ESP_INTR_FLAG_LEVEL1;
  const esp_err_t err = usb_host_install(&cfg);
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "installation USB Host impossible: %s", esp_err_to_name(err));
    g.host_installed.store(false);
    xTaskNotifyGive(reinterpret_cast<TaskHandle_t>(parent));
    vTaskDelete(nullptr);
    return;
  }
  g.host_installed.store(true);
  xTaskNotifyGive(reinterpret_cast<TaskHandle_t>(parent));
  while (true) {
    uint32_t flags = 0;
    const esp_err_t r = usb_host_lib_handle_events(portMAX_DELAY, &flags);
    if (r != ESP_OK && r != ESP_ERR_TIMEOUT) ESP_LOGW(TAG, "host events: %s", esp_err_to_name(r));
    if (flags & USB_HOST_LIB_EVENT_FLAGS_NO_CLIENTS) usb_host_device_free_all();
  }
}

void client_task(void* parent) {
  usb_host_client_config_t cfg{};
  cfg.is_synchronous = false;
  cfg.max_num_event_msg = kClientEvents;
  cfg.async.client_event_callback = client_event_cb;
  cfg.async.callback_arg = nullptr;
  const esp_err_t registered = usb_host_client_register(&cfg, &g.client);
  g.client_registered.store(registered == ESP_OK);
  xTaskNotifyGive(reinterpret_cast<TaskHandle_t>(parent));
  if (registered != ESP_OK) {
    ESP_LOGE(TAG, "enregistrement client USB-MIDI impossible: %s",
             esp_err_to_name(registered));
    vTaskDelete(nullptr);
    return;
  }

  while (true) {
    usb_host_client_handle_events(g.client, pdMS_TO_TICKS(1));
    shift_bus::InputSnapshot io{};
    shift_bus::copy_inputs(io);
    const int oc_byte = hw::kPatchInputOffset + hw::USB_OC_PATCH_SPARE_BIT / 8;
    const int oc_bit = hw::USB_OC_PATCH_SPARE_BIT % 8;
    const bool oc_active = ((io[std::size_t(oc_byte)] >> oc_bit) & 1u) == 0;
    if (oc_active && !g.overcurrent.exchange(true)) {
      ESP_LOGE(TAG, "surintensité USB: VBUS coupé et verrouillé jusqu'au redémarrage");
      shift_bus::update_aux(hw::AUX_USB_VBUS_EN, 0);
      g.close_requested.store(true);
    }
    if (g.close_requested.load() && g.device) release_device();
    if (g.pending_address && !g.device) {
      const uint8_t addr = g.pending_address;
      g.pending_address = 0;
      open_device(addr);
    }
    pump_tx();
  }
}
}  // namespace

namespace usb_midi_host {

void init(MidiCallback callback) {
  g.callback = callback;
  g.tx_queue = xQueueCreate(kTxQueueLength, sizeof(MidiPacket));
  configASSERT(g.tx_queue != nullptr);
}

void start() {
  if (!BENCH_USB_ARMED) {
    shift_bus::update_aux(hw::AUX_USB_VBUS_EN, 0);
    ESP_LOGW(TAG, "BANC: VBUS interdit tant que le retour OC et le limiteur ne sont pas verifies");
    return;
  }
  shift_bus::flush();
  shift_bus::InputSnapshot pre{}; shift_bus::copy_inputs(pre);
  if ((pre[32] & 0x10u)==0) { ESP_LOGE(TAG,"BANC: OC actif avant demarrage USB"); return; }
  // Séquence sûre : VBUS reste coupé jusqu'à ce que le contrôleur Host ET le
  // client MIDI soient prêts. Ainsi /OC est surveillé dès la mise sous tension
  // du Launchpad et aucun événement NEW_DEV ne peut être perdu avant
  // l'enregistrement du client.
  g.overcurrent.store(false);
  g.client_registered.store(false);
  shift_bus::update_aux(hw::AUX_USB_VBUS_EN, 0);

  const TaskHandle_t parent = xTaskGetCurrentTaskHandle();
  const BaseType_t host_ok = xTaskCreatePinnedToCore(
      host_daemon_task, "usb_host", 4096, parent, 5, nullptr, 1);
  if (host_ok != pdPASS) {
    ESP_LOGE(TAG, "création tâche USB Host impossible");
    return;
  }
  if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(1500)) == 0 || !g.host_installed.load()) {
    ESP_LOGE(TAG, "USB Host non disponible; Launchpad désactivé");
    return;
  }

  const BaseType_t client_ok = xTaskCreatePinnedToCore(
      client_task, "usb_midi", 6144, parent, 8, nullptr, 1);
  if (client_ok != pdPASS) {
    ESP_LOGE(TAG, "création client USB-MIDI impossible");
    return;
  }
  if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(1500)) == 0 || !g.client_registered.load()) {
    ESP_LOGE(TAG, "client USB-MIDI non disponible; VBUS maintenu coupé");
    return;
  }

  // Le 5 V du port USB-A passe par un TPS2051B. AUX3 l'active sans
  // consommer GPIO42, conservé pour la future entrée MIDI UART.
  if (g.overcurrent.load()) { ESP_LOGE(TAG,"BANC: OC verrouille"); return; }
  shift_bus::update_aux(hw::AUX_USB_VBUS_EN, hw::AUX_USB_VBUS_EN);
  ESP_LOGI(TAG, "port USB Host alimenté, attente du Launchpad");
}

bool connected() { return g.ready.load(std::memory_order_acquire); }
bool overcurrent() { return g.overcurrent.load(std::memory_order_acquire); }
uint16_t vendor_id() { return g.vid.load(); }
uint16_t product_id() { return g.pid.load(); }

bool send(uint8_t status, uint8_t data1, uint8_t data2) {
  if (!connected()) return false;
  MidiPacket p{{launchpad_legacy::usb_midi_cin(status), status, data1, data2}};
  return xQueueSend(g.tx_queue, &p, 0) == pdTRUE;
}

}  // namespace usb_midi_host

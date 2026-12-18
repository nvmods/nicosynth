// USB MIDI 1.0 host, one class-compliant device, no hub. Device is not
// authenticated by a vendor whitelist: keyboard with IN only is allowed.
#include "usb_midi.hpp"
#include "pins.hpp"
#include "usb/usb_host.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_intr_alloc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <atomic>
namespace {
constexpr char TAG[]="ns_usb";
usb_host_client_handle_t client=nullptr;
usb_device_handle_t dev=nullptr;
usb_transfer_t* in=nullptr;
uint8_t pending=0,iface=0xff,alt=0,ep=0;
uint16_t mps=0;bool claimed=false,inFlight=false,closing=false;
std::atomic<bool> ready{false},overcurrent{false},hostOk{false},clientOk{false};
usbmidi::Receive receive=nullptr;usbmidi::Lost lost=nullptr;
bool findIn(const usb_config_desc_t* cfg){
 const uint8_t* p=cfg->val,*end=p+cfg->wTotalLength;
 bool streaming=false;iface=0xff;ep=0;mps=0;
 while(p+2<=end){
  if(p[0]<2||p+p[0]>end)break;
  if(p[1]==USB_B_DESCRIPTOR_TYPE_INTERFACE&&p[0]>=sizeof(usb_intf_desc_t)){
   auto* d=reinterpret_cast<const usb_intf_desc_t*>(p);
   // MIDI 1.0 streaming uses protocol 0; avoid interpreting MIDI 2 UMP.
   streaming=d->bInterfaceClass==1&&d->bInterfaceSubClass==3&&d->bInterfaceProtocol==0;
   if(streaming){iface=d->bInterfaceNumber;alt=d->bAlternateSetting;}
  }else if(streaming&&p[1]==USB_B_DESCRIPTOR_TYPE_ENDPOINT&&p[0]>=sizeof(usb_ep_desc_t)){
   auto* d=reinterpret_cast<const usb_ep_desc_t*>(p);
   int type=d->bmAttributes&USB_BM_ATTRIBUTES_XFERTYPE_MASK;
   if((d->bEndpointAddress&0x80)&&(type==USB_BM_ATTRIBUTES_XFER_BULK||type==USB_BM_ATTRIBUTES_XFER_INT)){
    ep=d->bEndpointAddress;mps=USB_EP_DESC_GET_MPS(d);if(mps>=4)return true;
   }
  }p+=p[0];
 }return false;
}
void markClose(){if(!closing){closing=true;if(ready.exchange(false)&&lost)lost();}}
void callback(usb_transfer_t* t){
 inFlight=false;
 if(t->status==USB_TRANSFER_STATUS_COMPLETED&&!closing&&ready.load()){
  for(int i=0;i+3<t->actual_num_bytes;i+=4){
   const uint8_t* b=t->data_buffer+i;const uint8_t cin=b[0]&15,status=b[1];
   // Cable 0, channel voice note / CC / bend only. No SysEx, no UMP.
   if((b[0]>>4)==0&&(cin==8||cin==9||cin==11||cin==14)&&status>=0x80&&status<0xf0&&b[2]<128&&b[3]<128&&receive)receive(status,b[2],b[3]);
  }
  t->num_bytes=mps;if(usb_host_transfer_submit(t)==ESP_OK)inFlight=true;else markClose();
 }else if(!closing)markClose();
}
void beginClose(){
 if(!dev)return;
 if(inFlight){usb_host_endpoint_halt(dev,ep);usb_host_endpoint_flush(dev,ep);}
}
void finishClose(){
 if(inFlight)return;
 if(in){usb_host_transfer_free(in);in=nullptr;}
 if(claimed){usb_host_interface_release(client,dev,iface);claimed=false;}
 if(dev)usb_host_device_close(client,dev);
 dev=nullptr;iface=0xff;ep=0;closing=false;
}
bool openDev(uint8_t addr){
 if(usb_host_device_open(client,addr,&dev)!=ESP_OK)return false;
 const usb_config_desc_t* cfg=nullptr;
 if(usb_host_get_active_config_descriptor(dev,&cfg)!=ESP_OK||!cfg||!findIn(cfg)||
    usb_host_interface_claim(client,dev,iface,alt)!=ESP_OK){markClose();return false;}
 claimed=true;
 if(usb_host_transfer_alloc(mps,0,&in)!=ESP_OK){markClose();return false;}
 in->device_handle=dev;in->bEndpointAddress=ep;in->num_bytes=mps;in->callback=callback;in->context=nullptr;
 ready=true;
 if(usb_host_transfer_submit(in)!=ESP_OK){markClose();return false;}
 inFlight=true;ESP_LOGI(TAG,"USB MIDI 1.0 connected IN 0x%02x",ep);return true;
}
void event(const usb_host_client_event_msg_t* e,void*){
 if(e->event==USB_HOST_CLIENT_EVENT_NEW_DEV&&!dev)pending=e->new_dev.address;
 if(e->event==USB_HOST_CLIENT_EVENT_DEV_GONE&&e->dev_gone.dev_hdl==dev)markClose();
}
void daemon(void* p){
 usb_host_config_t c{};c.intr_flags=ESP_INTR_FLAG_LEVEL1;
 hostOk=usb_host_install(&c)==ESP_OK;
 xTaskNotifyGive(static_cast<TaskHandle_t>(p));
 if(!hostOk){vTaskDelete(nullptr);return;}
 while(true){uint32_t flags=0;usb_host_lib_handle_events(portMAX_DELAY,&flags);
  if(flags&USB_HOST_LIB_EVENT_FLAGS_NO_CLIENTS)usb_host_device_free_all();}
}
void clientTask(void* p){
 usb_host_client_config_t c{};c.is_synchronous=false;c.max_num_event_msg=8;
 c.async.client_event_callback=event;c.async.callback_arg=nullptr;
 clientOk=usb_host_client_register(&c,&client)==ESP_OK;
 xTaskNotifyGive(static_cast<TaskHandle_t>(p));
 if(!clientOk){vTaskDelete(nullptr);return;}
 bool flushRequested=false;
 while(true){
  usb_host_client_handle_events(client,pdMS_TO_TICKS(1));
  if(!gpio_get_level(gpio_num_t(pins::USB_OC))&&!overcurrent.exchange(true)){
   gpio_set_level(gpio_num_t(pins::USB_EN),0);markClose();if(lost)lost();
   ESP_LOGE(TAG,"USB overcurrent: locked until restart");
  }
  if(closing){if(!flushRequested){beginClose();flushRequested=true;}
   if(!inFlight){finishClose();flushRequested=false;}}
  if(pending&&!dev&&!overcurrent&&!closing){auto a=pending;pending=0;openDev(a);}
 }
}
}
namespace usbmidi {
bool start(Receive rx,Lost disconnect){
 receive=rx;lost=disconnect;
 // Hardware pull-down on enable and pull-up on active-low FAULT.
 gpio_set_direction(gpio_num_t(pins::USB_EN),GPIO_MODE_OUTPUT);gpio_set_level(gpio_num_t(pins::USB_EN),0);
 gpio_set_direction(gpio_num_t(pins::USB_OC),GPIO_MODE_INPUT);gpio_set_pull_mode(gpio_num_t(pins::USB_OC),GPIO_PULLUP_ONLY);
 auto parent=xTaskGetCurrentTaskHandle();
 if(xTaskCreate(daemon,"usb-host",4096,parent,5,nullptr)!=pdPASS||!ulTaskNotifyTake(pdTRUE,pdMS_TO_TICKS(1500))||!hostOk)return false;
 if(xTaskCreate(clientTask,"usb-midi",6144,parent,6,nullptr)!=pdPASS||!ulTaskNotifyTake(pdTRUE,pdMS_TO_TICKS(1500))||!clientOk)return false;
 gpio_set_level(gpio_num_t(pins::USB_EN),1);return true;
}
bool connected(){return ready;}
bool fault(){return overcurrent;}
}

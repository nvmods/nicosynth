#pragma once
#include <cstdint>

// Réception des trames ASCII envoyées par le synthé (115200 bauds, 8N1).
namespace link {
void init();
// Consomme les octets reçus. Appelée régulièrement depuis la boucle principale.
void poll();
}  // namespace link

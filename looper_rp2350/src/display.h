#pragma once

// Affichage local du looper : TFT 3,5 pouces ST7796S, 480x320 en paysage.
// Le pilote dessine directement par petites zones : aucun framebuffer de
// 307 ko ne vient concurrencer la mémoire audio.
namespace display {
void init();
void refresh();
}  // namespace display

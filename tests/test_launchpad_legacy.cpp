#include "../firmware/main/launchpad_legacy.h"
#include "../firmware/main/performance_control.h"
#include "../firmware/main/parameters.h"
#include <cassert>
#include <iostream>

int main() {
  using namespace launchpad_legacy;
  int row=-1, col=-1;
  assert(grid_note(0,0) == 0x00);
  assert(grid_note(7,7) == 0x77);
  assert(side_note(3) == 0x38);
  assert(top_cc(0) == 104 && top_cc(7) == 111);
  assert(decode_grid(0x54,row,col) && row==5 && col==4);
  assert(!decode_grid(0x58,row,col));
  assert(decode_side(0x68,row) && row==6);
  assert(decode_top(110,col) && col==6);
  assert(usb_midi_cin(0x90)==0x09 && usb_midi_cin(0xB0)==0x0B);
  assert(static_cast<unsigned>(Color::Red)==15);
  assert(static_cast<unsigned>(Color::Green)==60);
  assert(static_cast<unsigned>(Color::Amber)==63);

  performance::init();
  performance::toggle_pattern_step(2, 9);
  assert(performance::pattern_hit(2,9));
  performance::toggle_pattern_accent(2,9);
  assert(performance::pattern_accent(2,9));
  performance::clear_pattern_voice(2);
  assert(!performance::pattern_hit(2,9));

  synth::ParameterStore p;
  p.set(synth::Param::Cutoff, 0.20f);
  p.set_override(synth::Param::Cutoff, 0.80f);
  assert(p.override_active(synth::Param::Cutoff));
  assert(p.get(synth::Param::Cutoff) > 0.79f);
  p.set(synth::Param::Cutoff, 0.21f);  // bruit/faible mouvement : override conservé
  assert(p.override_active(synth::Param::Cutoff));
  p.set(synth::Param::Cutoff, 0.30f);  // mouvement loin de la cible : override conservé
  assert(p.override_active(synth::Param::Cutoff));
  p.set(synth::Param::Cutoff, 0.79f);  // arrivée dans la fenêtre de reprise
  assert(!p.override_active(synth::Param::Cutoff));
  assert(p.get(synth::Param::Cutoff) > 0.78f && p.get(synth::Param::Cutoff) < 0.80f);

  p.set(synth::Param::Resonance, 0.90f);
  p.set_override(synth::Param::Resonance, 0.20f);
  p.set(synth::Param::Resonance, 0.10f);  // franchissement de la cible
  assert(!p.override_active(synth::Param::Resonance));

  std::cout << "Launchpad Legacy tests OK\n";
}

#include "loop_engine.h"
#include <cassert>
#include <cstdio>
#include <vector>

int main() {
  constexpr int N=120;
  std::vector<int16_t> mem(loop_engine::kTracks*N);
  loop_engine::init(mem.data(),N);
  loop_engine::Controls c{};loop_engine::set_controls(c);

  // Enregistrement synchronisé : la sortie boucle ne doit jamais redoubler le sec.
  loop_engine::set_loop_length(N);loop_engine::command(0,1);
  assert(loop_engine::tick(1000)==0);
  assert(loop_engine::state(0)==loop_engine::State::Recording);
  for(int i=1;i<N;++i)assert(loop_engine::tick(int16_t(i))==0);
  assert(loop_engine::state(0)==loop_engine::State::Playing);
  for(int i=0;i<N;++i){const int16_t expected=i==0?1000:int16_t(i);assert(loop_engine::tick(9999)==expected);}

  // Overdub : on entend l'ancien contenu pendant la passe, l'entrée n'est
  // audible qu'au tour suivant via le contenu enregistré.
  loop_engine::command(0,3);const int16_t before=loop_engine::tick(100);
  assert(before==1000);for(int i=1;i<N;++i)loop_engine::tick(100);
  const int16_t after=loop_engine::tick(0);assert(after==1100);

  // Reverse : repasser en lecture, puis la position part vers la fin.
  loop_engine::command(0,2); loop_engine::tick(0);
  c.reverse=true;loop_engine::set_controls(c);const int p0=loop_engine::position();
  loop_engine::tick(0);const int p1=loop_engine::position();
  assert(p1==(p0-1+N)%N);

  // Demi-vitesse : deux ticks environ par échantillon source.
  c.reverse=false;c.half_speed=true;c.speed=1.f;loop_engine::set_controls(c);
  const int h0=loop_engine::position();loop_engine::tick(0);const int h1=loop_engine::position();
  loop_engine::tick(0);const int h2=loop_engine::position();assert(h1==h0||h1==(h0+1)%N);assert(h2==(h0+1)%N);

  // Enregistrement libre : second appui = fin exacte, pas capacité entière.
  loop_engine::init(mem.data(),N);loop_engine::set_loop_length(0);loop_engine::command(1,1);
  for(int i=0;i<37;++i)loop_engine::tick(int16_t(200+i));
  loop_engine::command(1,1);loop_engine::tick(0);
  assert(loop_engine::length()==37);assert(loop_engine::state(1)==loop_engine::State::Playing);

  loop_engine::command(1,5);loop_engine::tick(0);assert(loop_engine::take_save_request());assert(!loop_engine::take_save_request());
  std::printf("loop_engine V4.4.2 : tous les tests passent\n");
}

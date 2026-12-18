// Actual RC4 renderer in the same TU. Only ESP-IDF I/O and RTOS are stubbed.
#include "audio.cpp"
#include <iostream>
#include <fstream>
#include <string>
#include "digital_io.h"
#include "segment_display.h"
namespace telemetry { void push_audio_taps(const AudioTaps&){} void set_sequencer_state(float,uint8_t){} void set_active_patch_count(uint16_t){} }
namespace dio { uint8_t tranche_inputs(int){return 255;} }
namespace segment_display { void set_step_leds(uint16_t){} void show_step(uint8_t){} void show_bpm(float){} }
namespace looper_link { void trigger(Command,int){} }
int main(int argc,char**argv){
 if(argc!=2)return 2;
 audio::init();sequencer::init();performance::init();
 for(int i=0;i<16;++i)sw::publish(i,255);
 std::string op; int i,j;float v;int count=4096;
 while(std::cin>>op){
  if(op=="p"){std::cin>>i>>v;synth::gParams.set(static_cast<synth::Param>(i),v);}
  else if(op=="s"){std::cin>>i>>j;sw::publish(i,uint8_t(j));}
  else if(op=="r"){std::cin>>i>>j;patch::gRouter.connect(static_cast<patch::DestinationId>(i),static_cast<patch::SourceId>(j));}
  else if(op=="m"){std::cin>>i>>j;sequencer::set_step_mode(i,static_cast<sequencer::StepMode>(j));}
  else if(op=="para"){sequencer::toggle_paraphonic();}
  else if(op=="manual"){std::cin>>i>>v;audio::note_on(i,v);}
  else if(op=="n"){std::cin>>count;}
  else return 3;
 }
 std::ofstream out(argv[1],std::ios::binary);if(!out)return 4;
 for(int i=0;i<count;i+=64){int16_t data[128];render(data,64);out.write(reinterpret_cast<char*>(data),sizeof(data));}
 float cv[4];audio::copy_cv_outputs(cv);for(float x:cv)std::cout<<x<<' ';std::cout<<'\n';
}

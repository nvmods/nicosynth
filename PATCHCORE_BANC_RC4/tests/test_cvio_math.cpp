#include "cvio_math.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main(){
  assert(std::fabs(cvio_math::input(.5f,1.f,false,false))<1e-6f);
  assert(std::fabs(cvio_math::input(3.15f/3.3f,.5f,false,false)-1.f)<1e-6f);
  assert(std::fabs(cvio_math::input(.15f/3.3f,.5f,false,false)+1.f)<1e-6f);
  assert(std::fabs(cvio_math::input(1.f,1.f,true,false)-1.f)<1e-6f);
  const float q=cvio_math::input(.61f,1.f,false,true);assert(std::fabs(q*60.f-std::round(q*60.f))<1e-5f);
  assert(cvio_math::output(-.2f,0.f,true)==0.f);
  assert(cvio_math::output(.8f,.5f,false)==1.f);
  assert(cvio_math::dac_code(-1.f)==0);
  assert(cvio_math::dac_code(0.f)==2000);
  assert(cvio_math::dac_code(1.f)==4000);
  assert(cvio_math::dac_code(10.f)==4000);
  std::printf("cvio_math : tous les tests passent\n");
}

const assert=require('node:assert/strict'),cp=require('node:child_process'),path=require('node:path');
const core=require('../../../../../jumeau_numerique/performance-core.js');
const native=cp.execFileSync(process.argv[2],{encoding:'utf8',maxBuffer:30_000_000}).trim().split('\n');let i=0;
for(const mode of core.MODES)for(let scale=0;scale<4;scale++)for(let tonic=0;tonic<12;tonic++)for(let order=0;order<3;order++)for(let root of [0,60,126]){
  let c={...core.defaults(),mode,scale,tonic,order,octaves:3,swing:27,bpm:137,length:7};c.pattern[4]=99;
  for(let step=0;step<32;step++){let dt=core.stepUs(c,step);assert.equal(`${core.stepNote(c,[48,55,60],root,step)},${dt},${core.gateUs(c,dt)}`,native[i++]);}
}
assert.equal(i,native.length);
let events=[],p=new core.Player(v=>events.push(v));
p.setConfig({...core.defaults(),mode:'riff',hold:true});const v={active:true,gate:true,note:60,held:[60],bend:0};
p.update(v,100);assert.equal(events.at(-1).gate,true);p.tick(100+core.gateUs(p.config,core.stepUs(p.config,0)));assert.equal(events.at(-1).gate,false);
p.update({...v,gate:false,held:[]},80000);assert.equal(events.at(-1).gate,false);p.tick(126000);assert.equal(events.at(-1).gate,true);
p.stop();assert.equal(events.at(-1).gate,false);p.tick(10000000);assert.equal(events.at(-1).gate,false);
console.log(`Parité C++ / JS: ${i} pas, notes, swing et gate; latch, stop OK.`);

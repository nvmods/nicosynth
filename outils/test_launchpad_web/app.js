'use strict';
const $ = id => document.getElementById(id);
let access, input, output;
const pads = [];
const colors = [15, 60, 63, 47];

function note(row, col) { return (row << 4) | col; }
function log(text) {
  const now = new Date().toLocaleTimeString();
  $('log').textContent = `[${now}] ${text}\n` + $('log').textContent.slice(0, 6000);
}
function colorName(v) {
  if (!v) return '';
  if (v === 15 || v === 13) return 'red';
  if (v === 60 || v === 28) return 'green';
  if (v === 63 || v === 47 || v === 62 || v === 29) return 'amber';
  return 'dim';
}
function build() {
  for (let c=0;c<8;c++) addPad($('top'), 72+c, `CC ${104+c}`);
  for (let r=0;r<8;r++) for (let c=0;c<8;c++) addPad($('grid'), r*8+c, `${r},${c}`);
  for (let r=0;r<8;r++) addPad($('side'), 64+r, `Side ${r+1}`);
}
function addPad(parent, index, title) {
  const el=document.createElement('div'); el.className='pad'; el.title=title;
  parent.appendChild(el); pads[index]=el;
}
function setVisual(index, velocity) {
  const el=pads[index]; if (!el) return;
  el.dataset.color=colorName(velocity);
}
function send(status, d1, d2) { if (output) output.send([status,d1,d2]); }
function setLed(index, velocity) {
  if (index<64) send(0x90, note(Math.floor(index/8), index%8), velocity);
  else if (index<72) send(0x90, note(index-64,8), velocity);
  else send(0xb0,104+index-72,velocity);
  setVisual(index,velocity);
}
function clearAll() { for(let i=0;i<80;i++) setLed(i,0); }
function handleMessage(e) {
  const [status,d1,d2]=e.data; const type=status&0xf0; const down=type===0x90&&d2>0;
  let index=-1;
  if(type===0xb0 && d1>=104 && d1<=111) index=72+d1-104;
  else if(type===0x80 || type===0x90) {
    const row=d1>>4, col=d1&15;
    if(row<8&&col<8) index=row*8+col;
    else if(row<8&&col===8) index=64+row;
  }
  if(index>=0) setVisual(index, down?63:0);
  log(`${type===0xb0?'CC':'NOTE'} ${d1} valeur ${d2}`);
}
function selectPorts() {
  const ins=[...access.inputs.values()].filter(p=>/launchpad/i.test(p.name||''));
  const outs=[...access.outputs.values()].filter(p=>/launchpad/i.test(p.name||''));
  input=ins[0]; output=outs[0];
  if(!input||!output) {
    $('status').textContent='Launchpad introuvable. Vérifie le câble et ferme les logiciels qui utilisent déjà le port MIDI.';
    return false;
  }
  input.onmidimessage=handleMessage;
  output.send([0xb0,0,0]); // reset
  output.send([0xb0,0,1]); // layout X-Y
  $('status').textContent=`Connecté : ${input.name}`;
  $('colors').disabled=$('clear').disabled=false;
  log(`Entrée ${input.name}; sortie ${output.name}`);
  return true;
}
$('connect').onclick=async()=>{
  try {
    if(!navigator.requestMIDIAccess) throw new Error('Web MIDI non supporté');
    access=await navigator.requestMIDIAccess({sysex:false});
    access.onstatechange=selectPorts; selectPorts();
  } catch(err) { $('status').textContent=`Erreur : ${err.message}`; }
};
$('clear').onclick=clearAll;
$('colors').onclick=()=>{
  clearAll();
  for(let i=0;i<80;i++) setTimeout(()=>setLed(i, colors[Math.floor(i/8)%colors.length]), i*12);
};
build();

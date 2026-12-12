const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const s=fs.readFileSync('app/static/index.html','utf8');
const ctx=vm.createContext({});
vm.runInContext(s.slice(s.indexOf('function sustWav('),s.indexOf('async function sustCompatibleAudio('))+';this.encode=sustWav;',ctx);
const v=new DataView(ctx.encode([-1,0,1]));assert.equal(v.byteLength,50);assert.equal(v.getUint32(24,true),16000);assert.equal(v.getUint32(40,true),6);assert.equal(v.getInt16(44,true),-32768);assert.equal(v.getInt16(48,true),32767);
for(const id of ['sustRecord','sustStop','sustPart','sustSend','sustTurns','sustAudio','sustFinish'])assert(s.includes('id="'+id+'"'));
assert(s.includes("fetch('/api/sustentacion'"));assert(s.includes("fd.append('historial',JSON.stringify(sustHistory(s.turns)))"));
for(const value of ['alternativas','desarrollo','oral'])assert(s.includes('option value="'+value+'"'));
console.log('Sustentación: codificación WAV, controles, historial por turno y tres modalidades conservadas.');

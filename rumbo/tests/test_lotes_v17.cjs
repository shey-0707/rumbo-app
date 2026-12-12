const fs=require('node:fs'), assert=require('node:assert/strict'), vm=require('node:vm');
const s=fs.readFileSync('app/static/index.html','utf8');
const ctx=vm.createContext({});
vm.runInContext(s.slice(s.indexOf('const cleanNoteList='),s.indexOf('let notesBusy='))+';this.batch=noteBatches;this.clean=cleanNoteList;',ctx);
const file=size=>({size});
assert.equal(JSON.stringify(ctx.batch(Array.from({length:16},()=>file(100))).map(a=>a.length)), '[6,6,4]');
assert.equal(JSON.stringify(ctx.batch(Array.from({length:5},()=>file(15*1024*1024))).map(a=>a.length)), '[2,2,1]');
assert.equal(JSON.stringify(ctx.clean(['', ' ', '-', ' Pregunta ', 'Pregunta'])), '["Pregunta"]');
console.log('3 pruebas de JavaScript aprobadas');

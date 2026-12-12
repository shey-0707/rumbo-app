const assert=require('node:assert/strict'),fs=require('node:fs');
const c=require('../app/static/course-cover.js');
const cases=[['Estadística aplicada I','stats'],['Arquitectura de computadoras y sistemas operativos','computer'],['mate discreta','discrete'],['Cálculo','math'],['Física','physics'],['Química','chem'],['Biología','bio'],['Inglés','language'],['Programación','code'],['Contabilidad','business'],['Diseño','design'],['Historia','humanities'],['Curso nuevo','general'],['Ingeniería industrial','engineering'],['Derecho','law'],['Geografía','geography']];
const html=fs.readFileSync('app/static/index.html','utf8'),sw=fs.readFileSync('app/static/sw.js','utf8');
for(const [name,expected] of cases){
  assert.equal(c.category(name),expected);assert.equal(c.url(name),'/covers/'+expected+'.webp');
  const b=fs.readFileSync('app/static'+c.url(name));assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.toString('ascii',8,12),'WEBP');assert(sw.includes('"'+c.url(name)+'"'));
}
assert.equal(c.url('Cálculo'),c.url('calculo'));assert.equal(c.url('<script>alert(1)</script>'),'/covers/general.webp');
assert.equal(new Set(cases.map(([name])=>c.url(name))).size,16);
assert(html.includes('RumboCourseCover.url(c.nombre)'));assert(html.includes('data-open="${c.id}"'));assert(html.includes('data-del="${c.id}"'));assert(sw.includes('/course-cover.js?v=38'));assert(sw.includes('rumbo-v38'));
console.log('Portadas fotográficas: 16 categorías, archivos WebP, caché y controles conservados.');

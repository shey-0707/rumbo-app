/* Rumbo: selección local de fotografías temáticas generadas, sin enviar datos externos. */
(function(root){
  'use strict';
  const families = [
    ['stats', /estad[ií]st|probabil|muestreo|an[aá]lisis de datos|ciencia de datos|econometr|statistic|data science/],
    ['computer', /computador|computaci[oó]n|sistemas operativos|arquitectura|hardware|redes|electr[oó]nica|ciberseguridad|computer|network/],
    ['code', /programaci[oó]n|algoritm|software|base[s]? de datos|inform[aá]tica|desarrollo web|coding|database|programming|inteligencia artificial/],
    ['discrete', /discret|l[oó]gica|teor[ií]a de grafos|combinatoria/],
    ['math', /matem[aá]tic|\bmate\b|c[aá]lculo|[aá]lgebra|geometr|trigonometr|math/],
    ['physics', /f[ií]sic|mec[aá]nic|termodin|magnet|astronom|physics/],
    ['chem', /qu[ií]mic|bioqu[ií]m|chemistry/],
    ['bio', /biolog|anatom|medicin|salud|ecolog|enfermer|nutric|gen[eé]tic/],
    ['business', /econom|contab|finanz|administraci[oó]n|marketing|negocio|gesti[oó]n|emprend|business/],
    ['language', /ingl[eé]s|english|franc[eé]s|idioma|lengua|comunicaci[oó]n|literatur|redacci[oó]n|espa[ñn]ol/],
    ['design', /dise[ñn]o|arte|fotograf|dibujo|design/],
    ['engineering', /ingenier|industrial|civil|mecatron|manufactura|construcci[oó]n/],
    ['law', /derecho|jur[ií]dic|legislaci[oó]n/],
    ['geography', /geograf|cartograf|geolog/],
    ['humanities', /historia|filosof|sociolog|psicolog|educaci[oó]n/]
  ];
  function normalize(name){return String(name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/\s+/g,' ').trim();}
  function category(name){const text=normalize(name);return (families.find(([,pattern])=>pattern.test(text))||['general'])[0];}
  function url(name){return '/covers/'+category(name)+'.webp';}
  const api={category,url};if(typeof module==='object'&&module.exports)module.exports=api;else root.RumboCourseCover=api;
})(typeof globalThis!=='undefined'?globalThis:this);

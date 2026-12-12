/* Rumbo: safe, shared Markdown and math presentation. Stored content stays unchanged. */
(function(g){
'use strict';
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const greek={alpha:'α',beta:'β',gamma:'γ',delta:'δ',theta:'θ',lambda:'λ',mu:'μ',sigma:'σ',pi:'π',rho:'ρ',omega:'ω',Omega:'Ω',infty:'∞'};
const symbols={...greek,times:'×',cdot:'·',div:'÷',le:'≤',leq:'≤',ge:'≥',geq:'≥',ne:'≠',neq:'≠',approx:'≈',pm:'±',cup:'∪',cap:'∩',mid:'|',rightarrow:'→',in:'∈',sum:'∑',infty:'∞'};
const simpleSymbols=s=>String(s).replace(/\\([A-Za-z]+)\b/g,(m,k)=>Object.hasOwn(symbols,k)?symbols[k]:m);
function mathToken(tex,display=false,original=tex){
 tex=String(tex??'').trim(); if(!tex||tex.length>4000)return E(original);
 return `<span class="rumbo-math${display?' rumbo-math-display':''}" data-rumbo-tex="${E(tex)}" data-rumbo-display="${display?'1':'0'}">${E(original)}</span>`;
}
// Old notes use calculator-like notation. Parse balanced groups before formatting fractions.
function legacyTex(src){
 const input=String(src).trim(); if(!input||input.length>4000)throw Error('formula length');
 if(/\\[A-Za-z]+|\\[{}]/.test(input))return input;
 const normalized=input.replace(/P\(([^()]+)\)/g,(whole,inside)=>'P('+inside.replace(/\s+v\s+/g,' ∪ ').replace(/\s+\^\s+/g,' ∩ ').replace(/^\s*([A-Za-z][A-Za-z0-9_]*)\s*\/\s*([A-Za-z][A-Za-z0-9_]*)\s*$/,'$1 | $2')+')');
 const parts=normalized.match(/\s+|\d+(?:[.,]\d+)?|[\p{L}]+|\*\*|<=|>=|!=|[()\[\]{}^_+\-−*/×·=<>≤≥≠≈±∪∩|!,;:%√∑∞]|./gu)||[];
 const tokens=parts.filter(t=>!/^\s+$/.test(t)); let i=0,depth=0;
 const at=()=>tokens[i],pop=()=>tokens[i++],groupStart=t=>['(','[','{'].includes(t),close={'(':')','[':']','{':'}'};
 const op={'+':'+','-':'-','−':'-','=':'=','<':'<','>':'>','<=':'\\leq ','>=':'\\geq ','!=':'\\neq ','≤':'\\leq ','≥':'\\geq ','≠':'\\neq ','≈':'\\approx ','±':'\\pm ','∪':'\\cup ','∩':'\\cap ','|':'\\mid ',',':',',';':';',':':':'};
 const greekUnicode=Object.fromEntries(Object.entries(greek).map(([k,v])=>[v,'\\'+k+' ']));
 function atom(allowCall=true){
  const t=pop();if(t==null)throw Error('atom');if(++depth>80)throw Error('depth'); let a;
  if(groupStart(t)){const v=expr(close[t]);if(pop()!==close[t])throw Error('group');a={tex:`\\left${t==='{'?'\\{':t}${v}\\right${t==='{'?'\\}':close[t]}`,inner:v};}
  else if(t==='-'||t==='−'||t==='+'){const x=atom(allowCall);a={tex:(t==='−'?'-':t)+x.tex};}
  else if(/^\d/.test(t))a={tex:t.replace(',','{,}')};
  else if(/^[\p{L}]+$/u.test(t)||t==='∞'||t==='∑'||t==='√'){
   let v=Object.hasOwn(greek,t)?'\\'+t+' ':greekUnicode[t]||t;
   if(t==='sum'||t==='∑')v='\\sum ';
   if(t==='xbar'||t==='Xbar')v='\\bar{'+t[0]+'}';
   if(t==='phat')v='\\hat{p}';
   if(['sin','cos','tan','log','ln','exp','lim','max','min'].includes(t))v='\\'+t+' ';
   if(allowCall&&groupStart(at())){const b=atom(false);a={tex:(t==='sqrt'||t==='√')?'\\sqrt{'+(b.inner??b.tex)+'}':v+b.tex};}else a={tex:v};
  }else throw Error('unknown token');
  depth--;return a;
 }
 function factor(){let a=atom();while(['^','**','_','!','%'].includes(at())){const o=pop();if(o==='!'||o==='%'){a={tex:a.tex+(o==='%'?'\\%':'!')};continue}const b=atom(false);a={tex:'{'+a.tex+'}'+(o==='_'?'_':'^')+'{'+(b.inner??b.tex)+'}'};}return a;}
 function expr(end){let out='',a=null;while(i<tokens.length&&at()!==end){const t=at();if(a===null){if(Object.hasOwn(op,t)&&t!=='-'&&t!=='−'&&t!=='+'){out+=op[pop()];continue}a=factor();continue}if(t==='/'){pop();const b=factor();a={tex:'\\frac{'+(a.inner??a.tex)+'}{'+(b.inner??b.tex)+'}'};continue}if(['*','×','·'].includes(t)){out+=a.tex+'\\times ';a=null;pop();continue}if(Object.hasOwn(op,t)){out+=a.tex+op[pop()];a=null;continue}out+=a.tex;a=factor();}return out+(a?.tex||'');}
 const tex=expr();if(i!==tokens.length)throw Error('unexpected token');return tex;
}
function equation(src){const text=String(src??'').trim();if(!text)return '';const m=text.match(/^\$\$([\s\S]+)\$\$$|^\$([^$\n]+)\$$|^\\\[([\s\S]+)\\\]$|^\\\(([\s\S]+)\\\)$/);try{return mathToken(m?(m[1]??m[2]??m[3]??m[4]):legacyTex(text),true,text)}catch{return E(simpleSymbols(text))}}
// Inline Markdown, with code and mathematics taking precedence over emphasis.
function inline(src,level=0){
 const s=String(src??'');if(level>8)return E(s);
 const re=/`([^`\r\n]+)`|\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(?<![\\$])\$(?![\s$])([^$\r\n]+?)(?<!\s)\$(?![$\d])|(?<!\*)\*\*(?!\*)(?=\S)([^\r\n]+?)(?<=\S)\*\*(?!\*)|__(?=\S)([^\r\n]+?)(?<=\S)__|(?<![\w*])\*(?![\s*])([^*\r\n]+?)(?<!\s)\*(?![\w*])|~~(?=\S)([^\r\n]+?)(?<=\S)~~|\\([*_$`])/g;
 let out='',pos=0;for(const m of s.matchAll(re)){
  out+=E(simpleSymbols(s.slice(pos,m.index)));const k=m[1]!==undefined?1:m[2]!==undefined?2:m[3]!==undefined?3:m[4]!==undefined?4:m[5]!==undefined?5:m[6]!==undefined?6:m[7]!==undefined?7:m[8]!==undefined?8:m[9]!==undefined?9:10;
  if(k===1)out+='<code>'+E(m[1])+'</code>';
  else if(k>=2&&k<=5)out+=mathToken(m[k],k===2||k===3,m[0]);
  else if(k===6||k===7)out+='<strong>'+inline(m[k],level+1)+'</strong>';
  else if(k===8)out+='<em>'+inline(m[k],level+1)+'</em>';
  else if(k===9)out+='<s>'+inline(m[k],level+1)+'</s>';
  else out+=E(m[10]);pos=m.index+m[0].length;
 }return out+E(simpleSymbols(s.slice(pos)));
}
function block(src){
 const lines=String(src??'').replace(/\r\n?/g,'\n').split('\n');let html='',i=0,paragraph=[];const flush=()=>{if(paragraph.length){html+='<p>'+inline(paragraph.join('\n'))+'</p>';paragraph=[]}};
 const item=/^\s*(?:([-+*])|(\d+)[.)])\s+(.+)$/;
 const cells=s=>s.trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim());
 while(i<lines.length){const l=lines[i],t=l.trim();if(!t){flush();i++;continue}
  if(/^```/.test(t)){flush();i++;const code=[];while(i<lines.length&&!/^\s*```/.test(lines[i]))code.push(lines[i++]);if(i<lines.length)i++;html+='<pre><code>'+E(code.join('\n'))+'</code></pre>';continue}
  if(t==='$$'||t==='\\['){flush();const end=t==='$$'?'$$':'\\]',a=[];i++;while(i<lines.length&&lines[i].trim()!==end)a.push(lines[i++]);if(i<lines.length){i++;html+=mathToken(a.join('\n'),true,t+'\n'+a.join('\n')+'\n'+end)}else html+='<p>'+E(t+'\n'+a.join('\n'))+'</p>';continue}
  const h=t.match(/^(#{1,6})\s+(.+)$/);if(h){flush();html+='<div class="rich-heading rich-h'+h[1].length+'" role="heading" aria-level="'+h[1].length+'">'+inline(h[2])+'</div>';i++;continue}
  if(/^([-*_])\1\1+$/.test(t)){flush();html+='<hr>';i++;continue}
  if(l.includes('|')&&i+1<lines.length&&/^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(lines[i+1])){flush();const head=cells(l);i+=2;let rows='';while(i<lines.length&&lines[i].includes('|')&&lines[i].trim()){const row=cells(lines[i++]);rows+='<tr>'+head.map((_,j)=>'<td>'+inline(row[j]||'')+'</td>').join('')+'</tr>'}html+='<div class="rich-table"><table><thead><tr>'+head.map(x=>'<th>'+inline(x)+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table></div>';continue}
  const m=l.match(item);if(m){flush();const tag=m[2]?'ol':'ul',start=m[2]?' start="'+Number(m[2])+'"':'';html+='<'+tag+start+'>';while(i<lines.length){const a=lines[i].match(item);if(!a||!!a[2]!==!!m[2])break;html+='<li>'+inline(a[3])+'</li>';i++;}html+='</'+tag+'>';continue}
  if(/^>\s?/.test(t)){flush();html+='<blockquote>'+inline(t.replace(/^>\s?/,''))+'</blockquote>';i++;continue}
  paragraph.push(l);i++;
 }flush();return html;
}
function renderMath(root){if(!g.MathJax?.tex2svg)return;const nodes=[];if(root?.matches?.('[data-rumbo-tex]'))nodes.push(root);if(root?.querySelectorAll)nodes.push(...root.querySelectorAll('[data-rumbo-tex]'));for(const el of nodes){if(el.dataset.rumboRendered)continue;el.dataset.rumboRendered='1';const tex=el.dataset.rumboTex;if(/\\(?:require|href|url|html\w*|class|style|cssId|includegraphics|def|gdef|edef|xdef|newcommand|renewcommand)\b/i.test(tex))continue;try{const result=g.MathJax.tex2svg(tex,{display:el.dataset.rumboDisplay==='1'});if(!result.querySelector('[data-mml-node="merror"]')){el.replaceChildren(result);el.setAttribute('role','math');el.setAttribute('aria-label',tex)}}catch{/* Keep original text on invalid or unsupported equations. */}}}
function start(){if(!g.document||!g.MutationObserver)return;const go=()=>{if(!g.MathJax?.tex2svg)return;renderMath(g.document);const ob=new MutationObserver(records=>{for(const r of records)for(const n of r.addedNodes)if(n.nodeType===1)renderMath(n)});ob.observe(g.document.body,{childList:true,subtree:true});};if(g.MathJax?.startup?.promise)g.MathJax.startup.promise.then(go).catch(()=>{});else g.addEventListener('load',()=>{if(g.MathJax?.startup?.promise)g.MathJax.startup.promise.then(go).catch(()=>{})},{once:true});}
g.RumboFormat={inline,block,equation,legacyTex,renderMath,start};
})(globalThis);

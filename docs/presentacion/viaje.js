/* Viaje de un tiro: escena fija que avanza con el scroll, del celular al veredicto. */
{
const $=s=>document.querySelector(s);
const NS='http://www.w3.org/2000/svg';
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const seg=(p,a,b)=>cl((p-a)/(b-a));
const ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;
const lerp=(a,b,t)=>a+(b-a)*t;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(n,d=0)=>n==null||!isFinite(n)?'—':Number(n).toLocaleString('es-AR',{maximumFractionDigits:d,minimumFractionDigits:d});

const sec=$('.viaje'),svg=$('#escena'),cap=$('#cap'),titulo=$('#vtitulo');
const rot=document.createElement('div');rot.id='vrot';rot.textContent='T2-01 · reconstrucción con dos cámaras · pelota ilustrativa';$('.viaje .stick').appendChild(rot);
const HUESOS=[[5,6],[5,7],[7,9],[6,8],[8,10],[5,11],[6,12],[11,12],[11,13],[13,15],[12,14],[14,16],[15,19],[15,17],[16,22],[16,20],[0,5],[0,6]];
const TIRO=new Set(['6,8','8,10','12,14','14,16']);
const ORDEN=[11,12,5,6,13,14,7,8,15,16,9,10,0,1,2,3,4,17,18,19,20,21,22];
const TIRADOR={x:830,y:730,s:420},OTRO={x:1160,y:660,s:250},CENTRO3D={x:820,y:760,s:520};
const ARO={x:1430,y:332};
const FRAME_FIN={x:655,y:240,w:350,h:622},FRAME_INI={x:447,y:520,w:46,h:82};

/* capítulos: [desde, kicker, título, texto, chips] */
const CAPS=[
 [0,'','','',[]],
 [.08,'El video','Un celular fijo filma el tiro.','De perfil o desde atrás, sin marcar nada. Es lo único que necesita el sistema.',[['1','cámara fija'],['60','cuadros por segundo']]],
 [.20,'El tirador','Primero, encontrar a quien tira.','YOLOX detecta a cada persona. El tirador es el que tiene la pelota, y se lo sigue cuadro a cuadro para no saltar a otro jugador.',[['YOLOX','preentrenado'],['1 de 2','personas en el cuadro']]],
 [.32,'El esqueleto','Después, el cuerpo como puntos.','RTMW ubica 133 puntos de cuerpo, pies, manos y cara. Lo usamos tal cual, en modo inferencia. Acá dibujamos los del cuerpo y los pies.',[['133','puntos por cuadro'],['RTMW','preentrenado']]],
 [.46,'En 3D','¿Y si lo pasamos a 3D?','Ajustamos MotionBERT con captura de movimiento: erró menos centímetros, pero discrepó más en los veredictos. Este esqueleto es la referencia de dos cámaras.',[['13,6 → 8,1 cm','error por articulación, desde atrás'],['107 → 197','veredictos distintos de SPL']]],
 [.60,'La medida','Cada ángulo, en su momento.','Con la suelta detectada sola se ubican el fondo de la carga y el arranque. Cada chequeo mide donde importa.',[['—','rodilla de tiro','vrod'],['—','codo de tiro','vcodo'],['—','respecto de la suelta','vt']]],
 [.78,'El veredicto','','',[]],
 [.90,'Los 61 tiros','Y así con los 61 tiros.','Repetimos el viaje con todo lo que grabamos. En 31 tiros el tirador hizo un error a propósito: esa consigna es la etiqueta.',[['30','normales'],['31','con error pedido']]]];

/* respaldo del veredicto: corrida preliminar con la suelta marcada a mano */
const RESPALDO=[['Flexión de rodilla','ok','129°'],['Muñeca en la carga','ok','23°'],['Codo en el armado','ok','73°'],['Codo estirado','ok','171°'],['Hombro a 90 grados','corregir','112°'],['Altura del brazo al terminar','ok','54°'],['Arranque coordinado','prueba',''],['Llegada coordinada','corregir','167 ms'],['Altura de liberación','ok',''],['Quiebre del tronco','ok',''],['Inclinación del cuerpo','ok',''],['Pie adelantado','ok',''],['Codo cerca del cuerpo','NA',''],['Antebrazo alineado','NA',''],['Brazo derecho al aro','corregir','']];
const ESTADO={ok:'bien',corregir:'a corregir',NA:'sin veredicto',prueba:'experimental'};

let ESQ=null,N=0,SU=0,FONDO=0;

/* escena fija */
const fijo=`<defs><linearGradient id="gpiso" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2234"/><stop offset="1" stop-color="#0B0F1A"/></linearGradient>
<linearGradient id="gpared" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0B0F1A"/><stop offset="1" stop-color="#121829"/></linearGradient>
<radialGradient id="gluz" cx=".5" cy=".3" r=".6"><stop offset="0" stop-color="#F0712E" stop-opacity=".14"/><stop offset="1" stop-color="#F0712E" stop-opacity="0"/></radialGradient></defs>
<g id="cancha"><rect x="-400" y="0" width="2400" height="640" fill="url(#gpared)"/><ellipse cx="900" cy="300" rx="760" ry="420" fill="url(#gluz)"/>
<rect x="-400" y="640" width="2400" height="400" fill="url(#gpiso)"/><line x1="-400" y1="640" x2="2000" y2="640" stroke="#2E3750" stroke-width="2"/>
<path d="M866 650 L1540 650 L1600 770 L898 770 Z" fill="rgba(240,113,46,.07)" stroke="#3A4560" stroke-width="2"/>
<path d="M866 650 L898 770" stroke="#C9CEDA" stroke-width="3" opacity=".7"/>
<path d="M882 652 C 700 660 690 760 902 766" fill="none" stroke="#3A4560" stroke-width="2"/>
<rect x="1492" y="380" width="14" height="262" rx="4" fill="#232B3E"/><rect x="1466" y="240" width="12" height="150" rx="3" fill="#E8EBF2" opacity=".85"/>
<line x1="1468" y1="332" x2="1440" y2="332" stroke="#8E96AA" stroke-width="4"/>
<g stroke="#C9CEDA" stroke-width="1.5" opacity=".6"><path d="M1394 334 L1404 384 M1414 336 L1418 386 M1434 336 L1432 386 M1452 334 L1446 384 M1400 352 L1450 352 M1404 370 L1446 370"/></g>
<ellipse cx="1430" cy="332" rx="38" ry="8" fill="none" stroke="#F0712E" stroke-width="5"/></g>
<g id="celu"><path d="M470 640 L430 712 M470 640 L512 712 M470 640 L470 716" stroke="#59627A" stroke-width="5" stroke-linecap="round"/>
<rect x="447" y="520" width="46" height="82" rx="9" fill="#1E2639" stroke="#9CA3B6" stroke-width="3"/><rect x="465" y="602" width="10" height="40" fill="#59627A"/>
<circle cx="470" cy="536" r="6" fill="#0B0F1A" stroke="#9CA3B6" stroke-width="2"/><circle id="rec" cx="484" cy="590" r="5" fill="#F0712E"/></g>
<path id="cono" fill="rgba(240,113,46,.10)"/>
<g id="din"></g>`;
svg.innerHTML=fijo;
const din=$('#din'),cancha=$('#cancha'),celu=$('#celu'),cono=$('#cono');

const proy=(p,pos,yaw)=>{if(!p)return null;const c=Math.cos(yaw),s=Math.sin(yaw);return[pos.x+(p[0]*c+p[2]*s)*pos.s,pos.y-p[1]*pos.s,-p[0]*s+p[2]*c]};
const caja=Q=>{const v=Q.filter(Boolean);const xs=v.map(q=>q[0]),ys=v.map(q=>q[1]);return{x0:Math.min(...xs),x1:Math.max(...xs),y0:Math.min(...ys),y1:Math.max(...ys)}};
const angulo=(a,b,c)=>{if(!a||!b||!c)return null;const u=a.map((v,i)=>v-b[i]),w=c.map((v,i)=>v-b[i]);const d=u.reduce((s,v,i)=>s+v*w[i],0);return Math.acos(cl(d/(Math.hypot(...u)*Math.hypot(...w)),-1,1))*180/Math.PI};
const pelotaEn=(Q,pos)=>{const a=Q[9],b=Q[10];if(!a&&!b)return null;const m=a&&b?[(a[0]+b[0])/2,(a[1]+b[1])/2]:(a||b);return[m[0]+pos.s*.035,m[1]-pos.s*.055]};

function esqueleto(Q,pos,{sil=0,huesos=1,revel=99,op=1,gris=false}){
 let g='';const ancho=pos.s/320;
 if(sil>0){const t=[5,6,12,11].map(i=>Q[i]);if(t.every(Boolean))g+=`<path d="M${t.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join(' L')} Z" fill="#2B3348" opacity="${sil}"/>`;
  for(const[a,b]of HUESOS)if(Q[a]&&Q[b])g+=`<line x1="${Q[a][0].toFixed(1)}" y1="${Q[a][1].toFixed(1)}" x2="${Q[b][0].toFixed(1)}" y2="${Q[b][1].toFixed(1)}" stroke="#2B3348" stroke-width="${(24*ancho).toFixed(1)}" stroke-linecap="round" opacity="${sil}"/>`;
  if(Q[0]&&Q[5]&&Q[6])g+=`<circle cx="${Q[0][0].toFixed(1)}" cy="${(Q[0][1]-6*ancho).toFixed(1)}" r="${(26*ancho).toFixed(1)}" fill="#2B3348" opacity="${sil}"/>`}
 if(huesos>0){const vis=new Set(ORDEN.slice(0,revel));
  const hs=HUESOS.filter(([a,b])=>Q[a]&&Q[b]&&vis.has(a)&&vis.has(b)).sort((x,y)=>(Q[y[0]][2]+Q[y[1]][2])-(Q[x[0]][2]+Q[x[1]][2]));
  for(const[a,b]of hs){const t=TIRO.has(a+','+b)&&!gris;g+=`<line x1="${Q[a][0].toFixed(1)}" y1="${Q[a][1].toFixed(1)}" x2="${Q[b][0].toFixed(1)}" y2="${Q[b][1].toFixed(1)}" stroke="${t?'#F0712E':gris?'#59627A':'#E8EBF2'}" stroke-width="${((t?7:5)*ancho).toFixed(1)}" stroke-linecap="round" opacity="${huesos*op}"/>`}
  for(const i of ORDEN.slice(0,revel))if(Q[i])g+=`<circle cx="${Q[i][0].toFixed(1)}" cy="${Q[i][1].toFixed(1)}" r="${(4.5*ancho).toFixed(1)}" fill="#0B0F1A" stroke="${gris?'#59627A':'#E8EBF2'}" stroke-width="${(2*ancho).toFixed(1)}" opacity="${huesos*op}"/>`}
 return g}
function pelota(x,y,r,op=1){return `<g opacity="${op}"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="#F0712E"/><path d="M${(x-r).toFixed(1)} ${y.toFixed(1)} H${(x+r).toFixed(1)} M${x.toFixed(1)} ${(y-r).toFixed(1)} V${(y+r).toFixed(1)}" stroke="#7A2E0C" stroke-width="1.6" opacity=".7"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="none" stroke="#7A2E0C" stroke-width="1.6" opacity=".5"/></g>`}
function arco(B,A,C,r,txt,op){if(!A||!B||!C)return'';const a1=Math.atan2(A[1]-B[1],A[0]-B[0]),a2=Math.atan2(C[1]-B[1],C[0]-B[0]);let d=a2-a1;while(d>Math.PI)d-=2*Math.PI;while(d<-Math.PI)d+=2*Math.PI;
 const p1=[B[0]+r*Math.cos(a1),B[1]+r*Math.sin(a1)],p2=[B[0]+r*Math.cos(a1+d),B[1]+r*Math.sin(a1+d)],m=a1+d/2,L=[B[0]-(r+34)*Math.cos(m),B[1]-(r+34)*Math.sin(m)];
 return `<g opacity="${op}"><path d="M${B[0].toFixed(1)} ${B[1].toFixed(1)} L${p1[0].toFixed(1)} ${p1[1].toFixed(1)} A${r} ${r} 0 0 ${d>0?1:0} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)} Z" fill="rgba(240,113,46,.22)" stroke="#F0712E" stroke-width="2"/>
 <rect x="${(L[0]-34).toFixed(1)}" y="${(L[1]-17).toFixed(1)}" width="68" height="34" rx="17" fill="#0B0F1A" stroke="#F0712E" stroke-width="1.5"/><text x="${L[0].toFixed(1)}" y="${(L[1]+7).toFixed(1)}" text-anchor="middle" font-size="20" font-weight="600" fill="#fff" font-family="Inter Tight,Inter,sans-serif">${esc(txt)}</text></g>`}
function etiqueta(x,y,txt,naranja,op){const w=txt.length*9.2+28;return `<g opacity="${op}"><rect x="${x.toFixed(1)}" y="${(y-30).toFixed(1)}" width="${w.toFixed(1)}" height="28" rx="14" fill="${naranja?'#F0712E':'#2B3348'}"/><text x="${(x+14).toFixed(1)}" y="${(y-11).toFixed(1)}" font-size="15" font-weight="600" fill="${naranja?'#0B0F1A':'#C9CEDA'}" font-family="Inter,sans-serif">${esc(txt)}</text></g>`}

/* veredicto */
let capAct=-1;
function lista(){const P=window.PRUEBAS;let filas=null,pre=true,atras=0,id='';
 const I=P&&P.informe;
 if(I&&Array.isArray(I.filas)){pre=false;id=I.id||'';atras=I.filas.filter(f=>f.estado==='atras').length;filas=I.filas.filter(f=>f.estado!=='atras').map(f=>[f.nombre,f.estado,f.medida||''])}
 if(!filas||!filas.length){filas=RESPALDO;pre=true}
 const n=k=>filas.filter(f=>f[1]===k).length,tot=filas.length+atras;
 return {tit:`${tot} chequeos de este tiro.`,
  txt:`${id?id+' · otro':'Un'} tiro habitual, analizado de perfil con suelta automática: ${n('ok')} bien, ${n('corregir')} a corregir, ${n('prueba')} experimental, ${n('NA')} sin veredicto${atras?` y ${atras} que necesitan la cámara de atrás`:''}. En un tiro normal, un aviso puede ser un error no forzado del tirador o una falsa alarma del sistema.`,
  html:`<ul class="vlist">${filas.map(f=>`<li><span>${esc(f[0])}</span><em class="${esc(f[1])}">${esc(ESTADO[f[1]]||f[1])}${f[2]?' · '+esc(f[2]):''}</em></li>`).join('')}</ul>${pre?'<p class="vnota">Corrida preliminar, con la suelta marcada a mano.</p>':''}`}}
function caption(i){if(i===capAct)return;capAct=i;const c=CAPS[i];
 cap.classList.toggle('vacio',i===0);if(i===0){cap.innerHTML='';return}
 let tit=c[2],txt=c[3],extra='';if(i===6){const l=lista();tit=l.tit;txt=l.txt;extra=l.html}
 cap.innerHTML=`<p class="kicker">${esc(c[1])}</p><h3>${esc(tit)}</h3><p class="ctext">${esc(txt)}</p>${c[4].length?`<div class="chips">${c[4].map(k=>`<div><b${k[2]?` id="${k[2]}"`:''}>${esc(k[0])}</b><span>${esc(k[1])}</span></div>`).join('')}</div>`:''}${extra}`;
 cap.animate([{opacity:0,transform:'translateY(14px)'},{opacity:1,transform:'none'}],{duration:450,easing:'cubic-bezier(.2,.7,.2,1)'})}
addEventListener('pruebas',()=>{if(capAct===6){capAct=-1;render(true)}});

/* vista */
let VB=[0,0,1600,900];
const ajustar=()=>{const r=svg.getBoundingClientRect(),a=r.width/Math.max(1,r.height);
 VB=a>=1.25?[0,0,1600,900]:a>=.8?[380,120,1120,780]:[560,190,640,700];svg.setAttribute('viewBox',VB.join(' '));render(true)};

let pAnt=-1;
function render(forzar){
 const r=sec.getBoundingClientRect(),tot=r.height-innerHeight;const p=cl(-r.top/Math.max(1,tot));
 if(!forzar&&Math.abs(p-pAnt)<.0004)return;pAnt=p;
 let ci=0;for(let i=0;i<CAPS.length;i++)if(p>=CAPS[i][0])ci=i;caption(ci);
 titulo.style.opacity=1-seg(p,.02,.07);rot.style.opacity=(seg(p,.30,.34)*(1-seg(p,.90,.93))).toFixed(3);titulo.style.transform=`translateY(${-30*seg(p,.02,.07)}px)`;
 if(!ESQ){din.innerHTML='';return}
 /* fases */
 const t1=ease(seg(p,.09,.18)),fueraFrame=seg(p,.44,.48);
 const t2=ease(seg(p,.21,.29)),fueraCaja=seg(p,.41,.45);
 const t3=seg(p,.33,.44);
 const en3d=ease(seg(p,.47,.53))*(1-ease(seg(p,.585,.62)));
 const giro=Math.sin(seg(p,.49,.6)*Math.PI)*-1.15;
 const t5=seg(p,.625,.76);
 const t7=ease(seg(p,.905,.965));
 /* cuadro del esqueleto */
 const f=Math.round(t5*(N-1));const P=ESQ.cuadros[f];
 const pos={x:lerp(TIRADOR.x,CENTRO3D.x,en3d),y:lerp(TIRADOR.y,CENTRO3D.y,en3d),s:lerp(TIRADOR.s,CENTRO3D.s,en3d)};
 const final=ESQ.dots[10];pos.x=lerp(pos.x,final[0],t7);pos.y=lerp(pos.y,final[1],t7);pos.s=lerp(pos.s,0,t7);
 const Q=P.map(q=>proy(q,pos,giro*en3d));
 cancha.style.opacity=(1-en3d)*(1-.75*t7);celu.style.opacity=(1-en3d)*(1-t7);
 let g='';
 /* cono y cuadro de video */
 const fr={x:lerp(FRAME_INI.x,FRAME_FIN.x,t1),y:lerp(FRAME_INI.y,FRAME_FIN.y,t1),w:lerp(FRAME_INI.w,FRAME_FIN.w,t1),h:lerp(FRAME_INI.h,FRAME_FIN.h,t1)};
 const opF=t1*(1-fueraFrame);
 cono.setAttribute('d',opF>0?`M470 536 L${fr.x} ${fr.y} L${fr.x} ${fr.y+fr.h} Z`:'');cono.style.opacity=opF*(1-t1*.6);
 if(opF>0){g+=`<path d="M-400 -200 H2000 V1200 H-400 Z M${fr.x} ${fr.y} V${fr.y+fr.h} H${fr.x+fr.w} V${fr.y} Z" fill-rule="evenodd" fill="rgba(6,9,16,${(.62*opF).toFixed(3)})"/>`;
  const k=22;g+=`<g stroke="#fff" stroke-width="3" fill="none" opacity="${opF}"><path d="M${fr.x} ${fr.y+k} V${fr.y} H${fr.x+k} M${fr.x+fr.w-k} ${fr.y} H${fr.x+fr.w} V${fr.y+k} M${fr.x+fr.w} ${fr.y+fr.h-k} V${fr.y+fr.h} H${fr.x+fr.w-k} M${fr.x+k} ${fr.y+fr.h} H${fr.x} V${fr.y+fr.h-k}"/></g>`;
  if(t1>.95)g+=`<text x="${fr.x}" y="${fr.y-14}" font-size="15" fill="#C9CEDA" font-family="Inter,sans-serif" opacity="${opF}">video vertical · 60 cuadros por segundo</text>`}
 /* otra persona */
 const opOtro=(1-en3d)*(1-t7)*(1-.6*fueraCaja);
 if(opOtro>0){const Q2=ESQ.cuadros[0].map(q=>q&&proy([-q[0],q[1],q[2]],OTRO,0));g+=`<g opacity="${(.55*opOtro).toFixed(3)}">${esqueleto(Q2,OTRO,{sil:1,huesos:t3>0?.7:0,revel:Math.round(t3*23),gris:true})}</g>`;
  if(t2>0){const b=caja(Q2),m=12;const w=b.x1-b.x0+2*m,h=b.y1-b.y0+2*m+20,per=2*(w+h);g+=`<rect x="${b.x0-m}" y="${b.y0-m-20}" width="${w}" height="${h}" fill="none" stroke="#8E96AA" stroke-width="2.5" stroke-dasharray="${per}" stroke-dashoffset="${(per*(1-t2)).toFixed(1)}" opacity="${(1-fueraCaja)*opOtro}"/>`+etiqueta(b.x0-m,b.y0-m-26,'otra persona',false,t2*(1-fueraCaja)*opOtro)}}
 /* piso 3D */
 if(en3d>0){g+=`<g opacity="${en3d}">`+[1,.72,.44].map((k,i)=>`<ellipse cx="${pos.x}" cy="${pos.y+6}" rx="${(pos.s*.75*k).toFixed(1)}" ry="${(pos.s*.16*k).toFixed(1)}" fill="none" stroke="#2E3750" stroke-width="${2-i*.4}"/>`).join('')+'</g>'}
 /* tirador */
 const sil=1-t3*.9;
 g+=esqueleto(Q,pos,{sil:sil*(1-en3d*.9),huesos:t3>0?1:0,revel:Math.round(t3*23)});
 /* caja del tirador */
 if(t2>0&&fueraCaja<1){const b=caja(Q),m=16;const w=b.x1-b.x0+2*m,h=b.y1-b.y0+2*m+24,per=2*(w+h);
  g+=`<rect x="${b.x0-m}" y="${b.y0-m-24}" width="${w}" height="${h}" rx="6" fill="none" stroke="#F0712E" stroke-width="3" stroke-dasharray="${per}" stroke-dashoffset="${(per*(1-t2)).toFixed(1)}" opacity="${1-fueraCaja}"/>`+etiqueta(b.x0-m,b.y0-m-30,'tirador · tiene la pelota',true,t2*(1-fueraCaja))}
 /* pelota */
 const rb=pos.s*.072;
 if(t7<1){const enMano=f<=SU;let bx,by;
  if(enMano){const pb=pelotaEn(Q,pos);if(pb){bx=pb[0];by=pb[1]}}
  else{const Qs=ESQ.cuadros[SU].map(q=>proy(q,pos,0));const pb=pelotaEn(Qs,pos);const u=ease(seg(p,lerp(.625,.76,SU/(N-1)),.775));
   if(pb){bx=lerp(pb[0],ARO.x,u);by=lerp(pb[1],ARO.y-8,u)-Math.sin(u*Math.PI)*170+(u>.97?(u-.97)/.03*30:0)}}
  if(bx!=null)g+=pelota(bx,by,rb,(1-t7)*(1-en3d*.2))}
 /* medida */
 const opM=seg(p,.625,.64)*(1-seg(p,.885,.9));
 if(opM>0){const rod=angulo(P[12],P[14],P[16]),codo=angulo(P[6],P[8],P[10]);
  const gr=v=>v==null?'—':Math.round(v)+'°';g+=arco(Q[14],Q[12],Q[16],42,gr(rod),opM)+arco(Q[8],Q[6],Q[10],36,gr(codo),opM);
  const x0=600,x1=1240,yL=836,X=i=>lerp(x0,x1,i/(N-1));
  g+=`<g opacity="${opM}" font-family="Inter,sans-serif"><line x1="${x0}" y1="${yL}" x2="${x1}" y2="${yL}" stroke="#2E3750" stroke-width="4" stroke-linecap="round"/><line x1="${x0}" y1="${yL}" x2="${X(f)}" y2="${yL}" stroke="#F0712E" stroke-width="4" stroke-linecap="round"/>
  ${[[FONDO,'fondo de la carga','end',-8],[SU,'suelta','start',8]].map(([i,l,an,dx])=>`<line x1="${X(i)}" y1="${yL-12}" x2="${X(i)}" y2="${yL+12}" stroke="#C9CEDA" stroke-width="2"/><text x="${X(i)+dx}" y="${yL+34}" text-anchor="${an}" font-size="15" fill="#C9CEDA">${l}</text>`).join('')}
  <circle cx="${X(f)}" cy="${yL}" r="9" fill="#fff"/></g>`;
  const vr=$('#vrod'),vc=$('#vcodo'),vt=$('#vt');if(vr){vr.textContent=gr(rod);vc.textContent=gr(codo);const dt=(f-SU)/ESQ.fps;vt.textContent=(dt>0?'+':dt<0?'−':'')+fmt(Math.abs(dt),2)+' s'}}
 /* 61 tiros */
 if(t7>0){g+=`<g opacity="${t7}">`+ESQ.dots.map((d,i)=>`<circle cx="${d[0]}" cy="${d[1]}" r="${i===10?13:11}" fill="${i<30?'#8E96AA':'#F0712E'}" ${i===10?'stroke="#fff" stroke-width="4"':''} opacity="${i===10?1:Math.min(1,t7*1.4-((i*7)%61)/120)}"/>`).join('')+
  `<text x="800" y="${ESQ.dots[60][1]+70}" text-anchor="middle" font-size="18" fill="#C9CEDA" font-family="Inter,sans-serif">gris: tiro normal · naranja: error pedido · el de borde blanco es este tiro</text></g>`}
 din.innerHTML=g}

fetch('datos/esqueleto.json').then(r=>r.ok?r.json():null).then(j=>{if(!j)return;
 /* que mire hacia el aro: a la derecha */
 const s=j.cuadros[j.suelta_idx];const dir=s[10]&&s[6]?Math.sign(s[10][0]-s[6][0]):1;
 if(dir<0)j.cuadros=j.cuadros.map(fr=>fr.map(q=>q&&[-q[0],q[1],-q[2]]));
 ESQ=j;N=j.cuadros.length;while(N>j.suelta_idx+1&&!(j.cuadros[N-1][6]&&j.cuadros[N-1][8]&&j.cuadros[N-1][10]))N--;SU=j.suelta_idx;
 let mn=1e9;for(let i=0;i<SU;i++){const fr=j.cuadros[i];const a=angulo(fr[12],fr[14],fr[16]);if(a!=null&&a<mn){mn=a;FONDO=i}}
 j.dots=Array.from({length:61},(_,i)=>[800+((i%11)-5)*52,300+Math.floor(i/11)*52]);
 ajustar()}).catch(()=>{});

let tick=false;addEventListener('scroll',()=>{if(tick)return;tick=true;requestAnimationFrame(()=>{tick=false;render()})},{passive:true});
const vro=new ResizeObserver(ajustar);vro.observe(svg);
ajustar();
}

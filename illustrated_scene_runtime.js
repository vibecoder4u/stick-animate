const PLAN=__PLAN__,NS="http://www.w3.org/2000/svg",world=document.getElementById("world"),$=id=>document.getElementById(id);
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),mix=(a,b,t)=>a+(b-a)*t,ease=t=>{t=clamp(t);return t*t*(3-2*t)};
const E=(tag,attrs,parent=world)=>{const n=document.createElementNS(NS,tag);Object.entries(attrs||{}).forEach(([k,v])=>n.setAttribute(k,v));parent.appendChild(n);return n};
function path(d,fill,stroke="#302c32",w=2,parent=world,extra={}){return E("path",{d,fill,stroke,"stroke-width":w,"stroke-linecap":"round","stroke-linejoin":"round",...extra},parent)}
function rect(x,y,width,height,fill,parent=world,extra={}){return E("rect",{x,y,width,height,fill,...extra},parent)}
function ellipse(cx,cy,rx,ry,fill,parent=world,extra={}){return E("ellipse",{cx,cy,rx,ry,fill,...extra},parent)}
function backdrop(s){
 const kind=String(s.environment||s.background||"village").toLowerCase();
 const defs=E("defs",{},world),sky=E("linearGradient",{id:"sky",x1:"0",y1:"0",x2:"0",y2:"1"},defs);
 [["0%","#263d61"],["55%","#d68f77"],["100%","#f1d2a5"]].forEach(v=>{const st=E("stop",{offset:v[0],"stop-color":v[1]},sky)});
 rect(0,0,1280,720,"url(#sky)");ellipse(1030,145,78,78,"#ffe1a5",world,{opacity:.85,filter:"drop-shadow(0 0 32px #ffd18b)"});
 for(let i=0;i<5;i++)ellipse(130+i*275,145+(i%2)*40,90,17,"#fff2dc",world,{opacity:.17});
 if(/forest|jungle|park|woods/.test(kind)){
  path("M0 440 Q180 290 360 410 T730 390 T1280 380 V720 H0Z","#486f58","none",0);
  for(let i=0;i<15;i++){let x=i*92-30,h=220+(i*37%160),r=46+(i*13%25);path("M"+x+" 535 Q"+(x-15)+" "+(440-h)+" "+(x+r)+" "+(430-h)+" Q"+(x+r+65)+" "+(430-h)+" "+(x+r+48)+" 535Z",i%2?"#37634e":"#527c5c","none",0);path("M"+(x+r/2)+" 535 Q"+(x+r/2+5)+" 440 "+(x+r/2+9)+" 350","none","#71533b",17)}
  path("M0 610 Q300 530 570 595 T1280 575 V720 H0Z","#718b5e","none",0);
 }else if(/city|street|market|school|clinic|office/.test(kind)){
  for(let i=0;i<8;i++){let x=i*170-20,h=180+(i*61%220),c=["#64788c","#b47e68","#788b8d","#8c7c91"][i%4];rect(x,480-h,145,h,c,world,{stroke:"#34465b","stroke-width":3});for(let y=510-h;y<450;y+=45)for(let xx=x+18;xx<x+125;xx+=38)rect(xx,y,18,25,"#f6d99c")}
  path("M0 530 L1280 505 V720 H0Z","#4d5963","none",0);path("M0 640 Q400 610 1280 645","none","#f1d48a",5);
 }else if(/river|beach|lake|water/.test(kind)){
  path("M0 405 Q250 350 520 405 T1280 385 V720 H0Z","#d6c39b","none",0);path("M0 450 Q240 415 500 455 T1280 435 V720 H0Z","#39899c","none",0);
  for(let i=0;i<12;i++)path("M"+(i*118)+" "+(500+(i%4)*34)+" q55 -14 110 0","none","#b8ece0",3,world,{opacity:.55});
 }else{
  path("M0 500 Q240 360 480 470 T900 430 T1280 460 V720 H0Z","#8b9c79","none",0);path("M0 570 Q330 500 650 570 T1280 550 V720 H0Z","#627b5d","none",0);
  for(let i=0;i<4;i++){let x=100+i*300;rect(x,365,190,145,"#d9b48c",world,{stroke:"#765c4a","stroke-width":4});path("M"+(x-18)+" 370 L"+(x+94)+" 280 L"+(x+210)+" 370Z","#8b5147","#593b3c",5);rect(x+72,420,48,90,"#6b4b43",world,{stroke:"#493b39","stroke-width":3});rect(x+22,395,38,38,"#a8d0d0",world,{stroke:"#5d615e","stroke-width":3})}
 }
 path("M0 650 Q300 590 600 640 T1280 620 V720 H0Z","#263d37","none",0,world,{opacity:.2});
}
const palettes=[["#d36e53","#344b67","#d69b75","#342b29","#f0c078"],["#4d8c91","#45445d","#efc39d","#28242b","#e7b7a0"],["#d0a14e","#4d6653","#bd805f","#49352e","#e9d4a0"],["#8269a6","#394d60","#e2b18c","#3a302f","#d9c4ee"]];
function character(a,i){
 const q=palettes[i%4],p={shirt:a.shirt_color||q[0],pants:a.pants_color||q[1],skin:a.skin_color||q[2],hair:a.hair_color||q[3],accent:a.accent_color||q[4]};
 const g=E("g",{"data-character":a.id||a.character_id||i}),shadow=ellipse(0,0,42,10,"#172a31",g,{opacity:.28}),root=E("g",{},g),legs=E("g",{},root),body=E("g",{},root),arms=E("g",{},root),head=E("g",{},root);
 const legL=E("g",{transform:"translate(-12 -54)"},legs),legR=E("g",{transform:"translate(12 -54)"},legs);
 for(const leg of [legL,legR]){path("M-10 0 Q-17 22 -12 49 L-10 73 Q0 82 11 73 L13 45 Q16 20 9 0Z",p.pants,"#302e38",3,leg);path("M-9 70 Q-14 79 -24 81 Q-30 90 -19 92 L12 91 Q18 87 10 78 L9 70Z","#f0dfc8","#453a3b",3,leg)}
 path("M-17 -137 Q0 -148 18 -137 L29 -76 Q20 -62 0 -63 Q-21 -62 -29 -76Z",p.shirt,"#443b3d",3,body);path("M-7 -153 L7 -153 L9 -132 Q0 -124 -9 -132Z",p.skin,"#8a5b4c",2,body);path("M-17 -128 Q0 -118 17 -128 L11 -111 L-11 -111Z",p.accent,"none",0,body);path("M-12 -136 L0 -121 L12 -136","none",p.accent,2,body);
 const armL=E("g",{transform:"translate(-23 -129)"},arms),armR=E("g",{transform:"translate(23 -129)"},arms);
 for(const arm of [armL,armR]){path("M-7 -4 Q-18 2 -16 19 L-11 43 Q-6 51 3 46 L8 41 L1 12 Q1 0 -7 -4Z",p.shirt,"#443b3d",2.5,arm);path("M-10 42 Q-15 55 -11 70 L-7 91 Q-2 99 7 93 L10 88 L4 65 L5 46Z",p.skin,"#8a5b4c",2.5,arm);ellipse(0,94,8,9,p.skin,arm,{stroke:"#8a5b4c","stroke-width":2});for(let k=0;k<3;k++)path("M"+(-5+k*4)+" 97 q-4 7 -1 11","none","#8a5b4c",1.5,arm)}
 const face=E("g",{transform:"translate(0 -174)"},head);ellipse(0,0,25,31,p.skin,face,{stroke:"#865d4d","stroke-width":2.5});path("M-25 -7 Q-29 -34 -5 -39 Q18 -43 27 -18 L23 -5 Q13 -20 2 -20 Q-11 -21 -20 -8Z",p.hair,"#2c2528",2,face);
 if(a.hair_style==="long"||a.gender==="female")path("M-23 -14 Q-35 5 -28 31 L-17 42 L-16 7Z",p.hair,"#2c2528",2,face);
 ellipse(-25,2,5,8,p.skin,face,{stroke:"#865d4d","stroke-width":1.5});ellipse(25,2,5,8,p.skin,face,{stroke:"#865d4d","stroke-width":1.5});
 for(const x of [-9,9]){ellipse(x,-3,5,6,"#fff",face);ellipse(x+1,-2,2.6,3.8,"#342f33",face);ellipse(x+1,-3,1,1.2,"#fff",face)}
 path("M-15 -12 Q-9 -16 -3 -12 M3 -12 Q9 -16 15 -12","none",p.hair,2.4,face);path("M0 -1 Q-4 8 1 9","none","#a76c58",1.8,face);const mouth=path("M-7 15 Q0 22 7 15","none","#773e43",2.5,face);
 path("M14 -105 L23 -101 L22 -86 L10 -89Z",p.accent,"#443b3d",1.5,body);
 return {g,root,legL,legR,armL,armR,head,face,mouth,shadow,data:a};
}
function interp(keys,p){if(!keys||!keys.length)return{};const a=keys.slice().sort((x,y)=>(x.t||0)-(y.t||0));if(p<=a[0].t)return a[0];for(let i=0;i<a.length-1;i++)if(p<=a[i+1].t){const u=ease((p-a[i].t)/(a[i+1].t-a[i].t)),o={};for(const k of new Set([...Object.keys(a[i]),...Object.keys(a[i+1])]))if(k!=="t"){const x=a[i][k],y=a[i+1][k];o[k]=typeof x==="number"&&typeof y==="number"?mix(x,y,u):(u<.5?x:y)}return o}return a[a.length-1]}
function addProp(p){const x=(p.x??.5)*1280,y=(p.y??.78)*720,g=E("g",{transform:"translate("+x+" "+y+")"});if(/table|desk/.test(p.type||"")){rect(-85,-48,170,16,"#956342",g,{rx:5});[-70,70].forEach(dx=>rect(dx,-34,12,85,"#604633",g,{rx:4}))}else if(/phone|book/.test(p.type||"")){rect(-24,-36,48,70,/phone/.test(p.type)?"#293b50":"#c18b55",g,{rx:5,stroke:"#e4c99a","stroke-width":3});if(/phone/.test(p.type))rect(-18,-27,36,48,"#8fc5ca",g,{rx:2})}else{rect(-42,-42,84,84,"#b27b4d",g,{rx:8,stroke:"#694b3b","stroke-width":4});path("M-40 -20 L40 -20 M0 -40 L0 40","none","#d5a36c",3,g)}}

function renderMotif(s){
 const v=s.visual||{},type=String(v.type||"").toLowerCase();
 if(type==="spotlight"){
  E("path",{d:"M470 0 L810 0 L1040 625 L240 625Z",fill:"#fff1bf",opacity:.18,filter:"blur(12px)"});
  ellipse(640,600,205,28,"#f9d58d",world,{opacity:.24});
  for(let i=0;i<5;i++){let x=90+i*270;ellipse(x,490,34,21,"#e7d8c3",world,{opacity:.85});ellipse(x,490,9,11,"#38465b");}
 }else if(type==="stage"){
  rect(80,270,1120,350,"#4d3548",world,{opacity:.28,rx:24});
  path("M90 270 Q640 350 1190 270 L1190 360 Q640 430 90 360Z","#9c5361","none",0);
  for(let i=0;i<7;i++){let x=150+i*165;ellipse(x,430,25,25,"#e6bca0");path("M"+(x-33)+" 535 Q"+x+" 465 "+(x+33)+" 535Z","#65768a","none",0);ellipse(x-9,426,3,4,"#342b32");ellipse(x+9,426,3,4,"#342b32");}
  path("M410 65 L640 0 L870 65 L760 310 L520 310Z","#fff0c2","none",0,world,{opacity:.13});
 }else if(type==="split"){
  rect(640,180,3,430,"#f7dfb0",world,{opacity:.75});
  rect(90,190,500,390,"#f0b56b",world,{opacity:.12,rx:24,stroke:"#f3d5a0","stroke-width":3});
  rect(690,190,500,390,"#8ac9c2",world,{opacity:.13,rx:24,stroke:"#a8ded7","stroke-width":3});
  for(let i=0;i<8;i++){let x=130+(i%4)*110,y=260+Math.floor(i/4)*145;ellipse(x,y,17,17,"#f3d3b8",world);path("M"+(x-25)+" "+(y+66)+" Q"+x+" "+(y+20)+" "+(x+25)+" "+(y+66)+"Z","#8e7885","none",0);}
  for(let i=0;i<4;i++){let x=760+i*100;ellipse(x,300,18,18,"#e9c3a6");path("M"+(x-28)+" 370 Q"+x+" 320 "+(x+28)+" 370Z","#7b9d8a","none",0);}
  rect(145,205,390,8,"#f1bd78",world,{rx:4});rect(745,205,390,8,"#9bd5c9",world,{rx:4});
 }else if(type==="graph"){
  path("M180 590 L180 240 M180 590 L1110 590","none","#f3e6c8",4);
  for(let i=0;i<5;i++)path("M180 "+(280+i*65)+" L1110 "+(280+i*65),"none","#f3e6c8",1,world,{opacity:.17});
  const vals=[.18,.25,.23,.39,.34,.52,.47,.68,.63,.78,.73,.9];let d="";
  vals.forEach((v,i)=>{const x=200+i*78,y=560-v*300;d+=(i?" L":"M")+x+" "+y});
  path(d,"none","#f5c879",9,world,{filter:"drop-shadow(0 0 9px #f5c879)"});
  vals.forEach((v,i)=>ellipse(200+i*78,560-v*300,7,7,"#fff0c4"));
  rect(870,160,245,86,"#1f3e4c",world,{rx:18,stroke:"#9bd5c9","stroke-width":2});
  E("text",{x:992,y:215,"text-anchor":"middle","font-size":32,"font-weight":700,fill:"#d8f1df"},world).textContent="REALITY";
 }
}
function draw(s){world.replaceChildren();backdrop(s);renderMotif(s);$("section").textContent=s.section||String(s.environment||"STORY").toUpperCase();$("headline").textContent=s.headline||s.caption||"";$("caption").textContent=s.narration||s.subcaption||"";(s.props||[]).forEach(addProp);return (s.actors||(s.actor?[s.actor]:[])).map(character)}
let current=-1,rigs=[];
window.renderAt=t=>{let idx=PLAN.scenes.findIndex((s,i)=>t>=s.start&&(t<s.end||i===PLAN.scenes.length-1));idx=Math.max(0,idx);const s=PLAN.scenes[idx];if(idx!==current){rigs=draw(s);current=idx}const p=clamp((t-s.start)/(s.end-s.start));rigs.forEach((r,i)=>{const a=r.data,k=interp(a.keyframes,p),pose=k.pose||a.pose||"idle",stride=Math.sin(t*(pose==="run"?13:pose==="walk"?7:2.2)+i),xv=k.x??a.x??(.32+i*.22),yv=k.y??a.y??.82,x=xv>1?xv:xv*1280,y=yv>1?yv:yv*720,scale=k.scale??a.scale??1,facing=(k.facing==="left"||k.facing===-1)?-1:1,face=k.expression||a.expression||"neutral";r.g.setAttribute("transform","translate("+x+" "+y+") scale("+(facing*scale)+" "+scale+")");r.root.setAttribute("transform","translate(0 "+(pose==="jump"?-Math.abs(Math.sin(Math.PI*p))*75:["walk","run"].includes(pose)?-Math.abs(stride)*5:Math.sin(t*2+i)*1.2)+")");r.legL.setAttribute("transform","translate(-12 -54) rotate("+(["walk","run"].includes(pose)?stride*(pose==="run"?38:25):0)+")");r.legR.setAttribute("transform","translate(12 -54) rotate("+(["walk","run"].includes(pose)?-stride*(pose==="run"?38:25):0)+")");const arm=pose==="wave"?-115:["point","reach"].includes(pose)?-75:pose==="push"?-48:["walk","run"].includes(pose)?stride*28:0;r.armL.setAttribute("transform","translate(-23 -129) rotate("+arm+")");r.armR.setAttribute("transform","translate(23 -129) scale(-1 1) rotate("+(["walk","run"].includes(pose)?-stride*28:arm)+")");r.head.setAttribute("transform","rotate("+(k.head_angle??0)+")");r.mouth.setAttribute("d",["happy","laughing"].includes(face)?"M-9 13 Q0 27 9 13":face==="sad"?"M-8 20 Q0 11 8 20":face==="surprised"?"M-4 12 Q0 9 4 12 Q7 24 0 25 Q-7 24 -4 12Z":"M-7 15 Q0 22 7 15");r.shadow.setAttribute("rx",pose==="jump"?25:42)});
 const c=s.camera||{},z=mix(c.zoom_start||1,c.zoom_end||1.04,ease(p)),pan=(c.pan||0)*1280*ease(p);world.setAttribute("transform","translate("+(-pan)+" 0) translate(640 360) scale("+z+") translate(-640 -360)");$("progress").style.width=(100*t/PLAN.duration)+"%"};
window.renderAt(0);
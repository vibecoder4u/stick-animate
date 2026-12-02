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
 const g=E("g",{"data-character":a.id||a.character_id||i}),shadow=ellipse(0,0,42,10,"#172a31",g,{opacity:.28}),root=E("g",{},g);
 const legs=E("g",{},root),body=E("g",{},root),arms=E("g",{},root),head=E("g",{},root);
 function leg(side){
  const pivot=E("g",{transform:"translate("+side*12+" -55)"},legs);
  path("M-10 -3 Q0 -9 10 -3 L12 24 Q11 38 8 42 L-8 42 Q-12 35 -12 23Z",p.pants,"#302e38",2.8,pivot);
  const knee=E("g",{transform:"translate(0 38)"},pivot);
  ellipse(0,0,9,8,p.pants,knee,{stroke:"#302e38","stroke-width":2});
  path("M-8 0 Q-12 17 -9 34 L-8 48 Q0 54 9 48 L11 31 Q12 14 8 0Z",p.pants,"#302e38",2.8,knee);
  path("M-9 46 Q-15 54 -25 57 Q-30 64 -19 67 L12 66 Q18 62 10 53 L9 46Z","#eadcc7","#453a3b",2.8,knee);
  return {pivot,knee};
 }
 const leftLeg=leg(-1),rightLeg=leg(1);
 path("M-18 -138 Q-11 -148 0 -147 Q13 -148 19 -138 L31 -78 Q23 -63 0 -63 Q-23 -63 -31 -78Z",p.shirt,"#443b3d",3,body);
 path("M-9 -142 L0 -125 L9 -142 L6 -117 L-6 -117Z",p.accent,"#443b3d",1.8,body);
 path("M-20 -91 Q0 -84 20 -91 M-15 -78 Q0 -73 15 -78","none","#ffffff",1.3,body,{opacity:.24});
 path("M-7 -153 L7 -153 L9 -133 Q0 -125 -9 -133Z",p.skin,"#8a5b4c",2,body);
 path("M13 -111 L23 -107 L22 -91 L10 -94Z",p.accent,"#443b3d",1.5,body);
 function arm(side){
  const pivot=E("g",{transform:"translate("+side*24+" -130) scale("+side+" 1)"},arms);
  path("M-7 -5 Q-17 -2 -17 13 L-14 36 Q-10 43 0 39 L7 34 L2 10 Q1 -2 -7 -5Z",p.shirt,"#443b3d",2.5,pivot);
  const elbow=E("g",{transform:"translate(-5 35)"},pivot);
  ellipse(0,0,8,8,p.shirt,elbow,{stroke:"#443b3d","stroke-width":2});
  path("M-7 1 Q-13 13 -10 29 L-7 49 Q0 56 8 49 L10 43 L5 25 L5 5Z",p.skin,"#8a5b4c",2.5,elbow);
  const wrist=E("g",{transform:"translate(0 47)"},elbow);
  ellipse(0,0,8,8,p.skin,wrist,{stroke:"#8a5b4c","stroke-width":2});
  path("M-6 2 Q-12 8 -10 17 Q-7 24 0 22 Q7 23 10 16 L8 4 Q3 -2 -6 2Z",p.skin,"#8a5b4c",2,wrist);
  for(let n=0;n<4;n++)path("M"+(-7+n*4)+" 16 q-3 7 0 10","none","#8a5b4c",1.2,wrist);
  return {pivot,elbow,wrist};
 }
 const leftArm=arm(-1),rightArm=arm(1);
 const face=E("g",{transform:"translate(0 -176)"},head);
 const headScale=a.head_scale||1;
 const skull=E("g",{transform:"scale("+headScale+")"},face);
 ellipse(0,0,25,31,p.skin,skull,{stroke:"#865d4d","stroke-width":2.5});
 path("M-25 -8 Q-30 -34 -7 -40 Q16 -44 27 -19 L24 -4 Q13 -20 2 -21 Q-12 -22 -20 -8Z",p.hair,"#2c2528",2.5,skull);
 if(a.hair_style==="long"||a.gender==="female")path("M-23 -14 Q-35 5 -28 31 L-17 42 L-16 7Z",p.hair,"#2c2528",2,skull);
 ellipse(-25,2,5,8,p.skin,skull,{stroke:"#865d4d","stroke-width":1.5});ellipse(25,2,5,8,p.skin,skull,{stroke:"#865d4d","stroke-width":1.5});
 const eyes=[];
 for(const x of [-9,9]){const eye=E("g",{transform:"translate("+x+" -3)"},skull);ellipse(0,0,5.1,6.2,"#fff",eye);const pupil=ellipse(1,1,2.5,3.5,"#342f33",eye);ellipse(1,-.2,1,1.2,"#fff",eye);eyes.push({eye,pupil})}
 const brows=[path("M-15 -13 Q-9 -17 -3 -13","none",p.hair,2.5,skull),path("M3 -13 Q9 -17 15 -13","none",p.hair,2.5,skull)];
 path("M0 -1 Q-4 7 1 9","none","#a76c58",1.8,skull);
 const mouth=path("M-7 15 Q0 22 7 15","none","#773e43",2.5,skull);
 return {g,root,leftLeg,rightLeg,leftArm,rightArm,head,face,mouth,eyes,brows,shadow,data:a};
}

function interp(keys,p){if(!keys||!keys.length)return{};const a=keys.slice().sort((x,y)=>(x.t||0)-(y.t||0));if(p<=a[0].t)return a[0];for(let i=0;i<a.length-1;i++)if(p<=a[i+1].t){const u=ease((p-a[i].t)/(a[i+1].t-a[i].t)),o={};for(const k of new Set([...Object.keys(a[i]),...Object.keys(a[i+1])]))if(k!=="t"){const x=a[i][k],y=a[i+1][k];o[k]=typeof x==="number"&&typeof y==="number"?mix(x,y,u):(u<.5?x:y)}return o}return a[a.length-1]}
function addProp(p){const x=(p.x??.5)*1280,y=(p.y??.78)*720,g=E("g",{transform:"translate("+x+" "+y+")"});if(/table|desk/.test(p.type||"")){rect(-85,-48,170,16,"#956342",g,{rx:5});[-70,70].forEach(dx=>rect(dx,-34,12,85,"#604633",g,{rx:4}))}else if(/phone|book/.test(p.type||"")){rect(-24,-36,48,70,/phone/.test(p.type)?"#293b50":"#c18b55",g,{rx:5,stroke:"#e4c99a","stroke-width":3});if(/phone/.test(p.type))rect(-18,-27,36,48,"#8fc5ca",g,{rx:2})}else{rect(-42,-42,84,84,"#b27b4d",g,{rx:8,stroke:"#694b3b","stroke-width":4});path("M-40 -20 L40 -20 M0 -40 L0 40","none","#d5a36c",3,g)}}

let visualAnimations=[];
function renderMotif(s){
 const v=s.visual||{},type=String(v.type||"").toLowerCase();
 // Generic SVG scene DSL: the visual director can invent a composition for any topic.
 // This is not a catalogue of pre-authored scenes; the compiler accepts primitive specs.
 if(Array.isArray(v.elements)){
  visualAnimations=[];
  v.elements.forEach(spec=>{
   const kind=String(spec.shape||"").toLowerCase(),g=E("g",{transform:"translate("+(spec.x||0)+" "+(spec.y||0)+") rotate("+(spec.rotation||0)+") scale("+(spec.scale||1)+")",opacity:spec.opacity??1});
   let node=null;
   if(kind==="rect") node=E("rect",{x:0,y:0,width:spec.width||80,height:spec.height||60,rx:spec.radius||0,fill:spec.fill||"none",stroke:spec.stroke||"none","stroke-width":spec.stroke_width||2},g);
   else if(kind==="circle") node=E("circle",{cx:0,cy:0,r:spec.radius||24,fill:spec.fill||"none",stroke:spec.stroke||"none","stroke-width":spec.stroke_width||2},g);
   else if(kind==="ellipse") node=E("ellipse",{cx:0,cy:0,rx:spec.rx||30,ry:spec.ry||18,fill:spec.fill||"none",stroke:spec.stroke||"none","stroke-width":spec.stroke_width||2},g);
   else if(kind==="path") node=E("path",{d:spec.d||"M0 0",fill:spec.fill||"none",stroke:spec.stroke||"none","stroke-width":spec.stroke_width||3,"stroke-linecap":"round","stroke-linejoin":"round"},g);
   else if(kind==="line") node=E("path",{d:"M0 0 L"+(spec.x2||80)+" "+(spec.y2||0),fill:"none",stroke:spec.stroke||"#f7e8c8","stroke-width":spec.stroke_width||3},g);
   else if(kind==="text"){node=E("text",{x:0,y:0,fill:spec.fill||"#fff","font-size":spec.font_size||28,"font-weight":spec.font_weight||600},g);node.textContent=String(spec.text||"")}
   if(node&&spec.motion)visualAnimations.push({node,baseX:Number(spec.x||0),baseY:Number(spec.y||0),motion:spec.motion});
  });
  return;
 }
 if(type==="spotlight"){
  E("path",{d:"M470 0 L810 0 L1040 625 L240 625Z",fill:"#fff1bf",opacity:.18,filter:"blur(12px)"});
  ellipse(640,600,205,28,"#f9d58d",world,{opacity:.24});
  for(let i=0;i<5;i++){let x=92+i*270,y=520+(i%2)*12,g=E("g",{transform:"translate("+x+" "+y+") scale("+(.82+(i%3)*.08)+")"},world);path("M-30 78 Q-38 31 -20 18 Q0 7 20 18 Q38 34 30 78Z",["#64788a","#9a6c64","#657c69"][i%3],"#263743",2.5,g);path("M-22 31 Q-42 45 -40 66 M22 31 Q42 45 40 66","none","#d6a17f",8,g);path("M-19 76 L-24 106 M19 76 L24 106","none","#354455",10,g);path("M-28 105 L-8 105 M8 105 L28 105","none","#d8c8ae",8,g);ellipse(0,0,22,26,"#d9a27e",g,{stroke:"#805b4e","stroke-width":2});path("M-22 -5 Q-20 -30 3 -29 Q23 -25 22 -5 L15 -13 Q0 -23 -15 -11Z",i%2?"#332c2d":"#514039","#30272b",2,g);ellipse(-8,0,3,4,"#fff",g);ellipse(8,0,3,4,"#fff",g);ellipse(-7,1,1.5,2,"#28303a",g);ellipse(9,1,1.5,2,"#28303a",g);path("M-5 13 Q0 16 5 13","none","#75434a",1.8,g);path("M-45 105 L45 105","none","#6b5145",5,g);}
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
  path(d,"none","#f5c879",9,world,{id:"attention-line",filter:"drop-shadow(0 0 9px #f5c879)"});
  vals.forEach((v,i)=>ellipse(200+i*78,560-v*300,7,7,"#fff0c4"));
  rect(870,160,245,86,"#1f3e4c",world,{rx:18,stroke:"#9bd5c9","stroke-width":2});
  E("text",{x:992,y:215,"text-anchor":"middle","font-size":32,"font-weight":700,fill:"#d8f1df"},world).textContent="REALITY";
 }
}
function draw(s){world.replaceChildren();backdrop(s);renderMotif(s);$("section").textContent=s.section||String(s.environment||"STORY").toUpperCase();$("headline").textContent=s.headline||s.caption||"";$("caption").textContent=s.narration||s.subcaption||"";(s.props||[]).forEach(addProp);return (s.actors||(s.actor?[s.actor]:[])).map(character)}
let current=-1,rigs=[];
window.renderAt=t=>{let idx=PLAN.scenes.findIndex((s,i)=>t>=s.start&&(t<s.end||i===PLAN.scenes.length-1));idx=Math.max(0,idx);const s=PLAN.scenes[idx];if(idx!==current){rigs=draw(s);current=idx}const p=clamp((t-s.start)/(s.end-s.start));visualAnimations.forEach(v=>{const m=v.motion||{},x=mix(Number(m.from_x??v.baseX),Number(m.to_x??v.baseX),ease(p)),y=mix(Number(m.from_y??v.baseY),Number(m.to_y??v.baseY),ease(p)),sc=mix(Number(m.from_scale??1),Number(m.to_scale??1),ease(p));v.node.setAttribute("transform","translate("+x+" "+y+") scale("+sc+")")});rigs.forEach((r,i)=>{const a=r.data,k=interp(a.keyframes,p),pose=k.pose||a.pose||"idle",stride=Math.sin(t*(pose==="run"?13:pose==="walk"?7:2.2)+i),xv=k.x??a.x??(.32+i*.22),yv=k.y??a.y??.82,x=xv>1?xv:xv*1280,y=yv>1?yv:yv*720,scale=k.scale??a.scale??1,facing=(k.facing==="left"||k.facing===-1)?-1:1,face=k.expression||a.expression||"neutral";r.g.setAttribute("transform","translate("+x+" "+y+") scale("+(facing*scale)+" "+scale+")");r.root.setAttribute("transform","translate(0 "+(pose==="jump"?-Math.abs(Math.sin(Math.PI*p))*75:["walk","run"].includes(pose)?-Math.abs(stride)*5:Math.sin(t*2+i)*1.2)+")");const moving=["walk","run"].includes(pose),speed=pose==="run"?1.45:1,legSwing=moving?stride*(pose==="run"?34:23):0;r.leftLeg.pivot.setAttribute("transform","translate(-12 -55) rotate("+legSwing+")");r.rightLeg.pivot.setAttribute("transform","translate(12 -55) rotate("+(-legSwing)+")");r.leftLeg.knee.setAttribute("transform","translate(0 38) rotate("+(moving?Math.max(0,stride)*18:0)+")");r.rightLeg.knee.setAttribute("transform","translate(0 38) rotate("+(moving?Math.max(0,-stride)*18:0)+")");const arm=pose==="wave"?-112:["point","reach"].includes(pose)?-72:pose==="push"?-45:moving?-stride*25:0;r.leftArm.pivot.setAttribute("transform","translate(-24 -130) scale(-1 1) rotate("+arm+")");r.rightArm.pivot.setAttribute("transform","translate(24 -130) scale(1 1) rotate("+(["walk","run"].includes(pose)?stride*25:arm)+")");const elbowAngle=pose==="wave"?-62:["point","reach"].includes(pose)?-28:moving?Math.max(0,stride)*24:0;r.leftArm.elbow.setAttribute("transform","translate(-5 35) rotate("+elbowAngle+")");r.rightArm.elbow.setAttribute("transform","translate(-5 35) rotate("+elbowAngle+")");r.leftArm.wrist.setAttribute("transform","translate(0 47) rotate("+(pose==="wave"?18:0)+")");r.rightArm.wrist.setAttribute("transform","translate(0 47) rotate("+(pose==="wave"?-18:0)+")");r.head.setAttribute("transform","rotate("+(k.head_angle??(pose==="look_back"?-12:0))+")");const gaze=k.gaze_x??0;r.eyes.forEach(({pupil})=>pupil.setAttribute("cx",1+gaze));const brow=face==="angry"?-5:face==="sad"?4:0;r.brows.forEach((b,j)=>b.setAttribute("transform","translate(0 "+(j===0?brow:-brow)+")"));r.mouth.setAttribute("d",["happy","laughing"].includes(face)?"M-9 13 Q0 27 9 13":face==="sad"?"M-8 20 Q0 11 8 20":face==="surprised"?"M-4 12 Q0 9 4 12 Q7 24 0 25 Q-7 24 -4 12Z":"M-7 15 Q0 22 7 15");r.shadow.setAttribute("rx",pose==="jump"?25:42)});
 const c=s.camera||{},z=mix(c.zoom_start||1,c.zoom_end||1.04,ease(p)),pan=(c.pan||0)*1280*ease(p);world.setAttribute("transform","translate("+(-pan)+" 0) translate(640 360) scale("+z+") translate(-640 -360)");const chart=world.querySelector("#attention-line");if(chart){const values=[.18,.25,.23,.39,.34,.52,.47,.68,.63,.78,.73,.9],progress=clamp(p)*(values.length-1),last=Math.floor(progress),fraction=progress-last,points=values.slice(0,last+1).map((v,i)=>[200+i*78,560-v*300]);let d="";points.forEach((pt,i)=>d+=(i?" L":"M")+pt[0]+" "+pt[1]);if(last<values.length-1){const next=values[last+1];d+=" L"+mix(points[points.length-1][0],200+(last+1)*78,fraction)+" "+mix(points[points.length-1][1],560-next*300,fraction)}chart.setAttribute("d",d)}$("progress").style.width=(100*t/PLAN.duration)+"%"};
window.renderAt(0);
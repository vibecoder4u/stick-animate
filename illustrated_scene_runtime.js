const PLAN=__PLAN__,NS="http://www.w3.org/2000/svg",world=document.getElementById("world"),$=id=>document.getElementById(id);
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),mix=(a,b,t)=>a+(b-a)*t,ease=t=>{t=clamp(t);return t*t*(3-2*t)};
const E=(tag,attrs,parent=world)=>{const n=document.createElementNS(NS,tag);Object.entries(attrs||{}).forEach(([k,v])=>n.setAttribute(k,v));parent.appendChild(n);return n};
function path(d,fill,stroke="#302c32",w=2,parent=world,extra={}){return E("path",{d,fill,stroke,"stroke-width":w,"stroke-linecap":"round","stroke-linejoin":"round",...extra},parent)}
function rect(x,y,width,height,fill,parent=world,extra={}){return E("rect",{x,y,width,height,fill,...extra},parent)}
function ellipse(cx,cy,rx,ry,fill,parent=world,extra={}){return E("ellipse",{cx,cy,rx,ry,fill,...extra},parent)}
function backdrop(s){ /* backgrounds must be authored by the script planner */ }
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
 const v=s.visual||{},specs=Array.isArray(v.elements)?v.elements:[];
 visualAnimations=[];
 if(v.background)E("rect",{x:0,y:0,width:1280,height:720,fill:String(v.background)},world);
 const defs=E("defs",{},world);
 (v.gradients||[]).forEach((g,i)=>{
  const id=String(g.id||("ai-gradient-"+i)).replace(/[^a-zA-Z0-9_-]/g,"");
  const grad=E(g.kind==="radial"?"radialGradient":"linearGradient",{id,x1:g.x1??"0%",y1:g.y1??"0%",x2:g.x2??"100%",y2:g.y2??"100%",cx:g.cx??"50%",cy:g.cy??"50%",r:g.r??"50%"},defs);
  (g.stops||[]).forEach(st=>E("stop",{offset:st.offset??"0%","stop-color":st.color||"#fff","stop-opacity":st.opacity??1},grad));
 });
 const add=(spec,parent=world)=>{
  const kind=String(spec.shape||"").toLowerCase(),x=Number(spec.x||0),y=Number(spec.y||0);
  const g=E("g",{transform:"translate("+x+" "+y+") rotate("+(spec.rotation||0)+") scale("+(spec.scale||1)+")",opacity:spec.opacity??1},parent);
  if(kind==="group"){(spec.children||[]).forEach(child=>add(child,g));return g}
  const fill=spec.fill??"none",stroke=spec.stroke??"none",sw=spec.stroke_width??2;let node=null;
  if(kind==="rect")node=E("rect",{x:0,y:0,width:spec.width??80,height:spec.height??60,rx:spec.radius??spec.rx??0,ry:spec.ry??0,fill,stroke,"stroke-width":sw},g);
  else if(kind==="circle")node=E("circle",{cx:0,cy:0,r:spec.radius??24,fill,stroke,"stroke-width":sw},g);
  else if(kind==="ellipse")node=E("ellipse",{cx:0,cy:0,rx:spec.rx??30,ry:spec.ry??18,fill,stroke,"stroke-width":sw},g);
  else if(kind==="path")node=E("path",{d:spec.d||"M0 0",fill,stroke,"stroke-width":sw,"stroke-linecap":"round","stroke-linejoin":"round"},g);
  else if(kind==="line")node=E("path",{d:"M0 0 L"+(spec.x2??80)+" "+(spec.y2??0),fill:"none",stroke:spec.stroke||"#fff","stroke-width":sw},g);
  else if(kind==="polygon"||kind==="polyline")node=E(kind,{points:spec.points||"",fill:kind==="polyline"?"none":fill,stroke,"stroke-width":sw},g);
  else if(kind==="text"){node=E("text",{x:0,y:0,fill:spec.fill||"#fff","font-size":spec.font_size??28,"font-family":spec.font_family||"Arial, sans-serif","font-weight":spec.font_weight||600,"text-anchor":spec.anchor||"start"},g);node.textContent=String(spec.text||"")}
  if(node&&spec.motion)visualAnimations.push({group:g,baseX:x,baseY:y,baseScale:Number(spec.scale||1),rotation:Number(spec.rotation||0),motion:spec.motion});
  return g;
 };
 specs.forEach(spec=>add(spec));
}
function draw(s){world.replaceChildren();backdrop(s);renderMotif(s);$("section").textContent="";$("headline").textContent="";$("caption").textContent=s.narration||"";return (s.actors||(s.actor?[s.actor]:[])).map(character)}
let current=-1,rigs=[];
window.renderAt=t=>{let idx=PLAN.scenes.findIndex((s,i)=>t>=s.start&&(t<s.end||i===PLAN.scenes.length-1));idx=Math.max(0,idx);const s=PLAN.scenes[idx];if(idx!==current){rigs=draw(s);current=idx}const p=clamp((t-s.start)/(s.end-s.start));visualAnimations.forEach(v=>{const m=v.motion||{},x=mix(Number(m.from_x??v.baseX),Number(m.to_x??v.baseX),ease(p)),y=mix(Number(m.from_y??v.baseY),Number(m.to_y??v.baseY),ease(p)),sc=mix(Number(m.from_scale??v.baseScale),Number(m.to_scale??v.baseScale),ease(p));v.group.setAttribute("transform","translate("+x+" "+y+") rotate("+v.rotation+") scale("+sc+")")});rigs.forEach((r,i)=>{const a=r.data,k=interp(a.keyframes,p),pose=k.pose||a.pose||"idle",stride=Math.sin(t*(pose==="run"?13:pose==="walk"?7:2.2)+i),xv=k.x??a.x??(.32+i*.22),yv=k.y??a.y??.82,x=xv>1?xv:xv*1280,y=yv>1?yv:yv*720,scale=k.scale??a.scale??1,facing=(k.facing==="left"||k.facing===-1)?-1:1,face=k.expression||a.expression||"neutral";r.g.setAttribute("transform","translate("+x+" "+y+") scale("+(facing*scale)+" "+scale+")");r.root.setAttribute("transform","translate(0 "+(pose==="jump"?-Math.abs(Math.sin(Math.PI*p))*75:["walk","run"].includes(pose)?-Math.abs(stride)*5:Math.sin(t*2+i)*1.2)+")");const moving=["walk","run"].includes(pose),speed=pose==="run"?1.45:1,legSwing=moving?stride*(pose==="run"?34:23):0;r.leftLeg.pivot.setAttribute("transform","translate(-12 -55) rotate("+legSwing+")");r.rightLeg.pivot.setAttribute("transform","translate(12 -55) rotate("+(-legSwing)+")");r.leftLeg.knee.setAttribute("transform","translate(0 38) rotate("+(moving?Math.max(0,stride)*18:0)+")");r.rightLeg.knee.setAttribute("transform","translate(0 38) rotate("+(moving?Math.max(0,-stride)*18:0)+")");const arm=pose==="wave"?-112:["point","reach"].includes(pose)?-72:pose==="push"?-45:moving?-stride*25:0;r.leftArm.pivot.setAttribute("transform","translate(-24 -130) scale(-1 1) rotate("+arm+")");r.rightArm.pivot.setAttribute("transform","translate(24 -130) scale(1 1) rotate("+(["walk","run"].includes(pose)?stride*25:arm)+")");const elbowAngle=pose==="wave"?-62:["point","reach"].includes(pose)?-28:moving?Math.max(0,stride)*24:0;r.leftArm.elbow.setAttribute("transform","translate(-5 35) rotate("+elbowAngle+")");r.rightArm.elbow.setAttribute("transform","translate(-5 35) rotate("+elbowAngle+")");r.leftArm.wrist.setAttribute("transform","translate(0 47) rotate("+(pose==="wave"?18:0)+")");r.rightArm.wrist.setAttribute("transform","translate(0 47) rotate("+(pose==="wave"?-18:0)+")");r.head.setAttribute("transform","rotate("+(k.head_angle??(pose==="look_back"?-12:0))+")");const gaze=k.gaze_x??0;r.eyes.forEach(({pupil})=>pupil.setAttribute("cx",1+gaze));const brow=face==="angry"?-5:face==="sad"?4:0;r.brows.forEach((b,j)=>b.setAttribute("transform","translate(0 "+(j===0?brow:-brow)+")"));r.mouth.setAttribute("d",["happy","laughing"].includes(face)?"M-9 13 Q0 27 9 13":face==="sad"?"M-8 20 Q0 11 8 20":face==="surprised"?"M-4 12 Q0 9 4 12 Q7 24 0 25 Q-7 24 -4 12Z":"M-7 15 Q0 22 7 15");r.shadow.setAttribute("rx",pose==="jump"?25:42)});
 const c=s.camera||{},z=mix(c.zoom_start||1,c.zoom_end||1.04,ease(p)),pan=(c.pan||0)*1280*ease(p);world.setAttribute("transform","translate("+(-pan)+" 0) translate(640 360) scale("+z+") translate(-640 -360)");const chart=world.querySelector("#attention-line");if(chart){const values=[.18,.25,.23,.39,.34,.52,.47,.68,.63,.78,.73,.9],progress=clamp(p)*(values.length-1),last=Math.floor(progress),fraction=progress-last,points=values.slice(0,last+1).map((v,i)=>[200+i*78,560-v*300]);let d="";points.forEach((pt,i)=>d+=(i?" L":"M")+pt[0]+" "+pt[1]);if(last<values.length-1){const next=values[last+1];d+=" L"+mix(points[points.length-1][0],200+(last+1)*78,fraction)+" "+mix(points[points.length-1][1],560-next*300,fraction)}chart.setAttribute("d",d)}$("progress").style.width=(100*t/PLAN.duration)+"%"};
window.renderAt(0);
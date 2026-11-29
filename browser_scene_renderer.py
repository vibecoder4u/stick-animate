from __future__ import annotations
"""HTML/CSS/SVG scene compositor. Samples AI-authored scenes deterministically into MP4."""
import argparse, html, json, subprocess, tempfile, wave, io
from pathlib import Path
from typing import Any
from PIL import Image
from playwright.sync_api import sync_playwright

W,H,FPS=1280,720,24
PALETTES={
"bedroom":("#23364b","#e8b183","#354b59"),"home":("#26394c","#e9b887","#40565f"),
"room":("#28384b","#e9b887","#40515c"),"street":("#35485e","#f0b47d","#56616b"),
"city":("#34485f","#f0b47d","#56616b"),"cafe":("#584238","#e7b57c","#765641"),
"office":("#354657","#e6c18d","#56606a"),"park":("#416b58","#f2c47f","#557c58"),
"forest":("#315e4d","#efc17e","#3e694c"),"beach":("#3496b1","#ffcf87","#dfbd83"),
"river":("#2b849e","#f4c27b","#498b79"),"underwater":("#07516d","#5bd0d0","#0b7890"),
"mountain":("#536b83","#f4bc83","#687c8c"),"train":("#34485d","#f0b77c","#56606b"),
"platform":("#34485d","#f0b77c","#56606b")}
def esc(x): return html.escape(str(x or ""),quote=True)
def env_key(s):
 raw=s.get("environment","room")
 if isinstance(raw,dict): raw=raw.get("type") or raw.get("name") or raw.get("location") or raw.get("description") or "room"
 txt=(str(raw)+" "+str(s.get("description",""))).lower()
 for k,words in [("underwater",("underwater","ocean floor")),("beach",("beach","shore","seaside","ocean")),("river",("river","stream","waterfall")),("forest",("forest","woods","jungle","trees")),("mountain",("mountain","cliff","summit")),("cafe",("cafe","coffee shop","restaurant")),("office",("office","workplace","meeting room")),("bedroom",("bedroom","apartment","home","living room")),("train",("train","railway","station","platform")),("park",("park","garden","playground")),("city",("city","street","road","sidewalk"))]:
  if k in str(raw).lower() or any(w in txt for w in words): return k
 return "room"
def actor_svg(a,i):
 accent=a.get("accent_rgb",[70+i*25%130,145,185])
 try: coat="#"+"".join("%02x"%max(0,min(255,int(v))) for v in accent[:3])
 except Exception: coat="#527f9e"
 hair="#e7e1d3" if str(a.get("hair","")).lower()=="white" else "#382b28"
 wardrobe=str(a.get("wardrobe","jacket"))
 clothing='<path d="M-43-78 Q0-101 43-78 L59 0 L-59 0Z" fill="'+coat+'" stroke="#182734" stroke-width="5"/>'
 if wardrobe=="coat": clothing='<path d="M-42-82 L-22-94 L0-79 L22-94 L42-82 L59 0 L-59 0Z" fill="'+coat+'" stroke="#182734" stroke-width="5"/><path d="M0-80 L0 0" stroke="#f0d5ad" stroke-width="4"/>'
 return '<svg viewBox="-100 -190 200 410"><ellipse cy="207" rx="57" ry="12" fill="#101b22" opacity=".3"/><path d="M-23 0L-31 94L-35 192M23 0L31 94L38 192" stroke="#29313a" stroke-width="19" stroke-linecap="round" fill="none"/><path d="M-35 192l-20 8M38 192l21 8" stroke="#17232e" stroke-width="16" stroke-linecap="round"/>'+clothing+'<path d="M-40-73Q-70-50-61-4M40-73Q70-50 61-4" fill="none" stroke="'+coat+'" stroke-width="18" stroke-linecap="round"/><rect x="-12" y="-112" width="24" height="25" rx="9" fill="#bd8567"/><ellipse cy="-137" rx="48" ry="52" fill="#c98f70" stroke="#704b3b" stroke-width="3"/><path d="M-46-124Q-40-169 0-168Q42-168 48-126Q18-144-4-137Q-25-132-46-124Z" fill="'+hair+'"/><path d="M-29-133q9-7 17 0M12-133q9-7 17 0" stroke="#382b28" stroke-width="4" fill="none"/><ellipse cx="-20" cy="-119" rx="4" ry="6" fill="#202a31"/><ellipse cx="20" cy="-119" rx="4" ry="6" fill="#202a31"/><path d="M-10-98Q0-91 11-99" stroke="#814d46" stroke-width="3" fill="none"/></svg>'
def env_art(k):
 return {
 "bedroom":'<div class="window"></div><div class="picture"></div><div class="lamp"></div><div class="rug"></div><div class="sofa"></div><div class="plant"></div>',
 "room":'<div class="window"></div><div class="picture"></div><div class="shelf"></div><div class="rug"></div><div class="plant"></div>',
 "street":'<div class="skyline"></div><div class="store"></div><div class="lamp"></div><div class="road"></div>',
 "city":'<div class="skyline"></div><div class="store"></div><div class="lamp"></div><div class="road"></div>',
 "cafe":'<div class="menu">TODAY’S MENU</div><div class="cwindow"></div><div class="table"></div><div class="cup"></div>',
 "office":'<div class="window"></div><div class="desk"></div><div class="monitor"></div><div class="chair"></div>',
 "forest":'<div class="hills"></div><div class="tree t1"></div><div class="tree t2"></div><div class="tree t3"></div><div class="path"></div>',
 "park":'<div class="hills"></div><div class="tree t1"></div><div class="tree t2"></div><div class="path"></div>',
 "beach":'<div class="sun"></div><div class="water"></div><div class="shore"></div><div class="palm"></div>',
 "river":'<div class="sun"></div><div class="hills"></div><div class="water"></div><div class="shore"></div>',
 "underwater":'<div class="under-glow"></div><div class="reef"></div><div class="bubbles">◦　○　◦　○　◦</div>',
 "mountain":'<div class="mountains"></div><div class="snow"></div><div class="path"></div>',
 "train":'<div class="station"></div><div class="train"></div><div class="rails"></div>',
 "platform":'<div class="station"></div><div class="train"></div><div class="rails"></div>'
 }.get(k,'<div class="window"></div><div class="rug"></div>')
CSS=r"""
*{box-sizing:border-box}html,body{margin:0;width:1280px;height:720px;overflow:hidden;font-family:Arial,sans-serif}#frame{position:relative;width:1280px;height:720px;overflow:hidden;background:linear-gradient(var(--sky),var(--ground));isolation:isolate}#world{position:absolute;inset:-2%;transform-origin:center 55%}
.window,.cwindow{position:absolute;right:13%;top:10%;width:290px;height:245px;border:13px solid #344b5b;background:linear-gradient(145deg,#8bc3d1,#f5c18b);box-shadow:0 15px 40px #101a2b66}.window:before{content:"";position:absolute;left:50%;height:100%;width:9px;background:#344b5b}.window:after{content:"";position:absolute;top:50%;height:9px;width:100%;background:#344b5b}.picture{position:absolute;left:13%;top:17%;width:170px;height:125px;border:12px solid #795e4a;background:linear-gradient(135deg,#eab77d,#789d8d);transform:rotate(-3deg)}.shelf{position:absolute;left:8%;top:55%;width:220px;height:13px;background:#75533d}.lamp{position:absolute;right:7%;top:48%;width:13px;height:155px;background:#4b4a48}.lamp:before{content:"";position:absolute;left:-33px;top:-28px;width:80px;height:50px;background:#edc58b;clip-path:polygon(20% 0,80% 0,100% 100%,0 100%);filter:drop-shadow(0 0 22px #ffd99a)}.rug{position:absolute;left:20%;bottom:4%;width:55%;height:25%;border-radius:50%;background:radial-gradient(ellipse,#a47d64,#6b5b50)}.sofa{position:absolute;left:34%;bottom:10%;width:390px;height:130px;border-radius:35px 35px 14px 14px;background:#526c70;box-shadow:inset 0 15px #718985,0 18px 18px #1119}.plant{position:absolute;left:6%;bottom:25%;width:75px;height:145px;background:#5b4638;clip-path:polygon(38% 100%,62% 100%,60% 50%,100% 20%,60% 43%,54% 0,43% 42%,0 17%,38% 52%)}.skyline{position:absolute;inset:0 0 25%;background:linear-gradient(#344e69,#e0a77e 75%,#a56c57);clip-path:polygon(0 0,100% 0,100% 100%,87% 100%,87% 15%,70% 15%,70% 100%,55% 100%,55% 38%,37% 38%,37% 100%,20% 100%,20% 25%,8% 25%,8% 100%,0 100%)}.store{position:absolute;left:8%;bottom:24%;width:260px;height:180px;background:#33475a;border:10px solid #b68c6b}.store:after{content:"OPEN";display:block;background:#f0c57f;color:#47372c;padding:9px;text-align:center}.road{position:absolute;bottom:0;height:27%;width:100%;background:linear-gradient(#9b8979,#514d4b);border-top:10px solid #c4a789}.menu{position:absolute;left:8%;top:12%;padding:20px 30px;background:#263d43;color:#f6d6a5;font-size:25px;letter-spacing:4px}.cwindow{left:50%;right:auto}.table,.desk{position:absolute;bottom:25%;left:32%;width:42%;height:18px;background:#875e42;box-shadow:0 14px 0 #523a30}.cup{position:absolute;left:57%;bottom:30%;width:58px;height:48px;background:#e9e2d4;border-radius:4px 4px 17px 17px}.monitor{position:absolute;left:49%;bottom:44%;width:180px;height:120px;background:#172c3a;border:10px solid #aab3b0}.chair{position:absolute;left:62%;bottom:17%;width:105px;height:150px;background:#4b5e69;border-radius:25px}.hills{position:absolute;bottom:22%;width:100%;height:45%;background:#5b8868;clip-path:polygon(0 65%,18% 15%,38% 58%,61% 4%,84% 60%,100% 28%,100% 100%,0 100%)}.tree{position:absolute;bottom:22%;width:170px;height:380px;background:#5b4635;clip-path:polygon(45% 100%,53% 100%,54% 30%,100% 48%,55% 20%,78% 25%,50% 0,20% 27%,0 52%,44% 32%)}.t1{left:5%;transform:scale(1.2);background:#345b49}.t2{right:8%;transform:scale(1.4);background:#2b5947}.t3{left:38%;transform:scale(.8);background:#4e7450}.path{position:absolute;bottom:0;left:36%;width:36%;height:29%;background:#c1a17c;clip-path:polygon(42% 0,58% 0,100% 100%,0 100%)}.sun{position:absolute;right:15%;top:10%;width:100px;height:100px;border-radius:50%;background:#ffe2a2;box-shadow:0 0 70px #ffe0a077}.water{position:absolute;top:38%;bottom:20%;width:100%;background:repeating-linear-gradient(177deg,#2387a1 0 24px,#4aa7b0 25px 28px);animation:wave 4s ease-in-out infinite alternate}.shore{position:absolute;bottom:0;width:100%;height:23%;background:#dfbd83;clip-path:polygon(0 20%,100% 0,100% 100%,0 100%)}.palm{position:absolute;left:13%;bottom:17%;width:18px;height:260px;background:#76513b;transform:rotate(9deg)}.palm:before{content:"";position:absolute;top:-12px;left:-90px;width:190px;height:70px;background:#367b59;clip-path:polygon(50% 100%,0 0,42% 70%,30% 0,55% 70%,100% 0,62% 100%)}.under-glow{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 0,#65d5d055,transparent 70%)}.reef{position:absolute;bottom:0;width:100%;height:25%;background:#1b716c;clip-path:polygon(0 80%,12% 35%,23% 85%,39% 30%,50% 90%,68% 35%,82% 75%,100% 25%,100% 100%,0 100%)}.bubbles{position:absolute;inset:0;color:#c7f5ed88;font-size:55px;animation:bubbles 8s linear infinite}.mountains{position:absolute;inset:10% 0 25%;background:#657e92;clip-path:polygon(0 100%,18% 20%,30% 68%,49% 0,66% 76%,82% 15%,100% 100%)}.snow{position:absolute;inset:10% 0 50%;background:#e2e6e4;clip-path:polygon(18% 20%,24% 40%,20% 34%,30% 68%,49% 0,57% 35%,51% 24%,66% 76%,82% 15%,89% 44%,83% 34%)}.station{position:absolute;inset:12% 0 28%;background:linear-gradient(135deg,#26394a,#52616a)}.train{position:absolute;left:37%;bottom:30%;width:38%;height:28%;border-radius:22px 22px 5px 5px;background:#526d79;border:8px solid #d0c5ad}.train:after{content:"";position:absolute;inset:15% 8%;background:repeating-linear-gradient(90deg,#b6d2d2 0 44px,#40596a 45px 57px)}.rails{position:absolute;bottom:0;width:100%;height:24%;background:repeating-linear-gradient(0deg,#4b5153 0 7px,#272e34 8px 25px)}.actor{position:absolute;width:230px;height:410px;transform:translateX(-50%);transform-origin:50% 100%;filter:drop-shadow(0 16px 14px #0a172955)}.actor svg{width:100%;height:100%;overflow:visible}.walk svg{animation:bob .55s ease-in-out infinite alternate}.run svg{animation:bob .28s ease-in-out infinite alternate}.caption{position:absolute;z-index:20;left:5%;top:5%;max-width:72%;padding:13px 20px;border-radius:12px;background:#142435df;color:white;font-size:25px;font-weight:800;box-shadow:0 8px 24px #101a2b55}.sub{display:block;margin-top:7px;color:#c8e2e7;font-size:15px;font-weight:500}.phone{position:absolute;right:18%;bottom:26%;width:75px;height:132px;border:9px solid #18212b;border-radius:16px;background:linear-gradient(150deg,#8ac3d0,#344b68);box-shadow:0 12px 30px #101c2c77}.bubble{position:absolute;right:10%;top:18%;padding:18px 24px;border-radius:24px 24px 5px 24px;background:#f6f0e5;color:#34414b;font-size:24px;box-shadow:0 12px 32px #101c2c55;animation:float 4s ease-in-out infinite}.thought{position:absolute;left:12%;top:18%;padding:18px 26px;border-radius:30px;background:#f4eee3;color:#384a57;font-size:24px;box-shadow:0 12px 30px #101c2c44;animation:float 3s ease-in-out infinite}.grain{position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,#ffffff03 0 1px,transparent 1px 4px)}@keyframes bob{to{transform:translateY(-8px) rotate(1deg)}}@keyframes float{50%{transform:translateY(-13px)}}@keyframes wave{to{transform:translateX(-30px);opacity:.6}}@keyframes bubbles{to{transform:translateY(-90px)}}
"""
HTML=r"""<!doctype html><html><head><meta charset="utf-8"><style>__CSS__</style></head><body><div id="frame"><div id="world"><div id="env"></div><div id="actors"></div><div id="props"></div></div><div id="caption" class="caption"></div><div class="grain"></div></div><script>
const d=__DATA__;function clamp(x,a,b){return Math.max(a,Math.min(b,x))}function ease(x){return x*x*(3-2*x)}
function sample(k,p){if(!k||!k.length)return{x:640,y:610,pose:"idle"};if(p<=k[0].t)return k[0];for(let i=0;i<k.length-1;i++){let a=k[i],b=k[i+1];if(p<=b.t){let u=ease((p-a.t)/Math.max(.0001,b.t-a.t)),o={...a};for(let n of ["x","y","rotation"])if(n in a&&n in b)o[n]=a[n]+(b[n]-a[n])*u;if(u>.5)o.pose=b.pose||o.pose;return o}}return k[k.length-1]}
function renderAt(t){let s=d.scenes.find(x=>t>=x.start&&t<x.end)||d.scenes[d.scenes.length-1],p=clamp((t-s.start)/(s.end-s.start),0,1),c=s.camera||{},f=document.getElementById("frame"),w=document.getElementById("world");f.style.setProperty("--sky",s._palette[0]);f.style.setProperty("--ground",s._palette[2]);document.getElementById("env").innerHTML=s._environment;
let a=s.actors||[];if(s.actor&&!a.includes(s.actor))a=[s.actor,...a];document.getElementById("actors").innerHTML=a.map((v,i)=>{let k=sample(v.keyframes,p),x=k.x??(420+i*300),y=k.y??610;return '<div class="actor '+(k.pose||'idle')+'" style="left:'+(x/1280*100)+'%;bottom:'+(100-y/720*100+4)+'%;transform:translateX(-50%) scale('+(v.scale||1)+')">'+v._svg+'</div>'}).join("");
let desc=(s.description||"").toLowerCase(),props="";if(/phone|reply|message|text/.test(desc))props+='<div class="phone"></div>';if(/reply|message|text|conversation/.test(desc))props+='<div class="bubble">…</div>';if(/think|mind|wonder|imagin|uncertain/.test(desc))props+='<div class="thought">What if…?</div>';document.getElementById("props").innerHTML=props;
let cap=document.getElementById("caption");cap.innerHTML=(s.caption||"").replace(/[<>]/g,"")+(s.subcaption?'<span class="sub">'+String(s.subcaption).replace(/[<>]/g,"")+'</span>':'');cap.style.opacity=String(Math.min(1,p*6,(1-p)*6));let z0=c.zoom_start??c.zoom??1,z1=c.zoom_end??1.045;w.style.transform='translateX('+(-((c.pan||0)*640)*ease(p))+'px) scale('+(z0+(z1-z0)*ease(p))+')';f.style.filter=s.lighting_mood==="night"?"brightness(.72)":s.lighting_mood==="warm"?"saturate(1.12)":"none"}
window.renderAt=renderAt;renderAt(0);
</script></body></html>"""
def build_html(plan):
 scenes=[]
 for original in plan["scenes"]:
  s=dict(original);k=env_key(s);s["_palette"]=PALETTES[k];s["_environment"]=env_art(k)
  actors=s.get("actors") or ([s["actor"]] if s.get("actor") else [])
  for i,a in enumerate(actors):a["_svg"]=actor_svg(a,i)
  s["actors"]=actors;scenes.append(s)
 payload=json.dumps({"scenes":scenes},ensure_ascii=False).replace("</","<\\/")
 return HTML.replace("__CSS__",CSS).replace("__DATA__",payload)
def silent_audio(path,duration):
 rate=22050
 with wave.open(str(path),"wb") as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(rate);remaining=int(duration*rate);chunk=b"\0\0\0\0"*8192
  while remaining:n=min(remaining,8192);w.writeframesraw(chunk[:n*4]);remaining-=n
def render(source,output):
 plan=json.loads(source.read_text(encoding="utf-8"));duration=float(plan["duration"]);fps=int(plan.get("fps",FPS))
 if not plan.get("scenes"):raise ValueError("Storyboard has no scenes")
 output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix="browser-story-") as td:
  audio=Path(td)/"audio.wav";silent_audio(audio,duration)
  cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(output)]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"]);page=browser.new_page(viewport={"width":W,"height":H},device_scale_factor=1)
    page.set_content(build_html(plan),wait_until="load");page.wait_for_timeout(80)
    for n in range(round(duration*fps)):
     page.evaluate("(t)=>window.renderAt(t)",n/fps)
     frame=Image.open(io.BytesIO(page.screenshot(type="jpeg",quality=88))).convert("RGB")
     proc.stdin.write(frame.tobytes())
    browser.close()
   proc.stdin.close();err=proc.stderr.read() if proc.stderr else b""
   if proc.wait()!=0:raise RuntimeError(err.decode("utf-8","replace")[-3000:])
  except Exception:
   if proc.stdin and not proc.stdin.closed:proc.stdin.close()
   proc.kill();proc.wait();raise
 if not output.exists() or output.stat().st_size<100000:raise RuntimeError("Browser renderer failed to create a valid MP4")
 print(f"Browser-composited MP4: {output} ({output.stat().st_size:,} bytes)")
def main():
 p=argparse.ArgumentParser();p.add_argument("--script",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();render(a.script,a.output)
if __name__=="__main__":main()

from __future__ import annotations
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

TEMPLATE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;width:1280px;height:720px;overflow:hidden;background:#080e19;font-family:Arial,sans-serif}
#stage{position:relative;width:1280px;height:720px;overflow:hidden;color:#f7f4ed;background:radial-gradient(ellipse at 50% 10%,#30475e,#101d30 55%,#070c15)}
#ambient{position:absolute;inset:-10%;background:radial-gradient(circle at 20% 30%,#54b7c522,transparent 30%),radial-gradient(circle at 80% 70%,#e9a75b22,transparent 28%)}
#label{position:absolute;left:76px;top:48px;color:#8bd2d2;letter-spacing:4px;font-size:15px;font-weight:bold}
#headline{position:absolute;left:76px;top:82px;max-width:900px;font-size:45px;line-height:1.1;font-weight:750;letter-spacing:-1.5px;text-shadow:0 8px 30px #0009}
#caption{position:absolute;left:80px;top:190px;max-width:760px;font-size:19px;line-height:1.5;color:#c5d4df}
#art{position:absolute;inset:0;transition:opacity .3s}
#footer{position:absolute;bottom:32px;left:78px;color:#8fa7b8;font-size:13px;letter-spacing:2px}
#progress{position:absolute;bottom:0;left:0;height:4px;background:linear-gradient(90deg,#69d0d1,#f0b66d);width:0}
@keyframes float{50%{transform:translateY(-12px)}}@keyframes pulse{50%{opacity:.35;transform:scale(1.08)}}
</style></head><body><main id="stage"><div id="ambient"></div><div id="label"></div><div id="headline"></div><div id="caption"></div><svg id="art" viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg"></svg><div id="footer">A VISUAL STORY · HTML MOTION STUDIO</div><div id="progress"></div></main>
<script>
const PLAN=__PLAN__,NS='http://www.w3.org/2000/svg';
const el=id=>document.getElementById(id), art=el('art');
function n(tag,a,p=art){const e=document.createElementNS(NS,tag);Object.keys(a).forEach(k=>e.setAttribute(k,a[k]));p.appendChild(e);return e}
function txt(x,y,s,size=18,color='#fff',weight=600){const e=n('text',{x:x,y:y,fill:color,'font-size':size,'font-weight':weight,'font-family':'Arial'});e.textContent=s;return e}
function person(x,y,scale,shirt){const g=n('g',{transform:'translate('+x+' '+y+') scale('+scale+')',class:'actor'});n('ellipse',{cx:0,cy:5,rx:43,ry:10,fill:'#02060c',opacity:.6},g);n('path',{d:'M-22 -78 L-29 -5 L-48 0 L-42 8 L-7 4 L0 -48 L13 4 L43 8 L51 0 L28 -12 L22 -78Z',fill:shirt,stroke:'#293c4e','stroke-width':5},g);n('path',{d:'M-20 -72 L-55 -25 M20 -72 L54 -28',stroke:shirt,'stroke-width':14,'stroke-linecap':'round'},g);n('rect',{x:-8,y:-105,width:16,height:27,rx:7,fill:'#d6a17d'},g);n('circle',{cx:0,cy:-127,r:26,fill:'#d6a17d',stroke:'#765348','stroke-width':3},g);n('path',{d:'M-25 -133 Q-18 -160 8 -153 Q25 -149 24 -127 Q7 -140 -25 -133',fill:'#302a2b'},g);return g}
function crowd(){for(let i=0;i<13;i++){let x=70+i*95,y=540+(i%3)*10,g=n('g',{transform:'translate('+x+' '+y+') scale(.8)',opacity:.7});n('circle',{cx:0,cy:-65,r:22,fill:'#748693'},g);n('path',{d:'M-36 0 Q-32 -48 0 -48 Q32 -48 36 0Z',fill:'#2a4051'},g)}}
function eye(x,y){let g=n('g',{style:'animation:float 4s ease-in-out infinite'});n('path',{d:'M'+(x-42)+' '+y+' Q'+x+' '+(y-35)+' '+(x+42)+' '+y+' Q'+x+' '+(y+35)+' '+(x-42)+' '+y+'Z',fill:'#f5f0e6',stroke:'#68adbd','stroke-width':3},g);n('circle',{cx:x,cy:y,r:15,fill:'#70b9c9'},g);n('circle',{cx:x,cy:y,r:7,fill:'#1b3041'},g)}
function graph(){n('path',{d:'M680 570V330 M680 570H1110',stroke:'#7895a8','stroke-width':3,fill:'none'});let pts=[];for(let i=0;i<=30;i++){let x=680+i*14,y=555-(Math.sin(i/4)*.16+.25+i/30*.5)*210;pts.push(x+','+y)}n('polyline',{points:pts.join(' '),fill:'none',stroke:'#f2b76d','stroke-width':7,'stroke-linecap':'round','stroke-linejoin':'round'});txt(690,610,'PERCEIVED ATTENTION',16,'#a9c2d0',700)}
function draw(s){art.replaceChildren();el('label').textContent=s.section||'THE PSYCHOLOGY OF ATTENTION';el('headline').textContent=s.headline||s.title||s.description||'A closer look at the mind';el('caption').textContent=s.caption||s.narration||'';let v=(s.visual&&s.visual.type||s.visual_type||'').toLowerCase();if(!v){let w=((s.description||'')+' '+(s.narration||'')).toLowerCase();v=/audience|stage|watch|spotlight|crowd/.test(w)?'spotlight':/graph|chart|data/.test(w)?'graph':/compare|reality|imagine/.test(w)?'split':'cinematic'}if(v==='spotlight'||v==='stage'){crowd();n('path',{d:'M560 0H760L900 535H420Z',fill:'#f6d99a',opacity:.09});n('ellipse',{cx:650,cy:360,rx:250,ry:360,fill:'#f8dba0',opacity:.06});person(650,570,1.25,'#e7e9e5');for(let i=0;i<5;i++)eye(420+i*112,330-(i%2)*35);txt(80,640,'THE SPOTLIGHT EFFECT',16,'#8ecbd3',700)}else if(v==='split'||v==='comparison'){n('rect',{x:70,y:270,width:535,height:300,rx:24,fill:'#101e31',stroke:'#64849a','stroke-width':2});n('rect',{x:675,y:270,width:535,height:300,rx:24,fill:'#101e31',stroke:'#64849a','stroke-width':2});txt(110,315,'WHAT YOU IMAGINE',20,'#f1b66e',700);txt(715,315,'WHAT IS ACTUALLY HAPPENING',18,'#81cbd0',700);person(335,540,.9,'#e4e9ed');for(let i=0;i<4;i++)eye(150+i*110,405+(i%2)*35);for(let i=0;i<5;i++)n('circle',{cx:740+i*90,cy:420,r:23,fill:'#8396a3',opacity:.4});txt(720,520,'Most people are focused on themselves.',17,'#c3d1dc',600)}else if(v==='graph'){person(330,585,1.1,'#e6e9e8');graph()}else{person(880,585,1.2,'#e6e9e8');n('circle',{cx:880,cy:420,r:170,fill:'none',stroke:'#76cbd0','stroke-width':2,'stroke-dasharray':'8 14'});for(let i=0;i<6;i++){let a=i*Math.PI/3;n('circle',{cx:880+Math.cos(a)*210,cy:420+Math.sin(a)*150,r:9,fill:'#f0b66d'})}}}
let current=-1;window.renderAt=function(t){let i=PLAN.scenes.findIndex((s,j)=>t>=Number(s.start)-1e-6&&(t<Number(s.end)-1e-6||j===PLAN.scenes.length-1));i=Math.max(0,i);let s=PLAN.scenes[i];if(i!==current){draw(s);current=i}el('progress').style.width=(100*t/PLAN.duration)+'%';let d=Math.sin(t*.7)*5;el('ambient').style.transform='translate('+d+'px '+(-d*.6)+'px)';art.style.transform='translate('+Math.sin(t*.23)*5+'px '+Math.cos(t*.19)*3+'px) scale('+(1+.012*Math.sin(t*.4))+')'};
window.renderAt(0);
</script></body></html>"""


def load_plan(path):
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("scenes"),list) or not data["scenes"]: raise ValueError("Scene plan needs scenes")
    data["duration"]=float(data.get("duration") or max(float(s["end"]) for s in data["scenes"]))
    data["fps"]=int(data.get("fps") or 30)
    if data["duration"]<=0 or not 1<=data["fps"]<=60: raise ValueError("Invalid duration or fps")
    end=0.0
    for i,s in enumerate(data["scenes"]):
        start,stop=float(s["start"]),float(s["end"])
        # Scenes must form one continuous timeline: no overlaps and no silent gaps.
        if abs(start-end)>.001 or stop<=start or stop>data["duration"]+.001:
            raise ValueError("Invalid scene timing or timeline gap at index "+str(i))
        end=stop
    if abs(end-data["duration"])>.02: raise ValueError("Scenes must cover full duration")
    return data


def render(script, output, fps=None):
    plan=load_plan(Path(script))
    if fps: plan["fps"]=fps
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    html_path=output.with_suffix(".html")
    doc=TEMPLATE.replace("__PLAN__",json.dumps(plan,ensure_ascii=False).replace("</","<\\\\/"))
    html_path.write_text(doc,encoding="utf-8")
    frames=Path(tempfile.mkdtemp(prefix="html-motion-")); count=round(plan["duration"]*plan["fps"])
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
            page=browser.new_page(viewport={"width":1280,"height":720},device_scale_factor=1)
            page.goto(html_path.resolve().as_uri(),wait_until="networkidle")
            for i in range(count):
                page.evaluate("(t)=>window.renderAt(t)",i/plan["fps"])
                page.screenshot(path=str(frames/("frame-%06d.png"%i)))
            browser.close()
        subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(plan["fps"]),"-i",str(frames/"frame-%06d.png"),"-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True)
    finally: shutil.rmtree(frames,ignore_errors=True)
    return output


def main():
    ap=argparse.ArgumentParser(description="HTML/CSS/SVG motion design renderer")
    ap.add_argument("--script",required=True);ap.add_argument("--output",required=True);ap.add_argument("--fps",type=int)
    a=ap.parse_args();out=render(a.script,a.output,a.fps);print("Rendered",out,out.stat().st_size,"bytes")


if __name__=="__main__": main()

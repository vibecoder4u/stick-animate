from __future__ import annotations
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
RUNTIME=ROOT/"html_motion_runtime.js"
ILLUSTRATED_RUNTIME=ROOT/"illustrated_scene_runtime.js"
TEMPLATE=r"""<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;width:1280px;height:720px;overflow:hidden;background:#101a26;font-family:Arial,sans-serif}
#stage{position:relative;width:1280px;height:720px;overflow:hidden;background:#101a26;color:#f7f4ed}
#world{position:absolute;inset:0;width:1280px;height:720px;transform-origin:50% 50%}
#art{position:absolute;inset:0;width:1280px;height:720px;overflow:hidden}
#section{position:absolute;left:64px;top:38px;color:#b4e2df;letter-spacing:3px;font-size:15px;font-weight:700;text-shadow:0 2px 8px #0008}
#headline{position:absolute;left:64px;top:72px;max-width:850px;font-size:34px;line-height:1.12;font-weight:750;text-shadow:0 3px 18px #000b}
#caption{position:absolute;left:66px;bottom:55px;max-width:760px;font-size:19px;line-height:1.35;color:#f1eee4;text-shadow:0 2px 9px #000c}
#progress{position:absolute;bottom:0;left:0;height:4px;background:linear-gradient(90deg,#69d0d1,#f0b66d);width:0}
</style></head><body><main id="stage"><svg id="art" viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg"><g id="world"></g></svg><div id="section"></div><div id="headline"></div><div id="caption"></div><div id="progress"></div></main><script>__RUNTIME__</script></body></html>"""
def load_plan(path):
 data=json.loads(Path(path).read_text(encoding="utf-8"))
 if not isinstance(data.get("scenes"),list) or not data["scenes"]: raise ValueError("Scene plan needs scenes")
 data["duration"]=float(data.get("duration") or max(float(s["end"]) for s in data["scenes"]));data["fps"]=int(data.get("fps") or 30)
 if data["duration"]<=0 or not 1<=data["fps"]<=60: raise ValueError("Invalid duration or fps")
 end=0.0
 for i,s in enumerate(data["scenes"]):
  start,stop=float(s["start"]),float(s["end"])
  if abs(start-end)>.001 or stop<=start or stop>data["duration"]+.001: raise ValueError("Invalid scene timing or timeline gap at index "+str(i))
  end=stop
 if abs(end-data["duration"])>.02: raise ValueError("Scenes must cover full duration")
 return data
def render(script,output,fps=None,renderer="illustrated"):
 plan=load_plan(script)
 if fps: plan["fps"]=fps
 runtime_path=ILLUSTRATED_RUNTIME if renderer=="illustrated" else RUNTIME
 if not runtime_path.is_file(): raise FileNotFoundError("HTML animation runtime is missing: "+str(runtime_path))
 output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);html_path=output.with_suffix(".html")
 runtime=runtime_path.read_text(encoding="utf-8").replace("__PLAN__",json.dumps(plan,ensure_ascii=False).replace("</","<\\/"))
 html_path.write_text(TEMPLATE.replace("__RUNTIME__",runtime),encoding="utf-8")
 frames=Path(tempfile.mkdtemp(prefix="html-cartoon-"));count=round(plan["duration"]*plan["fps"])
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"]);page=browser.new_page(viewport={"width":1280,"height":720},device_scale_factor=1)
   page.goto(html_path.resolve().as_uri(),wait_until="networkidle")
   for i in range(count):
    page.evaluate("(t)=>window.renderAt(t)",i/plan["fps"]);page.screenshot(path=str(frames/("frame-%06d.png"%i)))
   browser.close()
  subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(plan["fps"]),"-i",str(frames/"frame-%06d.png"),"-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True)
 finally: shutil.rmtree(frames,ignore_errors=True)
 return output
def main():
 ap=argparse.ArgumentParser(description="HTML/SVG articulated cartoon animation renderer");ap.add_argument("--script",required=True);ap.add_argument("--output",required=True);ap.add_argument("--fps",type=int);ap.add_argument("--renderer",choices=("illustrated","legacy"),default="illustrated")
 a=ap.parse_args();out=render(a.script,a.output,a.fps,a.renderer);print("Rendered",out,out.stat().st_size,"bytes")
if __name__=="__main__": main()

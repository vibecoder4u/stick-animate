from __future__ import annotations
"""Turn plain script text into an animation plan using Groq.

The local fallback exists for CI/demo environments without credentials. It segments
and interprets arbitrary paragraphs; it is deliberately not a topic-specific fixture.
"""
import argparse, json, os, re, urllib.request, urllib.error
from pathlib import Path

SYSTEM = """You are a visual director for a general-purpose 2D/2.5D SVG animation engine.
Convert the supplied narration into a coherent visual story. Invent scene-specific
visuals; do not reuse a fixed sequence or force a recurring setting. Return ONLY JSON
with keys title, duration, fps, scenes. Each scene: start, end, section, headline,
narration, environment (short natural-language setting), actors (array), props (array),
camera {zoom_start,zoom_end,pan}, visual {type,description,elements}. elements is a scene-specific list of generic SVG primitives: shape rect/circle/ellipse/path/line/text, x,y,width,height,radius,rx,ry,d,text,fill,stroke,stroke_width,font_size,opacity,rotation,scale,motion {from_x,to_x,from_y,to_y,from_scale,to_scale}. Compose original diagrams, machines, architecture, objects and visual metaphors from these primitives; do not choose from a fixed scene list. Each actor: id, x,y,
scale, facing, shirt_color,pants_color,skin_color,hair_color,expression,keyframes.
Coordinates x/y may be normalized 0..1 or pixels. keyframes use t 0..1, x,y,pose,
expression,facing. Use only available generic poses: idle, walk, run, jump, wave,
point, reach, push, look_back. Props: type,x,y. Use different compositions and
environments when the script changes. Make the visuals literal and metaphorical where
useful, but do not use decorative charts unless the narration calls for data. Avoid
animals unless the script explicitly requires them. No captions that invent facts.
Every scene MUST contain visual.elements with at least 8 meaningful SVG primitives. Draw a complete scene with background planes, depth layers, subjects, objects, lighting and diagrams on a 1280x720 canvas using pixel coordinates. Use visual.background and visual.gradients where useful, and groups with children for complex artwork. All meaningful props must be drawn in visual.elements. Never rely on renderer-selected backgrounds, stock motifs, fixed scene lists or topic keyword rules. Vary composition, palette, framing, silhouettes and visual grammar per narrative beat. Actors are optional; object-led scenes may contain no people. Choose scene count and duration from the script. Output valid JSON, no markdown."""
def local_plan(text: str) -> dict:
    paragraphs=[re.sub(r"\s+"," ",p).strip() for p in re.split(r"\n\s*\n|(?<=[.!?])\s+(?=[A-Z])",text) if p.strip()]
    if len(paragraphs)<2: paragraphs=re.split(r"(?<=[.!?])\s+",text.strip())
    paragraphs=[p for p in paragraphs if p]
    if not paragraphs: raise ValueError("Script is empty")
    # A generic text-driven fallback: scenes are derived from supplied script segments.
    chunks=paragraphs[:6]; duration=max(18,len(chunks)*5); per=duration/len(chunks)
    scenes=[]
    for i,line in enumerate(chunks):
        lo=line.lower()
        env="interior workspace" if any(w in lo for w in ("work","office","plan","computer","team")) else "outdoor public place"
        props=[]
        for word,kind in (("water","water vessel"),("river","river bank"),("city","city buildings"),("bridge","bridge"),("book","book"),("phone","phone"),("machine","machine"),("tree","tree"),("money","coins")):
            if word in lo: props.append({"type":kind,"x":.72,"y":.78})
        scenes.append({"start":round(i*per,3),"end":round((i+1)*per,3),"section":f"PART {i+1}","headline":line[:92],"narration":line,"environment":env,"actors":[{"id":"narrator","x":.43 if i%2==0 else .58,"y":.84,"scale":1.22,"expression":"thoughtful" if "?" in line else "neutral","keyframes":[{"t":0,"pose":"idle","x":.43 if i%2==0 else .58,"y":.84},{"t":1,"pose":"point" if props else "walk","x":.48 if i%2==0 else .53,"y":.84,"expression":"happy" if i==len(chunks)-1 else "neutral"}]}],"props":props,"camera":{"zoom_start":1.0,"zoom_end":1.045,"pan":0.025 if i%2 else -0.02},"visual":{"type":"narrative","description":line}})
    scenes[-1]["end"]=duration
    return {"title":text[:70],"duration":duration,"fps":24,"planning_mode":"local_fallback","scenes":scenes}
def groq_plan(text: str, model: str) -> dict:
    key=os.environ.get("GROQ_API_KEY")
    if not key: raise RuntimeError("GROQ_API_KEY is not set")
    payload={"model":model,"temperature":0.65,"response_format":{"type":"json_object"},"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":"Create a visual plan for this script. Script is plain text; do not assume scene data exists.\n\n"+text}]}
    req=urllib.request.Request("https://api.groq.com/openai/v1/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=90) as r: result=json.loads(r.read())
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode("utf-8","replace")
        if exc.code==403:
            raise RuntimeError(f"Groq rejected model {model} with HTTP 403. This is commonly an organization/project model-permission restriction; check Groq Console > Settings > Limits and Project Limits. Provider response: {detail}") from exc
        if exc.code==429:
            raise RuntimeError(f"Groq rate limit reached (HTTP 429). Retry later; provider response: {detail}") from exc
        raise RuntimeError(f"Groq API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Groq network/timeout error: {exc.reason}") from exc
    plan=json.loads(result["choices"][0]["message"]["content"]);plan["planning_mode"]="groq"
    return plan
def validate(plan: dict, require_visuals: bool = False) -> dict:
    scenes=plan.get("scenes")
    if not isinstance(scenes,list) or not scenes: raise ValueError("Planner returned no scenes")
    end=float(plan.get("duration") or scenes[-1]["end"]); cursor=0.0
    for i,s in enumerate(scenes):
        a,b=float(s["start"]),float(s["end"])
        if abs(a-cursor)>.03 or b<=a: raise ValueError(f"Invalid scene timeline at {i}")
        s.setdefault("actors",[]);s.setdefault("props",[]);s.setdefault("environment","AI-authored composition")
        if require_visuals:
            elements=(s.get("visual") or {}).get("elements")
            if plan.get("planning_mode") != "groq": raise ValueError("Acceptance requires a real Groq-generated plan")
            if not isinstance(elements,list) or len(elements)<8: raise ValueError(f"Scene {i} lacks an AI-authored SVG composition (need at least 8 primitives)")
        cursor=b
    if abs(cursor-end)>.03: raise ValueError("Scene timeline does not cover duration")
    plan["duration"]=end;plan["fps"]=int(plan.get("fps",24))
    return plan
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--script",required=True);ap.add_argument("--output",required=True);ap.add_argument("--model",default="openai/gpt-oss-120b");ap.add_argument("--allow-local-fallback",action="store_true");ap.add_argument("--require-groq",action="store_true")
    a=ap.parse_args();text=Path(a.script).read_text(encoding="utf-8").strip()
    if not text: raise SystemExit("Script file is empty")
    try: plan=groq_plan(text,a.model)
    except Exception as exc:
        if not a.allow_local_fallback: raise
        print("Groq unavailable; using generic text-derived fallback:",str(exc))
        plan=local_plan(text)
    plan=validate(plan,require_visuals=a.require_groq);Path(a.output).parent.mkdir(parents=True,exist_ok=True);Path(a.output).write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Created {len(plan['scenes'])} scenes using {plan.get('planning_mode')} planner")
if __name__=="__main__": main()

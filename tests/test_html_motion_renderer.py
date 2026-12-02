import json, unittest
from pathlib import Path
from html_motion_renderer import load_plan, TEMPLATE

ROOT=Path(__file__).resolve().parent
class HtmlMotionTests(unittest.TestCase):
 def test_demo_plan_and_browser_timeline(self):
  p=load_plan(ROOT/"fixtures"/"html_motion_attention_trap.json")
  self.assertEqual(p["fps"],30)
  self.assertIn("__RUNTIME__",TEMPLATE)
  self.assertEqual(len(p["scenes"]),4)
 def test_three_character_rig_fixture_and_expression_library(self):
  root=Path(__file__).resolve().parents[1]
  runtime=(root/"html_motion_runtime.js").read_text(encoding="utf-8")
  fixture=json.loads((ROOT/"fixtures"/"html_cartoon_rig_demo.json").read_text(encoding="utf-8"))
  self.assertIn("function actorRig",runtime)
  self.assertIn("function pose",runtime)
  for expression in ("happy","sad","angry","surprised","scared","confused","neutral","laughing"):
   self.assertIn(expression+":[",runtime)
  self.assertEqual(len(fixture["scenes"][0]["actors"]),3)
  self.assertEqual(fixture["fps"],24)
 def test_illustrated_runtime_is_default_and_legacy_remains_available(self):
  root=Path(__file__).resolve().parents[1]
  illustrated=(root/"illustrated_scene_runtime.js").read_text(encoding="utf-8")
  legacy=(root/"html_motion_runtime.js").read_text(encoding="utf-8")
  renderer=(root/"html_motion_renderer.py").read_text(encoding="utf-8")
  self.assertIn("function character",illustrated)
  self.assertIn("function backdrop",illustrated)
  self.assertIn("function addProp",illustrated)
  self.assertIn("hair_color",illustrated)
  self.assertIn("shirt_color",illustrated)
  self.assertIn("function actorRig",legacy)
  self.assertIn('renderer="illustrated"',renderer)
  self.assertIn('default="illustrated"',renderer)
  self.assertIn('choices=("illustrated","legacy")',renderer)
  self.assertIn('ILLUSTRATED_RUNTIME if renderer=="illustrated" else RUNTIME',renderer)
 def test_illustrated_character_has_articulated_limbs_and_facial_controls(self):
  root=Path(__file__).resolve().parents[1]
  runtime=(root/"illustrated_scene_runtime.js").read_text(encoding="utf-8")
  for feature in ("function leg(side)","function arm(side)","const knee=E(","const elbow=E(","const wrist=E(","const brows=[","const eyes=[]","r.leftArm.elbow.setAttribute","r.rightLeg.knee.setAttribute","r.eyes.forEach"):
   self.assertIn(feature,runtime)
  self.assertNotIn("r.legL.setAttribute",runtime)
 def test_rejects_timeline_gap(self):
  f=ROOT/"fixtures"/"_invalid_temp.json"
  f.write_text(json.dumps({"duration":4,"fps":30,"scenes":[{"start":0,"end":1},{"start":2,"end":4}]}))
  try:
   with self.assertRaises(ValueError): load_plan(f)
  finally: f.unlink(missing_ok=True)
if __name__=="__main__": unittest.main()

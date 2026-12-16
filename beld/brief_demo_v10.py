from pathlib import Path

from beld.brief.parser import parse_prompt
from beld.rules.loader import load_rules
from beld.planner.generator import generate_layout, generate_layout_candidates
from beld.export import export_json, export_svg
from beld.rendering import SVGRenderer

prompt = "Design a legal 2 bedroom house for a 500 m2 plot in Vadodara with one car parking, open kitchen, and natural light."
brief = parse_prompt(prompt)
brief.site.road_side = brief.site.road_side or "north"
brief.preferences.parking_slots = 1 if brief.preferences.parking_slots == 0 else brief.preferences.parking_slots
rules = load_rules(jurisdiction="vadodara")
print("BRIEF:", brief)
print("CANDIDATES:")
for name, rooms, s in generate_layout_candidates(brief, rules):
    print(name, s, len(rooms))
plan = generate_layout(brief, rules)
OUT_DIR = Path(__file__).resolve().parent.parent
export_svg(plan, str(OUT_DIR / "output_layout_v10.svg"), renderer=SVGRenderer(scale=40, margin=30))
export_json(plan, str(OUT_DIR / "output_layout_v10.json"))
print(plan.metadata)

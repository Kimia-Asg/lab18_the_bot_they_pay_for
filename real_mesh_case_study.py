"""
RegGuard-Mini -- real-mesh case study (Audi_R8_2017.stl, user-supplied).

This is NOT a generalized upgrade to check_r1.py / check_r2.py. Those scripts
remain simple and correct for well-formed single-body input (the synthetic
test geometries). This script documents what it actually took to get a
trustworthy measurement out of a real downloaded STL, and is meant to be
read alongside the findings, not run blindly on other files.

WHAT WAS FOUND (investigated interactively before writing this script):
1. The raw file has 3,545 disconnected mesh components, not one clean body.
2. 3,341 of them are 2-face flat quads: a full-extent floor plane at z=0
   and several backdrop panels at z=2.877m. These are studio/render
   scenery bundled into the download, NOT part of the vehicle. Naively
   bounding-boxing the whole file gives implausible "car" dimensions
   (~7.9m wide) because of this.
3. After excluding components with <=10 faces (a heuristic, see
   LIMITATIONS below), 204 components remain: the body panels and 4
   wheels (each exactly 1,152 faces, each touching z~0.0008m -- the
   ground-contact points).
4. The car-only bounding box is X=2.038m, Y=4.415m, Z=1.241m. Matched
   against public reference figures for this vehicle (length ~4.42m,
   height ~1.24m), this means the mesh's natural axis convention is
   X=width, Y=length, Z=height -- DIFFERENT from the [length(X), width(Y),
   height(Z)] convention check_r1.py assumes, which was based on how the
   synthetic test boxes were built. This axis mismatch is invisible unless
   you already know the vehicle's real dimensions to check against.

LIMITATIONS OF THIS SCRIPT (stated, not hidden):
- The "<=10 faces = scenery" filter is a heuristic tuned to this file. A
  real vehicle mesh with genuinely tiny detail parts (bolts, badges) could
  be wrongly excluded by the same rule.
- Wheel identification (face count == 1152) is specific to this exact
  file's tessellation. It is not a general wheel-detection method.
- The axis remapping (X=width, Y=length, Z=height) was determined by
  matching against known real-world dimensions for THIS car. There is no
  general way to auto-detect axis convention from geometry alone; a
  different downloaded model could use yet another convention.
- This script does not attempt to solve axis-convention detection or
  scenery-filtering in general -- it documents one real case.
"""
import json
import time
import trimesh
import yaml

INPUT_PATH = "geometries/Audi_R8_2017.stl"

print(f"[TRIGGER] Input received: {INPUT_PATH}")
mesh = trimesh.load(INPUT_PATH)
print(f"[VALIDATE] Loaded mesh: {len(mesh.faces)} faces total, watertight={mesh.is_watertight}")

components = mesh.split(only_watertight=False)
print(f"[INSPECT] {len(components)} disconnected components found")

scenery = [c for c in components if len(c.faces) <= 10]
real_car_parts = [c for c in components if len(c.faces) > 10]
print(f"[FILTER] Excluded {len(scenery)} components as scenery (<=10 faces each, heuristic)")
print(f"[FILTER] {len(real_car_parts)} components kept as vehicle geometry")

wheels = [c for c in real_car_parts if len(c.faces) == 1152]
body_only = [c for c in real_car_parts if len(c.faces) != 1152]
print(f"[FILTER] Identified {len(wheels)} wheel components (face-count heuristic, file-specific)")

# R1: overall dimensions, wheels included, axes remapped (X=width, Y=length, Z=height)
car_combined = trimesh.util.concatenate(real_car_parts)
raw_extents = car_combined.bounding_box.extents  # [x, y, z]
width_m, length_m, height_m = round(float(raw_extents[0]), 3), round(float(raw_extents[1]), 3), round(float(raw_extents[2]), 3)
print(f"[MEASURE-R1] Axis-corrected dimensions: length={length_m}m width={width_m}m height={height_m}m "
      f"[ASSUMPTION: axis remap X=width,Y=length,Z=height, determined by matching known real-world R8 dimensions -- not auto-detected]")

# R2: underbody clearance, wheels EXCLUDED (wheels touch ground by definition, would read as ~0 clearance)
body_combined = trimesh.util.concatenate(body_only)
clearance_m = round(float(body_combined.bounds[0][2]), 3)
print(f"[MEASURE-R2] Underbody clearance (wheels excluded): {clearance_m}m "
      f"[ASSUMPTION: world z=0 is ground plane, same as check_r2.py; wheels excluded via file-specific heuristic]")

with open("rules.yaml") as f:
    rules = yaml.safe_load(f)["rules"]
r1_rule = next(r for r in rules if r["id"] == "R1")
r2_rule = next(r for r in rules if r["id"] == "R2")

# R1 verdict
r1_limits = r1_rule["limits"]
width_ok = width_m <= r1_limits["width_m"]
height_ok = height_m <= r1_limits["height_m"]
r1_verdict = "PASS" if (width_ok and height_ok) else "FAIL"
print(f"[DECIDE-R1] verdict: {r1_verdict}")

# R2 verdict
r2_threshold = r2_rule["limits"]["min_clearance_m"]
r2_verdict = "PASS" if clearance_m >= r2_threshold else "FAIL"
print(f"[DECIDE-R2] verdict: {r2_verdict}")

report = {
    "input_file": INPUT_PATH,
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "case_study_note": "Real downloaded mesh required manual scenery filtering and axis remapping -- see script docstring. NOT proof that check_r1.py/check_r2.py handle arbitrary real meshes unmodified.",
    "raw_component_count": len(components),
    "scenery_components_excluded": len(scenery),
    "wheel_components_identified": len(wheels),
    "r1": {
        "regulation": r1_rule["regulation"],
        "measured": {"length_m": length_m, "width_m": width_m, "height_m": height_m},
        "limit": r1_limits,
        "verdict": r1_verdict,
    },
    "r2": {
        "regulation": r2_rule["regulation"],
        "measured": {"ground_clearance_m": clearance_m},
        "limit": {"min_clearance_m": r2_threshold},
        "verdict": r2_verdict,
        "note": "Real R8-class vehicles are known to have low ground clearance; this FAIL is plausible for the vehicle class, not necessarily evidence of a modeling error.",
    },
}

with open("outputs/audi_r8_case_study_report.json", "w") as f:
    json.dump(report, f, indent=2)
print("[ACTION] Report written to outputs/audi_r8_case_study_report.json")

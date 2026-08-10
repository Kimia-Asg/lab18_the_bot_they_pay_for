"""
RegGuard-Mini -- R2 single-workflow slice.

INPUT:   one STL file path (vehicle geometry)
DECIDE:  ground clearance vs. the R2 threshold in rules.yaml
BUILD:   trigger (CLI arg) -> transform (load, validate, measure min z) -> action (verdict + JSON record)
VERIFY:  run against ground_clearance_ok.stl (expect PASS) and ground_clearance_fail.stl (expect FAIL)

NAMED ASSUMPTION (logged every run, not hidden): world z=0 is treated as the
ground plane, and the mesh's lowest point is read directly as ground
clearance. This mesh has no wheels modeled -- a real vehicle mesh would need
wheel-contact-patch detection to get a true clearance figure, since a real
underbody's lowest point usually is NOT the ground-touching point (the wheels
are). This is a known gap in this MVP slice, not a solved problem.
"""
import sys
import json
import time
import os
import yaml
import trimesh


def load_and_validate(path):
    print(f"[TRIGGER] Input received: {path}")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Input file not found: {path}")
    mesh = trimesh.load(path)
    print(f"[VALIDATE] Loaded mesh: {len(mesh.faces)} faces, watertight={mesh.is_watertight}")
    if len(mesh.faces) == 0:
        raise ValueError("Mesh has no faces -- invalid geometry, aborting")
    return mesh


def measure_ground_clearance(mesh):
    min_z = float(mesh.bounds[0][2])
    print(f"[MEASURE] min_z = {min_z:.3f} m  [ASSUMPTION: world z=0 is the ground plane; no wheel-contact detection]")
    if min_z < 0:
        print("[WARNING] min_z is negative -- mesh sits below the assumed ground plane; result unreliable")
    return min_z


def check_r2(clearance_m, rule):
    threshold = rule["limits"]["min_clearance_m"]
    verdict = "PASS" if clearance_m >= threshold else "FAIL"
    record = {
        "rule_id": rule["id"],
        "regulation": rule["regulation"],
        "measured": {"ground_clearance_m": round(clearance_m, 3)},
        "limit": {"min_clearance_m": threshold},
        "verdict": verdict,
    }
    print(f"[DECIDE] Rule {rule['id']} verdict: {verdict}")
    return record


def main():
    if len(sys.argv) != 2:
        print("Usage: python check_r2.py <path_to_stl>")
        sys.exit(1)
    input_path = sys.argv[1]

    with open("rules.yaml") as f:
        rules = yaml.safe_load(f)["rules"]
    r2_rule = next(r for r in rules if r["id"] == "R2")

    mesh = load_and_validate(input_path)
    clearance_m = measure_ground_clearance(mesh)
    record = check_r2(clearance_m, r2_rule)

    report = {
        "input_file": input_path,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ground_plane_assumption": "world z=0 assumed to be pavement; no wheel-contact detection in this mesh",
        "check": record,
    }

    out_name = os.path.splitext(os.path.basename(input_path))[0]
    out_path = f"outputs/{out_name}_report.json"
    os.makedirs("outputs", exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"[ACTION] Report written to {out_path}")


if __name__ == "__main__":
    main()

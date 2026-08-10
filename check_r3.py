"""
RegGuard-Mini -- R3 single-workflow slice.

INPUT:   one STL file path (bumper COMPONENT geometry, not the whole vehicle)
DECIDE:  bumper z-band (min_z to max_z) vs. the R3 band in rules.yaml
BUILD:   trigger (CLI arg) -> transform (load, validate, measure z-band) -> action (verdict + JSON record)
VERIFY:  run against bumper_compliant.stl (expect PASS) and bumper_fail.stl (expect FAIL)

NAMED ASSUMPTION (logged every run, not hidden): reuses R2's ground-plane
assumption -- world z=0 is treated as the ground plane. Also assumes the
input file contains ONLY the bumper component, not the full vehicle body;
feeding this a full-vehicle mesh (like reference_car.stl) would measure the
wrong thing and is not validated against.

CITATION HONESTY NOTE: the 0.40-0.50m band in rules.yaml is an illustrative
figure, not verified against the official UNECE pedestrian-protection text.
See rules.yaml and project_plan.md for that flag -- do not treat this as a
real regulatory citation without checking the source.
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


def measure_bumper_band(mesh):
    min_z = float(mesh.bounds[0][2])
    max_z = float(mesh.bounds[1][2])
    print(f"[MEASURE] bumper z-band = [{min_z:.3f}, {max_z:.3f}] m  "
          f"[ASSUMPTION: world z=0 is the ground plane, reused from R2; "
          f"input assumed to be the bumper component only]")
    return min_z, max_z


def check_r3(min_z, max_z, rule):
    limits = rule["limits"]
    lower_ok = min_z >= limits["min_bumper_height_m"]
    upper_ok = max_z <= limits["max_bumper_height_m"]
    verdict = "PASS" if (lower_ok and upper_ok) else "FAIL"
    failed_fields = []
    if not lower_ok:
        failed_fields.append("min_bumper_height_m")
    if not upper_ok:
        failed_fields.append("max_bumper_height_m")
    record = {
        "rule_id": rule["id"],
        "regulation": rule["regulation"],
        "measured": {"min_z_m": round(min_z, 3), "max_z_m": round(max_z, 3)},
        "limit": limits,
        "verdict": verdict,
        "failed_fields": failed_fields,
    }
    print(f"[DECIDE] Rule {rule['id']} verdict: {verdict} (failed_fields: {failed_fields or 'none'})")
    return record


def main():
    if len(sys.argv) != 2:
        print("Usage: python check_r3.py <path_to_bumper_stl>")
        sys.exit(1)
    input_path = sys.argv[1]

    with open("rules.yaml") as f:
        rules = yaml.safe_load(f)["rules"]
    r3_rule = next(r for r in rules if r["id"] == "R3")

    mesh = load_and_validate(input_path)
    min_z, max_z = measure_bumper_band(mesh)
    record = check_r3(min_z, max_z, r3_rule)

    report = {
        "input_file": input_path,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ground_plane_assumption": "world z=0 assumed to be pavement (reused from R2); input assumed to be the bumper component only",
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

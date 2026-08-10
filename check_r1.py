"""
RegGuard-Mini -- R1 single-workflow slice.

INPUT:   one STL file path (vehicle geometry)
DECIDE:  width_m / height_m vs. the R1 limits in rules.yaml
BUILD:   trigger (CLI arg) -> transform (load, normalize, measure) -> action (verdict + JSON record)
VERIFY:  run against reference_car.stl (expect PASS) and illegal_car.stl (expect FAIL)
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


def normalize(mesh):
    extents = mesh.bounding_box.extents
    max_extent = max(extents)
    if max_extent > 100:
        unit_assumption = "max extent > 100 -> assuming millimeters, converting to meters (x0.001)"
        scale = 0.001
    else:
        unit_assumption = "max extent <= 100 -> assuming meters already, no conversion"
        scale = 1.0
    print(f"[NORMALIZE] Raw bounding-box extents: {list(extents)} | {unit_assumption}")
    return extents * scale, unit_assumption


def get_dimensions(extents_m):
    # Box built as [length(X), width(Y), height(Z)]
    length, width, height = extents_m
    dims = {
        "length_m": round(float(length), 3),
        "width_m": round(float(width), 3),
        "height_m": round(float(height), 3),
    }
    print(f"[MEASURE] length={dims['length_m']}m width={dims['width_m']}m height={dims['height_m']}m")
    return dims


def check_r1(dimensions, rule):
    limits = rule["limits"]
    width_ok = dimensions["width_m"] <= limits["width_m"]
    height_ok = dimensions["height_m"] <= limits["height_m"]
    verdict = "PASS" if (width_ok and height_ok) else "FAIL"
    failed_fields = []
    if not width_ok:
        failed_fields.append("width_m")
    if not height_ok:
        failed_fields.append("height_m")
    record = {
        "rule_id": rule["id"],
        "regulation": rule["regulation"],
        "measured": {"width_m": dimensions["width_m"], "height_m": dimensions["height_m"]},
        "limit": {"width_m": limits["width_m"], "height_m": limits["height_m"]},
        "verdict": verdict,
        "failed_fields": failed_fields,
    }
    print(f"[DECIDE] Rule {rule['id']} verdict: {verdict} (failed_fields: {failed_fields or 'none'})")
    return record


def main():
    if len(sys.argv) != 2:
        print("Usage: python check_r1.py <path_to_stl>")
        sys.exit(1)
    input_path = sys.argv[1]

    with open("rules.yaml") as f:
        rules = yaml.safe_load(f)["rules"]
    r1_rule = next(r for r in rules if r["id"] == "R1")

    mesh = load_and_validate(input_path)
    extents_m, unit_assumption = normalize(mesh)
    dimensions = get_dimensions(extents_m)
    record = check_r1(dimensions, r1_rule)

    report = {
        "input_file": input_path,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "unit_assumption": unit_assumption,
        "measured_dimensions": dimensions,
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

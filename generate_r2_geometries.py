"""
Generates two synthetic geometries for R2 (ground clearance) with EXACTLY
known clearance values.

ASSUMPTION, stated up front: world z=0 is treated as the ground plane
(pavement). Each box is translated so its lowest face sits at a controlled
height above z=0. This models "underbody height above pavement" only --
there are no wheels in this mesh, so this is not the same measurement a
real wheel-contact-aware tool would produce. That gap is a named limitation,
not hidden.

ground_clearance_ok.stl   -> clearance = 0.150 m (above the 0.12 m R2 threshold)
ground_clearance_fail.stl -> clearance = 0.080 m (below the 0.12 m R2 threshold)
"""
import trimesh
import os

OUT_DIR = "geometries"
os.makedirs(OUT_DIR, exist_ok=True)

LENGTH = 4.5
WIDTH = 1.9
HEIGHT = 1.5

def make_body_at_clearance(clearance_m):
    box = trimesh.creation.box(extents=[LENGTH, WIDTH, HEIGHT])
    # trimesh.creation.box is centered at the origin -> bottom face starts at z = -HEIGHT/2
    # translate upward so the bottom face lands exactly at z = clearance_m
    shift_z = clearance_m + HEIGHT / 2
    box.apply_translation([0, 0, shift_z])
    return box

COMPLIANT_CLEARANCE = 0.150
FAIL_CLEARANCE = 0.080

compliant = make_body_at_clearance(COMPLIANT_CLEARANCE)
compliant.export(os.path.join(OUT_DIR, "ground_clearance_ok.stl"))

low = make_body_at_clearance(FAIL_CLEARANCE)
low.export(os.path.join(OUT_DIR, "ground_clearance_fail.stl"))

print(f"ground_clearance_ok.stl   -> bottom face (clearance) = {COMPLIANT_CLEARANCE} m")
print(f"ground_clearance_fail.stl -> bottom face (clearance) = {FAIL_CLEARANCE} m")

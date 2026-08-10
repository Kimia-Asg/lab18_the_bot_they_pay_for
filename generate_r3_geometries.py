"""
Generates two synthetic bumper-component geometries (box proxies, not a real
bumper mesh) with EXACTLY known vertical position, so R3 verification has a
known ground truth.

R3 checks a BUMPER COMPONENT file, not the whole-vehicle file R1/R2 use --
in a real pipeline the bumper is plausibly exported as its own trim-part
STL, so this mirrors that rather than needing boolean mesh operations to
carve a bumper out of the full-body box.

Reuses R2's ground-plane assumption: world z=0 = pavement.

bumper_compliant.stl : lower edge z=0.42, upper edge z=0.48 -> inside [0.40, 0.50] band
bumper_fail.stl      : lower edge z=0.30, upper edge z=0.36 -> below the band (too low)
"""
import trimesh
import os

OUT_DIR = "geometries"
os.makedirs(OUT_DIR, exist_ok=True)

# Bumper strip extents = [length(X), depth(Y), height(Z)], meters
LENGTH = 1.2
DEPTH = 0.15
HEIGHT = 0.06

compliant = trimesh.creation.box(extents=[LENGTH, DEPTH, HEIGHT])
compliant.apply_translation([0, 0, 0.45])  # center at z=0.45 -> spans [0.42, 0.48]
compliant.export(os.path.join(OUT_DIR, "bumper_compliant.stl"))

fail = trimesh.creation.box(extents=[LENGTH, DEPTH, HEIGHT])
fail.apply_translation([0, 0, 0.33])  # center at z=0.33 -> spans [0.30, 0.36]
fail.export(os.path.join(OUT_DIR, "bumper_fail.stl"))

print("Ground truth:")
print(f"  bumper_compliant.stl -> z range [0.420, 0.480] (band is [0.40, 0.50])")
print(f"  bumper_fail.stl      -> z range [0.300, 0.360] (below the band)")

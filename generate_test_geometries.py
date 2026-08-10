"""
Generates two synthetic vehicle geometries (box proxies, not a real car mesh)
with EXACTLY known dimensions, so R1 verification has a known ground truth
instead of relying on a found/downloaded model of uncertain provenance.

reference_car.stl : compliant   (width and height under R1 limits)
illegal_car.stl    : same shape, width scaled up to breach the R1 width limit
"""
import trimesh
import os

OUT_DIR = "geometries"
os.makedirs(OUT_DIR, exist_ok=True)

# Box extents = [length(X), width(Y), height(Z)], meters
LENGTH = 4.5
WIDTH = 1.9
HEIGHT = 1.5

reference = trimesh.creation.box(extents=[LENGTH, WIDTH, HEIGHT])
reference.export(os.path.join(OUT_DIR, "reference_car.stl"))

WIDTH_SCALE = 1.45  # 1.9 * 1.45 = 2.755 m, which exceeds the 2.55 m R1 limit
illegal_width = WIDTH * WIDTH_SCALE
illegal = trimesh.creation.box(extents=[LENGTH, illegal_width, HEIGHT])
illegal.export(os.path.join(OUT_DIR, "illegal_car.stl"))

print("Ground truth:")
print(f"  reference_car.stl -> length={LENGTH} width={WIDTH} height={HEIGHT}")
print(f"  illegal_car.stl   -> length={LENGTH} width={illegal_width:.3f} height={HEIGHT}")

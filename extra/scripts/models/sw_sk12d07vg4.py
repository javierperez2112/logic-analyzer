"""Simple 3D model of the Hanxia HX SK12D07VG4-T right-angle SMD slide switch (datasheet rev 03, L2-6).

Footprint frame (KiCad model axes: x right, y up = -footprint y, z up). Origin = centre pad.
Body 8.7 x 4.5 mm (footprint y -1.25..3.25), 4.8 mm high; actuator 2 x 2 mm, 4 mm out of the front face,
centre 2.8 mm above the board, drawn in the position toward pad 3 (x 0..2); shell legs into the slots at x +-4.15.
Usage: python sw_sk12d07vg4.py <out.step>
"""
import sys
import cadquery as cq

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

body = box(-4.35, 4.35, -3.25, 1.25, 0, 4.8)
act = box(0.0, 2.0, -7.25, -3.25, 1.8, 3.8)
legs = box(-4.35, -3.95, -1.5, -0.5, -1.0, 0).union(box(3.95, 4.35, -1.5, -0.5, -1.0, 0))
pins = box(-2.5, -1.5, 0.0, 2.6, 0, 0.3).union(box(-0.5, 0.5, 0.0, 2.6, 0, 0.3)).union(box(1.5, 2.5, 0.0, 2.6, 0, 0.3))
asm = cq.Assembly()
asm.add(body, name='body', color=cq.Color(0.55, 0.55, 0.58))
asm.add(act, name='actuator', color=cq.Color(0.08, 0.08, 0.08))
asm.add(legs.union(pins), name='pins', color=cq.Color(0.85, 0.85, 0.85))
asm.save(sys.argv[1], 'STEP')
print('ok', sys.argv[1])

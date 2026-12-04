"""Known answers for nose_radius_comp (run: python test_nose_radius_comp.py)"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nose_radius_comp import NoseComp, block

def parse(l):
    m = re.match(r'G(\d+) X([-\d.]+) Z([-\d.]+)(?: R([-\d.]+))?', l)
    return {'G': int(m[1]), 'X': float(m[2]), 'Z': float(m[3]), 'R': float(m[4] or 0)}

CASES = [
    ('NLX finish C1, nose 0.4', 'OD', 0.4, 0,
     ['G1 X68 Z0', 'G1 X70 Z-1', 'G1 X70 Z-20'],
     ['G1 X67.5314 Z0', 'G1 X70.0 Z-1.2343', 'G1 X70.0 Z-20.4']),
    ('LTA+ATL convex R5', 'OD', 0.4, 0,
     ['G1 X30 Z0', 'G1 X40 Z0', 'G3 X50 Z-5 R5', 'G1 X50 Z-20', 'G1 X60 Z-20'],
     ['G1 X29.2 Z0', 'G1 X39.2 Z0', 'G3 X50.0 Z-5.4 R5.4', 'G1 X50.0 Z-20.0', 'G1 X59.2 Z-20.0']),
    ('concave fillet R3', 'OD', 0.4, 0,
     ['G1 X30 Z0', 'G1 X40 Z-10', 'G1 X40 Z-17', 'G2 X46 Z-20 R3', 'G1 X60 Z-20'],
     ['G1 X29.6944 Z0', 'G1 X40.0 Z-10.3056', 'G1 X40.0 Z-17.4', 'G2 X45.2 Z-20.0 R2.6', 'G1 X59.2 Z-20.0']),
    ('ATA S-curve', 'OD', 0.4, 0,
     ['G1 X30 Z0', 'G1 X40 Z0', 'G3 X50 Z-5 R5', 'G2 X60 Z-10 R5', 'G1 X60 Z-20'],
     ['G1 X29.2 Z0', 'G1 X39.2 Z0', 'G3 X50.0 Z-5.4 R5.4', 'G2 X60.0 Z-9.9826 R4.6', 'G1 X60.0 Z-20.4']),
    ('ID convex R5', 'ID', 0.4, 0,
     ['G1 X60 Z0', 'G1 X50 Z0', 'G2 X40 Z-5 R5', 'G1 X40 Z-20', 'G1 X30 Z-20'],
     ['G1 X60.8 Z0', 'G1 X50.8 Z0', 'G2 X40.0 Z-5.4 R5.4', 'G1 X40.0 Z-20.0', 'G1 X30.8 Z-20.0']),
    ('ID chamfer + arc, allowance 0.2', 'ID', 0.4, 0.2,
     ['G1 X60 Z0', 'G1 X52 Z0', 'G1 X50 Z-1', 'G1 X50 Z-10', 'G3 X40 Z-15 R5', 'G1 X30 Z-15', 'G1 X30 Z-30'],
     ['G1 X60.8 Z0.2', 'G1 X52.3029 Z0.2', 'G1 X49.6 Z-1.1515', 'G1 X49.6 Z-10.4', 'G3 X40.8 Z-14.8 R4.4', 'G1 X29.6 Z-14.8', 'G1 X29.6 Z-30.4']),
    ('3 lines 110/130/150 deg, nose 0.8', 'OD', 0.8, 0,
     ['G1 X40 Z0', 'G1 X46.241 Z-1.136', 'G1 X52.000 Z-3.552', 'G1 X60 Z-10.4802'],
     ['G1 X38.6822 Z0', 'G1 X45.4534 Z-1.2325', 'G1 X51.6446 Z-3.8298', 'G1 X59.7856 Z-10.8802']),
    ('line - G3 R8 - line tangent, nose 0.8', 'OD', 0.8, 0,
     ['G1 X40 Z0', 'G1 X44.528 Z-0.824', 'G3 X52.912 Z-4.342 R8.000', 'G1 X60 Z-10.4802'],
     ['G1 X38.6821 Z0', 'G1 X43.4753 Z-0.8723', 'G3 X52.6977 Z-4.742 R8.8', 'G1 X59.7856 Z-10.8802']),
]

bad = 0
for name, mode, nose, alw, contour, expect in CASES:
    got = [block(*t) for t in NoseComp(mode, nose, alw).run([parse(l) for l in contour])]
    ok = got == expect
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + name)
    if not ok:
        print('  expect', expect)
        print('  got   ', got)
print('all OK' if not bad else f'{bad} FAILED')

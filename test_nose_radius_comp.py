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
    # Cal to / Cal with until safe: short segment in a concave corner (d_crit = L / (tan(a1/2) + tan(a2/2)))
    ('collapse: CHF 0.4 in a corner, nose 0.8 (d_crit 0.683)', 'OD', 0.8, 0,
     ['G1 X30 Z0', 'G1 X30 Z-19.6', 'G1 X30.8 Z-20', 'G1 X40 Z-20'],
     ['G1 X30.0 Z0', 'G1 X30.0 Z-20.0', 'G1 X38.4 Z-20.0']),
    ('collapse: ID CHF 0.4, allowance 1.2', 'ID', 0.8, 1.2,
     ['G1 X30 Z0', 'G1 X30 Z-19.6', 'G1 X29.2 Z-20', 'G1 X20 Z-20'],
     ['G1 X27.6 Z1.2', 'G1 X27.6 Z-18.8', 'G1 X21.6 Z-18.8']),
    ('collapse: 2 chamfers, again until safe', 'OD', 0.8, 0.5,
     ['G1 X30 Z0', 'G1 X30 Z-19.4', 'G1 X30.4 Z-19.8', 'G1 X31.2 Z-20', 'G1 X40 Z-20'],
     ['G1 X31.0 Z0.5', 'G1 X31.0 Z-19.5', 'G1 X38.4 Z-19.5']),
    ('collapse: short end face, path ends at the corner', 'OD', 0.8, 0,
     ['G1 X30 Z0', 'G1 X30 Z-20', 'G1 X30.6 Z-20'],
     ['G1 X30.0 Z0', 'G1 X30.0 Z-20.0']),
]

bad = 0
# d_crit boundary: CHF 0.4 collapses at offset 0.683
for off, n in ((0.680, 0), (0.685, 1)):
    c = NoseComp('OD', 0.8, off - 0.8)
    c.run([parse(l) for l in ['G1 X30 Z0', 'G1 X30 Z-19.6', 'G1 X30.8 Z-20', 'G1 X40 Z-20']])
    ok = len(c.warnings) == n
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + f'd_crit 0.683: offset {off} -> {n} collapse')
for name, mode, nose, alw, contour, expect in CASES:
    got = [block(*t) for t in NoseComp(mode, nose, alw).run([parse(l) for l in contour])]
    ok = got == expect
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + name)
    if not ok:
        print('  expect', expect)
        print('  got   ', got)
# offset only (no tool tip): centre path = tip path + (2R, R) OD / (-2R, R) ID
for name, mode, nose, alw, contour, expect in CASES:
    tip = NoseComp(mode, nose, alw).run([parse(l) for l in contour])
    off = NoseComp(mode, nose, alw, tip=False).run([parse(l) for l in contour])
    sx = 2 * nose if mode == 'OD' else -2 * nose
    ok = len(tip) == len(off) and all(abs(o[1] - t[1] - sx) < 1e-9 and abs(o[2] - t[2] - nose) < 1e-9
                                      and o[0] == t[0] and o[3] == t[3] for t, o in zip(tip, off))
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + 'offset only: ' + name)
c = NoseComp('OD', 0.4, 0, tip=False)
got = [block(*t) for t in c.run([parse(l) for l in ['G1 X68 Z0', 'G1 X70 Z-1', 'G1 X70 Z-20']])]
ok = got == ['G1 X68.3314 Z0.4', 'G1 X70.8 Z-0.8343', 'G1 X70.8 Z-20.0']
bad += not ok
print(('OK   ' if ok else 'FAIL ') + 'offset only: NLX C1 centre path ' + str(got))
# roll-around (offsets do not meet) before a G3: end on the offset circle, roll forward round the corner
for mode, pa, contour, expect in (
        ('ID', 270, ['G1 X50 Z0', 'G3 X60 Z-5 R5'], ['G1 X50.0 Z0.8', 'G2 X50.0 Z-0.8 R0.8', 'G3 X58.4 Z-5.0 R4.2']),
        ('OD', 90, ['G1 X50 Z0', 'G2 X40 Z-5 R5'], ['G1 X50.0 Z0.8', 'G3 X50.0 Z-0.8 R0.8', 'G2 X41.6 Z-5.0 R4.2'])):
    got = [block(*t) for t in NoseComp(mode, 0.8, 0, tip=False).run([parse(l) for l in contour], pa)]
    ok = got == expect
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + f'roll-around {mode} knife lip {got}')
# KILL on the offset level (offset_kill.py): arcs, corner rolls, slots narrower than the tool (offset only path)
for name, mode, nose, alw, contour, expect, nkill in (
        ('KILL: groove deeper than 180 deg -> arc split, tool goes into the groove', 'OD', 0.4, 1,
         ['G1 X30 Z0', 'G1 X30 Z-6.5431', 'G2 X31.9522 Z-15.7903 R4.6703', 'G1 X31.9522 Z-21.3125'],
         ['G1 X32.8 Z1.4', 'G1 X32.8 Z-7.8842', 'G2 X25.3961 Z-11.6314 R3.2703', 'G2 X34.7522 Z-14.0525 R3.2703',
          'G1 X34.7522 Z-21.3125'], 0),
        ('KILL: ID slot narrower than the tool -> cap + both faces', 'ID', 0.4, 0,
         ['G1 X70 Z0', 'G2 X70 Z-4.6213 R7.5783', 'G1 X79.6801 Z-4.6213', 'G2 X79.6801 Z-5.1105 R0.7611',
          'G1 X77.9025 Z-5.1105', 'G1 X72.6091 Z-5.1105'],
         ['G1 X69.4275 Z0.4', 'G2 X69.2173 Z-4.7105 R7.9783'], 3),
        ('KILL: small concave arc after a bigger one', 'OD', 0.8, 1,
         ['G1 X30 Z0', 'G2 X30 Z-3.2738 R2.6208', 'G2 X31.2552 Z-5.1263 R1.8442', 'G3 X39.1162 Z-8.594 R3.9299'],
         ['G1 X30.0 Z1.8', 'G3 X32.8115 Z-1.1242 R1.8', 'G2 X32.8115 Z-2.1496 R0.8208', 'G3 X33.5846 Z-3.4401 R1.8',
          'G3 X42.6912 Z-8.3823 R5.7299'], 1)):
    c = NoseComp(mode, nose, alw, tip=False)
    got = [block(*t) for t in c.run([parse(l) for l in contour])]
    kills = [w for w in c.warnings if w.startswith('KILL ')]
    ok = got == expect and len(kills) == nkill and not any('NOT SAFE' in w for w in c.warnings)
    bad += not ok
    print(('OK   ' if ok else 'FAIL ') + name)
    if not ok:
        print('  expect', expect)
        print('  got   ', got, c.warnings)

# batch G-code parser: modal G / X / Z, comments, N F S M words, M30 end, G0 start, I / K note
from nose_radius_comp import parse_gcode
cmds, sg, notes = parse_gcode(['N10 G96 S200 M3', 'F.2', 'G0 X40.0 Z0', 'G3 X50 Z-5 R5', 'G1 Z-10 (KILL)',
                               'X52 Z-11', 'X60', 'Z-20 ; modal', 'G2 X62 Z-21 R1', 'G1 X70', 'G2 X80 Z-30 I5 K0',
                               'M30', 'G1 X99 Z-99'])
ok = sg == 0 and [(c['G'], c['X'], c['Z'], c['R']) for c in cmds] == [
    (1, 40, 0, 0), (3, 50, -5, 5), (1, 50, -10, 0), (1, 52, -11, 0), (1, 60, -11, 0), (1, 60, -20, 0),
    (2, 62, -21, 1), (1, 70, -21, 0)] and len(notes) == 1 and 'I / K' in notes[0]
bad += not ok
print(('OK   ' if ok else 'FAIL ') + 'batch parser (modal, comments, M30, G0 start, I/K note)')
print('all OK' if not bad else f'{bad} FAILED')

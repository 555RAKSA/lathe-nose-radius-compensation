"""
Nose radius compensation for lathe contours
Copyright (c) 2026 Phrak Raksa (CJDM) - MIT License (see LICENSE)

Turns a finished contour (X diameter, Z) into the tool path of a turning tool with nose radius R,
programmed at the tool tip (no G41 / G42 needed on the machine).

Elements : G1 line, G2 / G3 arc with R
Corners  : LTL (line-line), LTA (line-arc), ATL (arc-line), ATA (arc-arc)
           convex corner where the offsets do not meet -> the tool rolls around the corner (arc R = offset)
Sides    : OD (outside turning) / ID (boring)

Method
  1. every element is offset by Offs = nose R + allowance (normal offset = tool centre path)
     line: parallel line,  arc: same centre, radius R + Offs (convex) or R - Offs (concave)
  2. at each corner the two offset elements are joined:
     LTL: bisector,  distance Offs / cos(half angle)
     LTA / ATL: tangent point of the offset line on the offset arc
     ATA: crossing of the two offset circles (law of cosines)
  3. tool centre -> tool tip:  OD  X - 2R, Z - R      ID  X + 2R, Z - R
     (offset only mode, tip=False: step 3 is skipped, output = offset path of Offs)
  0. before step 1 (Cal to / Cal with): a line between two concave corners collapses at
     d_crit = L / (tan(a1 / 2) + tan(a2 / 2)); when d_crit <= Offs it is removed and its neighbours are
     joined at their crossing, repeated until safe (a WARNING is given for each one)
  KILL (offset_kill.py, kill=True): the same for arcs and corner rolls at the offset level: an element whose
     remaining length / sweep reaches 0 is KILLed at its d_crit (first event first), neighbours re-joined,
     until safe; arcs over 180 deg are split; a self check warns NOT SAFE if the path is still too close

Angles: _An = atan2(dX/2, dZ) in degrees (0 = +Z, 90 = +X).  X values are diameters.
Limits: arcs up to 180 deg (R is always positive);  a concave arc with R <= Offs is cut as a line.
"""
import math


def fmt(v):
    v = round(v, 4)
    if v == 0:
        return "0"
    s = f"{v:g}"
    return s if "." in s else f"{s}.0"


class NoseComp:
    def __init__(self, mode="OD", nose=0.8, alw=0.0, tip=True, kill=True):
        self.mode = mode                               # "OD" or "ID"
        self.tip = nose                                # nose radius (tip shift)
        self.cal_tip = tip                             # False = offset only (tool centre path, no step 3)
        self.kill = kill                               # True = KILL elements that a large offset makes vanish
        off = nose + alw                               # offset of the tool centre from the contour
        self._NR = off if mode == "OD" else -off       # ID: offset to the other side
        self._OFF = off

    # ---------- helpers ----------
    def arc_center(self, ox, oz, x, z, rad, g):
        """centre (X dia, Z) of an arc from (ox, oz) to (x, z), radius rad, G2 / G3"""
        dz = z - oz
        dx = (x - ox) / 2
        ml = math.hypot(dx, dz) / 2
        an1 = math.degrees(math.acos(min(1.0, ml / rad)))
        an = math.degrees(math.atan2(dx, dz)) % 360
        anik = an + an1 if g == 3 else an - an1
        return ox + 2 * rad * math.sin(math.radians(anik)), oz + rad * math.cos(math.radians(anik))

    def clean(self, c):
        """concave arc smaller than the offset: the tool cannot follow it -> line"""
        c.setdefault('R', 0)
        if c['G'] == 2 and self.mode == "OD" and c['R'] <= self._OFF:
            c['G'], c['R'] = 1, 0
        elif c['G'] == 3 and self.mode == "ID" and c['R'] <= self._OFF:
            c['G'], c['R'] = 1, 0
        return c

    # ---------- Cal to / Cal with: short segment in a concave corner ----------
    def _unit(self, a, b):
        """unit direction (dz, dr) from point a to point b (r = X / 2) and length"""
        dz, dr = b['Z'] - a['Z'], (b['X'] - a['X']) / 2
        L = math.hypot(dz, dr)
        return (dz / L, dr / L, L) if L > 1e-12 else (0.0, 0.0, 0.0)

    def _shrink(self, d1, d2):
        """how much the offset path gets shorter at the corner d1 -> d2 per 1 mm of offset
        (= tan(half turn angle)); > 0 concave corner, <= 0 convex corner"""
        s = 1 if self._NR > 0 else -1                                      # OD / ID side
        n2 = (s * d2[1], -s * d2[0])                                       # normal of the 2nd line (tool side)
        c = d1[0] * d2[0] + d1[1] * d2[1]
        if 1 + c < 1e-9:                                                   # turn back 180 deg
            return 0.0
        return -(n2[0] * d1[0] + n2[1] * d1[1]) / (1 + c)

    def collapse_short(self, cmds, start_angle):
        """A line gets shorter by Offs * tan(half angle) at each concave corner (longer at a convex one)
        and becomes a point at  d_crit = L / (tan(a1 / 2) + tan(a2 / 2)).
        Cal to d_crit -> the segment is gone -> Cal with the rest = remove it from the contour, join the
        two neighbour lines at their crossing, and check again until safe (no segment collapses).
        Line - line - line only. The start uses the edge before it (start_angle); the end is checked in LTL.
        Lines in one straight row are joined first (no corner there)."""
        self.warnings = []
        a = math.radians(start_angle)                                      # virtual edge before the start
        cmds = [dict(G=1, X=cmds[0]['X'] - 2 * math.sin(a), Z=cmds[0]['Z'] - math.cos(a), R=0)] + cmds
        k = 2
        while k < len(cmds) - 1:                                           # straight row: drop the middle point
            d0, d1 = self._unit(cmds[k - 1], cmds[k]), self._unit(cmds[k], cmds[k + 1])
            if cmds[k]['G'] == 1 and cmds[k + 1]['G'] == 1 and d0[2] and d1[2] and \
                    abs(d0[0] * d1[1] - d0[1] * d1[0]) < 1e-9 and d0[0] * d1[0] + d0[1] * d1[1] > 0:
                del cmds[k]
            else:
                k += 1
        while True:
            best = None
            for k in range(2, len(cmds) - 1):                              # segment k = cmds[k-1] -> cmds[k]
                if cmds[k - 1]['G'] != 1 or cmds[k]['G'] != 1 or cmds[k + 1]['G'] != 1:
                    continue
                d0 = self._unit(cmds[k - 2], cmds[k - 1])
                d1 = self._unit(cmds[k - 1], cmds[k])
                d2 = self._unit(cmds[k], cmds[k + 1])
                if d0[2] == 0 or d1[2] == 0 or d2[2] == 0:
                    continue
                t = self._shrink(d0, d1) + self._shrink(d1, d2)
                if t <= 0:                                                 # does not get shorter
                    continue
                dcrit = d1[2] / t
                if dcrit <= self._OFF + 1e-9 and (best is None or dcrit < best[1]):
                    best = (k, dcrit, d0, d1, d2)
            if best is None:
                return cmds[1:]                                            # safe (virtual edge removed)
            k, dcrit, d0, d1, d2 = best
            a, b = cmds[k - 1], cmds[k]                                    # crossing of line k-1 and line k+1
            den = d0[0] * d2[1] - d0[1] * d2[0]
            if abs(den) < 1e-12:                                           # parallel neighbours: cannot join
                return cmds[1:]
            t = ((b['Z'] - a['Z']) * d2[1] - (b['X'] - a['X']) / 2 * d2[0]) / den
            z, x = a['Z'] + t * d0[0], a['X'] + 2 * t * d0[1]
            self.warnings.append(
                f"OFFSET CORNER Z{fmt(b['Z'])} X{fmt(b['X'])}: SEGMENT {d1[2]:.3f} COLLAPSES AT OFFSET "
                f"{dcrit:.3f}, OFFSET {self._OFF:.3f}: SHARP CORNER X{fmt(x)} Z{fmt(z)}")
            cmds[k - 1] = dict(a, X=x, Z=z)
            del cmds[k]

    # ---------- corner types ----------
    def LTL(self, last):
        r3 = (self._AN - self._OAN) / 2                                    # half angle between the lines
        c = math.cos(math.radians(r3))
        lff = self._NR if abs(c) < 0.0001 else self._NR / c                 # bisector length
        vec = self._AN - 90 - r3                                            # bisector direction
        out = [(1, self._OX + 2 * lff * math.sin(math.radians(vec)),
                self._OZ + lff * math.cos(math.radians(vec)), 0)]
        if last and self._end_ok():                                         # end point: normal offset
            out.append((1, self._X + 2 * self._NR * math.sin(math.radians(self._AN - 90)),
                        self._Z + self._NR * math.cos(math.radians(self._AN - 90)), 0))
        return out

    def _end_ok(self):
        """last line after a concave corner: shorter than Offs * tan(half angle) -> its normal offset end
        would go back (Cal to the corner only): end at the corner point, no end move"""
        d1 = self._unit({'X': self._OOX, 'Z': self._OOZ}, {'X': self._OX, 'Z': self._OZ})
        d2 = self._unit({'X': self._OX, 'Z': self._OZ}, {'X': self._X, 'Z': self._Z})
        if d1[2] == 0 or d2[2] == 0:
            return True
        t = self._shrink(d1, d2)
        if t > 0 and d2[2] <= self._OFF * t + 1e-9:
            self.warnings.append(f"END SEGMENT {d2[2]:.3f} COLLAPSES AT OFFSET {d2[2] / t:.3f}, "
                                 f"OFFSET {self._OFF:.3f}: PATH ENDS AT THE CORNER")
            return False
        return True

    def LTA(self, last):
        if self._RFF < 0:
            return self.fallback_LA(last)
        dz = self._Z - self._OZ
        dx = (self._X - self._OX) / 2
        self._AN = math.degrees(math.atan2(dx, dz)) % 360
        ml = math.hypot(dx, dz) / 2
        if self._RAD == 0 or ml == 0 or ml > self._RAD:
            return self.fallback_LA(last)
        r3 = math.degrees(math.atan2((self._I - self._OX) / 2, self._K - self._OZ)) % 360   # start -> centre
        r10 = math.degrees(math.atan2((self._X - self._I) / 2, self._Z - self._K)) % 360    # centre -> end
        r5 = self._RAD * math.sin(math.radians(r3 - self._OAN)) + self._NR
        if abs(r5) > abs(self._RFF) or self._RFF == 0:
            return self.fallback_LA(last)
        r6 = math.degrees(math.asin(r5 / self._RFF))
        cand = [(self._I + 2 * self._RFF * math.sin(math.radians(a)), self._K + self._RFF * math.cos(math.radians(a)))
                for a in (self._OAN - 180 + r6, self._OAN - r6)]           # two tangent points
        xc, zc = min(cand, key=lambda p: math.hypot((self._OX - p[0]) / 2, self._OZ - p[1]))
        out = [(1, xc, zc, 0)]
        if last:
            out.append((self._G, self._I + 2 * self._RFF * math.sin(math.radians(r10)),
                        self._K + self._RFF * math.cos(math.radians(r10)), self._RFF))
        return out

    def ATL(self, last):
        r3 = math.degrees(math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK)) % 360  # centre -> arc end
        r13 = self._X + 2 * self._NR * math.sin(math.radians(self._AN - 90))
        r14 = self._Z + self._NR * math.cos(math.radians(self._AN - 90))
        r5 = self._ORAD * math.sin(math.radians(self._AN - r3)) + self._NR
        if abs(r5) > abs(self._ORFF) or self._ORFF == 0:
            return self.fallback_AL(last, r13, r14)
        r6 = math.degrees(math.asin(r5 / self._ORFF))
        cand = [(self._OI + 2 * self._ORFF * math.sin(math.radians(a)), self._OK + self._ORFF * math.cos(math.radians(a)))
                for a in (self._AN - r6, self._AN - 180 + r6)]
        xc, zc = min(cand, key=lambda p: math.hypot((self._OX - p[0]) / 2, self._OZ - p[1]))
        out = [(self._OG, xc, zc, self._ORFF)]
        if last:
            out.append((1, r13, r14, 0))
        return out

    def ATA(self, last):
        r13 = math.atan2((self._X - self._I) / 2, self._Z - self._K)          # centre -> end of this arc
        r14 = self._I + 2 * self._RFF * math.sin(r13)
        r15 = self._K + self._RFF * math.cos(r13)
        if self._RFF < 0 or self._ORFF < 0:
            return self.fallback_AA(last, r14, r15)
        r1 = self._K - self._OK
        r2 = (self._I - self._OI) / 2
        d = math.hypot(r1, r2)                                              # centre to centre
        if d == 0 or d > abs(self._ORFF) + abs(self._RFF) or d < abs(abs(self._ORFF) - abs(self._RFF)):
            return self.fallback_AA(last, r14, r15)
        r4 = math.atan2(r2, r1)
        cs = (d * d + self._ORFF ** 2 - self._RFF ** 2) / (2 * d * self._ORFF)   # law of cosines
        r5 = math.acos(max(-1.0, min(1.0, cs)))
        cand = [(self._OI + 2 * self._ORFF * math.sin(a), self._OK + self._ORFF * math.cos(a)) for a in (r4 - r5, r4 + r5)]
        xc, zc = min(cand, key=lambda p: math.hypot((self._OX - p[0]) / 2, self._OZ - p[1]))
        out = [(self._OG, xc, zc, self._ORFF)]
        if last:
            out.append((self._G, r14, r15, self._RFF))
        return out

    # ---------- fallbacks: offsets do not meet -> roll around the corner (arc R = offset) ----------
    def arc_start_offset(self):
        """start point of this arc's offset: on the offset circle (centre, radius RFF), on the ray centre -> start"""
        a = math.atan2((self._OX - self._I) / 2, self._OZ - self._K)
        return self._I + 2 * abs(self._RFF) * math.sin(a), self._K + abs(self._RFF) * math.cos(a)

    def arc_end_dir(self):
        """travel direction (deg, same as _AN) at the end of the previous arc"""
        a = math.degrees(math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK))   # centre -> end
        return (a + 90 if self._OG == 3 else a - 90) % 360

    def roll_g(self, x1, z1, din):
        """roll-around arc goes forward round the corner (the side the tool was travelling to):
        G3 = CCW in the Z-right / radius-up view, G2 = CW"""
        vz, vr = z1 - self._OZ, (x1 - self._OX) / 2                         # corner -> roll start
        dz, dr = math.cos(math.radians(din)), math.sin(math.radians(din))  # travel direction
        return 3 if vz * dr - vr * dz > 0 else 2

    def fallback_LA(self, last):
        x1 = self._OX + 2 * self._NR * math.sin(math.radians(self._OAN - 90))
        z1 = self._OZ + self._NR * math.cos(math.radians(self._OAN - 90))
        x2, z2 = self.arc_start_offset()
        b = math.atan2((self._X - self._I) / 2, self._Z - self._K)
        out = [(1, x1, z1, 0), (self.roll_g(x1, z1, self._OAN), x2, z2, abs(self._NR))]
        if last:
            out.append((self._G, self._I + 2 * self._RFF * math.sin(b), self._K + self._RFF * math.cos(b), self._RFF))
        return out

    def fallback_AL(self, last, r13, r14):
        a = math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK)
        x1, z1 = self._OI + 2 * self._ORFF * math.sin(a), self._OK + self._ORFF * math.cos(a)
        x2 = self._OX + 2 * self._NR * math.sin(math.radians(self._AN - 90))
        z2 = self._OZ + self._NR * math.cos(math.radians(self._AN - 90))
        out = [(self._OG, x1, z1, self._ORFF), (self.roll_g(x1, z1, self.arc_end_dir()), x2, z2, abs(self._NR))]
        if last:
            out.append((1, r13, r14, 0))
        return out

    def fallback_AA(self, last, r14, r15):
        a = math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK)
        x1, z1 = self._OI + 2 * self._ORFF * math.sin(a), self._OK + self._ORFF * math.cos(a)
        x2, z2 = self.arc_start_offset()
        out = [(self._OG, x1, z1, self._ORFF), (self.roll_g(x1, z1, self.arc_end_dir()), x2, z2, abs(self._NR))]
        if last:
            out.append((self._G, r14, r15, self._RFF))
        return out

    # ---------- whole contour ----------
    def run(self, cmds, start_angle=None):
        """cmds: [{'G':1|2|3, 'X':dia, 'Z':z, 'R':r}, ...]; the first one is the start point.
        start_angle: direction of the edge before the start (default: face, OD 90 / ID 270).
        returns tip-point blocks [(G, X, Z, R), ...]"""
        cmds = [self.clean(dict(c)) for c in cmds]
        self._G, self._X, self._Z, self._RAD, self._RFF, self._I, self._K = 1, 0, 0, 0, 0, 0, 0
        self._AN = (90 if self.mode == "OD" else 270) if start_angle is None else start_angle
        cmds = self.collapse_short(cmds, self._AN)                         # Cal to / Cal with, until safe
        if self.kill and self._OFF > 0:                                    # stage: offset with KILL (arcs too)
            import os, sys
            here = os.path.dirname(os.path.abspath(__file__))
            if here not in sys.path:
                sys.path.insert(0, here)
            from offset_kill import kill_offset
            blocks, kw = kill_offset(cmds, self.mode, self._OFF, self._AN)
            self.warnings += kw
            return [self.to_tip(b) for b in blocks]
        self._OAN = self._AN
        path = []
        for i, c in enumerate(cmds):
            self._OOX, self._OOZ = (self._OX, self._OZ) if i > 1 else (      # point before the previous one
                self._X - 2 * math.sin(math.radians(self._OAN)), self._Z - math.cos(math.radians(self._OAN)))
            self._OG, self._OX, self._OZ = self._G, self._X, self._Z
            self._OI, self._OK, self._ORAD, self._ORFF = self._I, self._K, self._RAD, self._RFF
            self._G, self._X, self._Z, self._RAD = c['G'], c['X'], c['Z'], c.get('R', 0)
            if self._G == 2:
                self._RFF = self._RAD - self._NR
            elif self._G == 3:
                self._RFF = self._RAD + self._NR
            if self._G > 1:
                self._I, self._K = self.arc_center(self._OX, self._OZ, self._X, self._Z, self._RAD, self._G)
            self._AN = math.degrees(math.atan2((self._X - self._OX) / 2, self._Z - self._OZ)) % 360
            last = i == len(cmds) - 1
            if i > 0:
                if self._OG == 1 and self._G == 1:
                    kind, out = "LTL", self.LTL(last)
                elif self._OG == 1:
                    kind, out = "LTA", self.LTA(last)
                elif self._G == 1:
                    kind, out = "ATL", self.ATL(last)
                else:
                    kind, out = "ATA", self.ATA(last)
                path.extend(out)
                self._OAN = self._AN
        return [self.to_tip(b) for b in path]

    def to_tip(self, b):
        """tool centre -> tool tip (programmed point); offset-only mode returns the centre path"""
        g, x, z, r = b
        if not self.cal_tip:
            return b
        if self.mode == "OD":
            return g, x - 2 * self.tip, z - self.tip, r
        return g, x + 2 * self.tip, z - self.tip, r


def block(g, x, z, r=0):
    s = f"G{g} X{fmt(x)} Z{fmt(z)}"
    return s + (f" R{fmt(r)}" if g > 1 else "")


def ask(prompt, default=None, cast=float):
    """ask until a valid number is typed; Enter = default; 'q' = exit the program"""
    while True:
        raw = input(prompt + (f" (Enter = {default})" if default is not None else "") + ": ").strip()
        if raw.lower() == "q":
            raise SystemExit
        if raw == "" and default is not None:
            return default
        try:
            return cast(raw)
        except ValueError:
            print("  please type a number (or q to exit)")


def parse_gcode(lines):
    """batch G-code -> (cmds, start G, notes).  The first G0 / G1 point is the start.
    Modal G and X / Z; comments ( ) and ; removed; N F S T M and other G words ignored; M30 / M02 = end.
    Arcs need R (I / K not read)."""
    import re
    cmds, notes, g, x, z, start_g = [], [], 1, None, None, 1
    for n, raw in enumerate(lines, 1):
        s = re.sub(r"\(.*?\)", "", raw).split(";")[0].upper()
        words = dict()
        for k, v in re.findall(r"([A-Z])\s*([-+]?\d*\.?\d+)", s):
            if k == "G" and int(float(v)) in (0, 1, 2, 3):
                words["G"] = int(float(v))
            elif k in "XZRIKM":
                words[k] = float(v)
        if words.get("M") in (30, 2):
            break
        if "G" in words:
            g = words["G"]
        if "X" not in words and "Z" not in words:
            continue
        if "I" in words or "K" in words:
            notes.append(f"line {n}: I / K arc not read, use R  -> {raw.strip()}")
            continue
        x = words.get("X", x)
        z = words.get("Z", z)
        if x is None or z is None:
            notes.append(f"line {n}: start needs both X and Z  -> {raw.strip()}")
            continue
        if not cmds:
            start_g = 0 if g == 0 else 1
            cmds.append({'G': 1, 'X': x, 'Z': z, 'R': 0})
            continue
        gg = 1 if g == 0 else g
        if g == 0:
            notes.append(f"line {n}: G0 inside the contour read as G1")
        r = words.get("R", 0.0) if gg > 1 else 0.0
        p = cmds[-1]
        if gg > 1 and (r <= 0 or r < math.hypot((x - p['X']) / 2, z - p['Z']) / 2 - 1e-9):
            notes.append(f"line {n}: arc R missing or too small (R >= half the distance)  -> {raw.strip()}")
            continue
        if abs(x - p['X']) < 1e-9 and abs(z - p['Z']) < 1e-9:
            notes.append(f"line {n}: same point as before, skipped")
            continue
        cmds.append({'G': gg, 'X': x, 'Z': z, 'R': r})
    return cmds, start_g, notes


def read_batch():
    """paste G-code lines, end with an empty line (or END); a single line with a file path reads that file"""
    import os
    print("Paste G-code (empty line or END = run).  Or type a .txt / .nc file path:")
    lines = []
    while True:
        try:
            l = input()
        except EOFError:
            break
        if l.strip().upper() in ("", "END"):
            if lines:
                break
            continue
        if l.strip().lower() == "q" and not lines:
            raise SystemExit
        p = l.strip().strip('"')
        if not lines and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                return f.read().splitlines()
        lines.append(l)
    return lines


def batch(mode, nose, alw, cal_tip, kill=True):
    """batch G-code input: paste the whole contour, get the whole result. returns 'r' (reset) or 'q'"""
    comp = NoseComp(mode, nose, alw, cal_tip, kill)
    while True:
        print("-" * 40)
        print(f"Mode {mode} | nose R{nose} | allowance {alw} | {'tool tip' if cal_tip else 'offset only'} | KILL {'ON' if kill else 'OFF'} | batch")
        pan = ask("Enter _PrevAn (edge before the start)", 90.0 if mode == "OD" else 270.0)
        cmds, start_g, notes = parse_gcode(read_batch())
        for m in notes:
            print(f"(NOTE: {m})")
        if len(cmds) < 2:
            print("Need a start point and at least one element.")
        else:
            res = comp.run(cmds, pan)
            print("\nBefore Offset (Original XZ) {")
            print(f" G{start_g} X{fmt(cmds[0]['X'])} Z{fmt(cmds[0]['Z'])}")
            for c in cmds[1:]:
                print(" " + block(c['G'], c['X'], c['Z'], c['R']))
            print("}")
            print("\nAfter Offset (Compensated tip XZ) {" if cal_tip else "\nAfter Offset (Offset only, no tool tip XZ) {")
            for i, b in enumerate(res):
                print(" " + (f"G{start_g}" + block(*b)[2:] if i == 0 else block(*b)))
            print("}")
            for w in comp.warnings:
                print(f"(WARNING: {w})")
        again = input("\nEnter = next batch, 'r' = reset, 'q' = exit: ").strip().lower()
        if again in ("r", "q"):
            return again


def main():
    while True:
        print("=" * 40)
        mode = input("Select Mode ([1] OD, [2] ID): ").strip()
        if mode not in ("1", "2"):
            print("Invalid mode! Please enter 1 for OD or 2 for ID.\n")
            continue
        mode = "OD" if mode == "1" else "ID"
        nose = ask("Enter nose radius R")
        alw = ask("Enter allowance (finish stock)", 0.0)
        out = ask("Output [1] tool tip  [2] offset only (no tool tip)", 1, int)
        cal_tip = out != 2
        kill = ask("KILL large offset [1] ON  [2] OFF", 1, int) != 2
        if ask("Input [1] step by step  [2] batch G-code", 1, int) == 2:
            if batch(mode, nose, alw, cal_tip, kill) == "q":
                return
            continue
        x1 = ask("Enter start X1")
        z1 = ask("Enter start Z1")
        pan = ask("Enter _PrevAn (edge before the start)", 90.0 if mode == "OD" else 270.0)
        cmds = [{'G': 1, 'X': x1, 'Z': z1, 'R': 0}]
        comp = NoseComp(mode, nose, alw, cal_tip, kill)
        g = 1
        while True:
            print("-" * 40)
            print(f"Mode {mode} | nose R{nose} | allowance {alw} | {'tool tip' if cal_tip else 'offset only'} | KILL {'ON' if kill else 'OFF'} | from X{fmt(cmds[-1]['X'])} Z{fmt(cmds[-1]['Z'])}")
            g = ask("Next element G1 / G2 / G3", g, int)
            if g not in (1, 2, 3):
                print("G must be 1, 2 or 3")
                continue
            x = ask("Enter X2", cmds[-1]['X'])
            z = ask("Enter Z2", cmds[-1]['Z'])
            r = ask("Enter arc R") if g > 1 else 0
            if g > 1 and r < math.hypot((x - cmds[-1]['X']) / 2, z - cmds[-1]['Z']) / 2 - 1e-9:   # R >= half chord
                print("R too small for this arc (R must be >= half the distance between the points)")
                continue
            cmds.append({'G': g, 'X': x, 'Z': z, 'R': r})
            tip = comp.run(cmds, pan)

            print("\nBefore Offset (Original XZ) {")
            print(f" G1 X{fmt(cmds[0]['X'])} Z{fmt(cmds[0]['Z'])}")
            for c in cmds[1:]:
                print(" " + block(c['G'], c['X'], c['Z'], c['R']))
            print("}")
            print("\nAfter Offset (Compensated tip XZ) {" if cal_tip else "\nAfter Offset (Offset only, no tool tip XZ) {")
            for b in tip:
                print(" " + block(*b))
            print("}")
            for w in comp.warnings:
                print(f"(WARNING: {w})")

            again = input("\nEnter = next element, 'u' = undo last, 'r' = reset, 'q' = exit: ").strip().lower()
            if again == "u" and len(cmds) > 1:
                cmds.pop()
            elif again == "r":
                break
            elif again == "q":
                return


if __name__ == "__main__":
    main()

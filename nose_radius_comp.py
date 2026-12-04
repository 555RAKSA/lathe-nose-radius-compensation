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
    def __init__(self, mode="OD", nose=0.8, alw=0.0):
        self.mode = mode                               # "OD" or "ID"
        self.tip = nose                                # nose radius (tip shift)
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

    # ---------- corner types ----------
    def LTL(self, last):
        r3 = (self._AN - self._OAN) / 2                                    # half angle between the lines
        c = math.cos(math.radians(r3))
        lff = self._NR if abs(c) < 0.0001 else self._NR / c                 # bisector length
        vec = self._AN - 90 - r3                                            # bisector direction
        out = [(1, self._OX + 2 * lff * math.sin(math.radians(vec)),
                self._OZ + lff * math.cos(math.radians(vec)), 0)]
        if last:                                                            # end point: normal offset
            out.append((1, self._X + 2 * self._NR * math.sin(math.radians(self._AN - 90)),
                        self._Z + self._NR * math.cos(math.radians(self._AN - 90)), 0))
        return out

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
    def fallback_LA(self, last):
        x1 = self._OX + 2 * self._NR * math.sin(math.radians(self._OAN - 90))
        z1 = self._OZ + self._NR * math.cos(math.radians(self._OAN - 90))
        a = math.atan2((self._I - self._OX) / 2, self._K - self._OZ)
        x2, z2 = self._OX + 2 * self._NR * math.sin(a), self._OZ + self._NR * math.cos(a)
        b = math.atan2((self._X - self._I) / 2, self._Z - self._K)
        out = [(1, x1, z1, 0), (3 if self._G == 2 else 2, x2, z2, abs(self._NR))]
        if last:
            out.append((self._G, self._I + 2 * self._RFF * math.sin(b), self._K + self._RFF * math.cos(b), self._RFF))
        return out

    def fallback_AL(self, last, r13, r14):
        a = math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK)
        x1, z1 = self._OI + 2 * self._ORFF * math.sin(a), self._OK + self._ORFF * math.cos(a)
        x2 = self._OX + 2 * self._NR * math.sin(math.radians(self._AN - 90))
        z2 = self._OZ + self._NR * math.cos(math.radians(self._AN - 90))
        out = [(self._OG, x1, z1, self._ORFF), (3 if self._OG == 2 else 2, x2, z2, abs(self._NR))]
        if last:
            out.append((1, r13, r14, 0))
        return out

    def fallback_AA(self, last, r14, r15):
        a = math.atan2((self._OX - self._OI) / 2, self._OZ - self._OK)
        x1, z1 = self._OI + 2 * self._ORFF * math.sin(a), self._OK + self._ORFF * math.cos(a)
        b = math.atan2((self._I - self._OX) / 2, self._K - self._OZ)
        x2, z2 = self._OX + 2 * self._NR * math.sin(b), self._OZ + self._NR * math.cos(b)
        out = [(self._OG, x1, z1, self._ORFF), (3 if self._OG == 2 else 2, x2, z2, abs(self._NR))]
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
        self._OAN = self._AN
        path = []
        for i, c in enumerate(cmds):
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
        """tool centre -> tool tip (programmed point)"""
        g, x, z, r = b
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
        x1 = ask("Enter start X1")
        z1 = ask("Enter start Z1")
        pan = ask("Enter _PrevAn (edge before the start)", 90.0 if mode == "OD" else 270.0)
        cmds = [{'G': 1, 'X': x1, 'Z': z1, 'R': 0}]
        comp = NoseComp(mode, nose, alw)
        g = 1
        while True:
            print("-" * 40)
            print(f"Mode {mode} | nose R{nose} | allowance {alw} | from X{fmt(cmds[-1]['X'])} Z{fmt(cmds[-1]['Z'])}")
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
            print("\nAfter Offset (Compensated tip XZ) {")
            for b in tip:
                print(" " + block(*b))
            print("}")

            again = input("\nEnter = next element, 'u' = undo last, 'r' = reset, 'q' = exit: ").strip().lower()
            if again == "u" and len(cmds) > 1:
                cmds.pop()
            elif again == "r":
                break
            elif again == "q":
                return


if __name__ == "__main__":
    main()

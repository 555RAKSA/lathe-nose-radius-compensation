"""
Offset with KILL (large offset) - stage used by nose_radius_comp.py
Copyright (c) 2026 Phrak Raksa (CJDM) - MIT License (see LICENSE)

Builds the offset path (tool centre path) of a contour of lines and arcs at offset d, and KILLs every element
that the offset makes disappear, until safe.

  1. every element is offset:  line -> parallel line (tool side),  arc -> same centre, radius R +/- d
     convex corner where the offsets do not meet -> a corner element: roll round the corner, radius d
  2. each corner joins the two offset elements:
       tangent            -> same point
       concave (overlap)  -> crossing of the two offset curves (line-line / line-circle / circle-circle);
                             no crossing = one offset lies inside the other -> that element is gone
                             (smaller circle;  two faces facing each other closer than 2d)
       convex  (gap)      -> crossing nearest the corner (same as nose_radius_comp.py)
  3. remaining length of each element between its two joins:  line (J_end - J_start) . u,
     arc  rho * (swept angle from J_start to J_end in the arc direction)
  4. Cal to the first event: scan d upward, bisection -> the offset where the first element is gone (d_crit);
     KILL it, join its two neighbours (crossing nearest the collapse point), Cal with the rest from d_crit,
     again until safe at d.
  5. self check: every path point at least d from the contour, else WARNING NOT SAFE.
Open ends: a virtual line before the start (start angle) and after the end (end tangent), never killed,
so the start / end work like any corner (end = normal offset of the last element).
Arcs over 180 deg in the output are split in two (G2 / G3 R format).

Coordinates inside: (z, r), r = X / 2.  Angles: atan2(r, z), G3 = CCW in the Z-right / radius-up view.
Output blocks (G, X, Z, R) of the tool centre path, first block = start point.
"""
import math

EPS = 1e-9


# ---------- small vector helpers (z, r) ----------
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def norm(a):
    return math.hypot(a[0], a[1])


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n) if n > 0 else (0.0, 0.0)


def ang(p, c):
    return math.atan2(p[1] - c[1], p[0] - c[0])


def wrap(a):
    """angle into (-pi, pi]"""
    a = math.fmod(a, 2 * math.pi)
    if a <= -math.pi:
        a += 2 * math.pi
    elif a > math.pi:
        a -= 2 * math.pi
    return a


# ---------- elements ----------
class Elem:
    """line (G1) or arc (G2 / G3) of the contour, from p0 to p1 (z, r)"""

    def __init__(self, g, p0, p1, R=0.0, virtual=False, corner=None):
        self.g, self.p0, self.p1, self.R, self.virtual = g, p0, p1, R, virtual
        self.is_corner = corner is not None
        if self.is_corner:                                    # roll round corner p0: centre p0, R 0, given angles
            self.c, self.ccw = p0, g == 3
            self.a0, self.a1 = corner
            sw = wrap(self.a1 - self.a0)
            if self.ccw and sw < 0:
                sw += 2 * math.pi
            if not self.ccw and sw > 0:
                sw -= 2 * math.pi
            self.sweep = sw
        elif g == 1:
            self.u = unit(sub(p1, p0))
        else:
            self.c = arc_centre(p0, p1, R, g)
            self.ccw = g == 3
            self.a0, self.a1 = ang(p0, self.c), ang(p1, self.c)
            sw = wrap(self.a1 - self.a0)
            if self.ccw and sw < 0:
                sw += 2 * math.pi
            if not self.ccw and sw > 0:
                sw -= 2 * math.pi
            self.sweep = sw                                   # signed, |sweep| <= pi for valid input

    def tangent(self, p):
        """travel direction at point p (on the element or its offset)"""
        if self.g == 1:
            return self.u
        a = ang(p, self.c)
        return (-math.sin(a), math.cos(a)) if self.ccw else (math.sin(a), -math.cos(a))

    def length(self):
        return norm(sub(self.p1, self.p0)) if self.g == 1 else abs(self.sweep) * self.R


def arc_centre(p0, p1, R, g):
    """centre (z, r) of the arc p0 -> p1 with radius R (minor arc), G2 CW / G3 CCW in the (z, r) view"""
    m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    ch = sub(p1, p0)
    half = norm(ch) / 2
    h = math.sqrt(max(0.0, R * R - half * half))
    u = unit(ch)
    left = (-u[1], u[0])                                      # left of the chord (CCW side)
    return add(m, left, h if g == 3 else -h)


class Offset:
    """one element offset by d: tool side s (+1 OD, -1 ID)"""

    def __init__(self, e, d, s):
        self.e = e
        if e.g == 1:
            n = (s * e.u[1], -s * e.u[0])                     # tool side normal
            self.q0, self.q1 = add(e.p0, n, d), add(e.p1, n, d)
            self.rho = None
            self.dead = False
        else:
            sig = 1 if e.ccw else -1
            self.rho = d if e.is_corner else e.R + s * sig * d   # G3 OD / G2 ID: R + d, else R - d; corner: d
            self.dead = self.rho <= EPS
            if not self.dead:
                self.q0 = add(e.c, (math.cos(e.a0), math.sin(e.a0)), self.rho)
                self.q1 = add(e.c, (math.cos(e.a1), math.sin(e.a1)), self.rho)

    def normal(self, p, s):
        t = self.e.tangent(p)
        return (s * t[1], -s * t[0])


# ---------- crossings of two offset curves (infinite lines, full circles) ----------
def crossings(A, B):
    if A.e.g == 1 and B.e.g == 1:
        den = cross(A.e.u, B.e.u)
        if abs(den) < 1e-12:
            return []
        t = cross(sub(B.q0, A.q0), B.e.u) / den
        return [add(A.q0, A.e.u, t)]
    if A.e.g == 1 or B.e.g == 1:
        L, C = (A, B) if A.e.g == 1 else (B, A)
        f = sub(L.q0, C.e.c)
        b = dot(L.e.u, f)
        q = dot(f, f) - C.rho ** 2
        disc = b * b - q
        if disc < -1e-12:
            return []
        sq = math.sqrt(max(0.0, disc))
        return [add(L.q0, L.e.u, -b - sq), add(L.q0, L.e.u, -b + sq)]
    c1, c2, r1, r2 = A.e.c, B.e.c, A.rho, B.rho
    dv = sub(c2, c1)
    D = norm(dv)
    if D < 1e-12 or D > r1 + r2 + 1e-12 or D < abs(r1 - r2) - 1e-12:
        return []
    a = (D * D + r1 * r1 - r2 * r2) / (2 * D)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    m = add(c1, dv, a / D)
    u = unit(dv)
    return [add(m, (-u[1], u[0]), h), add(m, (u[1], -u[0]), h)]


# ---------- the engine ----------
class KillOffset:
    def __init__(self, mode="OD", d=0.8):
        self.s = 1 if mode == "OD" else -1
        self.d = d
        self.warnings = []

    def build(self, cmds, start_angle):
        """cmds [{'G','X','Z','R'}] -> element list with virtual start / end lines"""
        pts = [(c['Z'], c['X'] / 2) for c in cmds]
        el = []
        for i in range(1, len(cmds)):
            el.append(Elem(cmds[i]['G'], pts[i - 1], pts[i], cmds[i].get('R', 0.0)))
        a = math.radians(start_angle)
        v0 = Elem(1, add(pts[0], (math.cos(a), math.sin(a)), -1.0), pts[0], virtual=True)
        te = el[-1].tangent(el[-1].p1)
        v1 = Elem(1, pts[-1], add(pts[-1], te, 1.0), virtual=True)
        el = [v0] + el + [v1]
        cps = [pts[i] for i in range(len(pts))]               # corner between el[i] and el[i+1]
        self.el, self.corner = [el[0]], [None]                # corner[i] = between self.el[i-1] and self.el[i]
        for i in range(1, len(el)):
            A, B, P = Offset(el[i - 1], self.d, self.s), Offset(el[i], self.d, self.s), cps[i - 1]
            r = None if A.dead or B.dead else self.join_pair(A, B, P, None)
            if r is not None and r[0] == 'roll':              # convex, no crossing: roll round P as an element
                g = 3 if cross(sub(A.q1, P), el[i - 1].tangent(A.q1)) > 0 else 2
                ce = Elem(g, P, P, 0.0, corner=(ang(A.q1, P), ang(B.q0, P)))
                self.el.append(ce)
                self.corner.append(P)
            self.el.append(el[i])
            self.corner.append(P)

    # ----- one corner at offset d -----
    # ----- remaining length of element i between its joins -----
    def remaining(self, i, js, je, off):
        e = off.e
        ps = js[1] if js[0] == 'pt' else js[2]                # roll: this element starts at B start
        pe = je[1]                                            # roll: this element ends at A end
        if e.g == 1:
            return dot(sub(pe, ps), e.u)
        sw = e.sweep
        us = wrap(ang(ps, e.c) - e.a0)
        ue = wrap(ang(pe, e.c) - e.a0 - sw) + sw
        return (ue - us) * (1 if sw > 0 else -1) * off.rho

    def join_pair(self, A, B, P, hint):
        """join of offset A (end) and offset B (start): ('pt', point) or ('roll', end of A, start of B, corner P);
        P = contour corner (None at a corner made by a KILL, then hint = collapse point)"""
        a_end, b_st = A.q1, B.q0
        if norm(sub(a_end, b_st)) < 1e-9:
            return ('pt', a_end)
        t_out = B.e.tangent(b_st)
        n_in = A.normal(a_end, self.s)
        t_in = A.e.tangent(a_end)
        if abs(cross(t_in, t_out)) < 1e-9 and dot(t_in, t_out) < 0:   # turn back 180 deg: overlap or gap?
            # slot: B lies in front of A (tool side) and the offsets overlap;  knife lip: B starts on A -> convex
            concave = dot(n_in, sub(B.e.p0, A.e.p1)) > 1e-9 and dot(n_in, sub(b_st, a_end)) < 1e-7
        else:
            concave = dot(t_out, n_in) > 1e-9
        cand = crossings(A, B)
        if cand:
            if hint is not None:
                ref = hint
            elif concave:
                ref = ((a_end[0] + b_st[0]) / 2, (a_end[1] + b_st[1]) / 2)
            else:
                ref = P
            return ('pt', min(cand, key=lambda p: norm(sub(p, ref))))
        if concave:                                           # overlap but no crossing: one offset is inside
            if A.e.g == 1 and B.e.g == 1:                     #   the other -> that element must be KILLed
                return ('dead', 1) if A.e.virtual else ('dead', 0)   # parallel faces closer than 2d
            if B.e.g == 1 or (A.e.g != 1 and A.rho <= B.rho):
                return ('dead', 0)                            # A (the smaller circle) is gone
            return ('dead', 1)
        if P is None:
            return None
        return ('roll', a_end, b_st, P)

    # ----- KILL until safe -----
    def dead_at(self, d, alive):
        """indexes (in alive) of the elements gone at offset d; None = a corner cannot be joined"""
        offs, js, rem = self.state_k(d, alive)
        if rem is None:
            return None
        return [j for j in range(1, len(alive) - 1) if rem[j] <= 1e-12]

    def solve(self, cmds, start_angle, steps=64):
        """Cal to the first event (an element gone), KILL it, Cal with the rest ... until safe at d"""
        self.build(cmds, start_angle)
        alive = list(range(len(self.el)))
        self.hints = {}
        self.d_last = 0.0
        while True:
            lo, hit = self.d_last, None
            for i in range(1, steps + 1):                     # scan for the first offset with an event
                dd = self.d_last + (self.d - self.d_last) * i / steps
                if self.dead_at(dd, alive) != []:
                    hit = dd
                    break
                lo = dd
            if hit is None:
                offs, js, rem = self.state_k(self.d, alive)
                return self.output(alive, offs, js)
            hi = hit
            for _ in range(50):                               # bisection: exact event offset
                mid = (lo + hi) / 2
                if self.dead_at(mid, alive) != []:
                    hi = mid
                else:
                    lo = mid
            dead = self.dead_at(hi, alive)
            if not dead:                                      # None or []: corner cannot be joined
                self.warnings.append(f"KILL: offset corner cannot be joined at offset {hi:.3f}, path NOT SAFE")
                return self.output(alive, *self.state_k(self.d, alive, force=True)[:2])
            o1, j1, rem1 = self.state_k(hi, alive)
            j = min(dead, key=lambda t: rem1[t] if rem1 else 0)   # the one gone the most at the event
            k = alive[j]
            o2, j2, _ = self.state_k(lo, alive)               # collapse point just before: hint for the new corner
            hp = None
            if j2 and j2[j]:
                hp = j2[j][1] if j2[j][0] == 'pt' else j2[j][2] if j2[j][0] == 'roll' else None
            if hp is None and j2 and j2[j + 1] and j2[j + 1][0] == 'pt':
                hp = j2[j + 1][1]
            e = self.el[k]
            what = "LINE" if e.g == 1 else "CORNER ROLL" if e.is_corner else f"ARC G{e.g} R{e.R:g}"
            self.warnings.append(
                f"KILL {what} X{2 * e.p0[1]:.4f} Z{e.p0[0]:.4f} -> X{2 * e.p1[1]:.4f} Z{e.p1[0]:.4f}: "
                f"COLLAPSES AT OFFSET {hi:.3f}, OFFSET {self.d:.3f}")
            del alive[j]
            self.hints[(alive[j - 1], alive[j])] = hp
            self.d_last = hi

    def state_k(self, d, alive, force=False):
        offs = [Offset(self.el[k], d, self.s) for k in alive]
        if not force and any(o.dead for o in offs):
            return offs, [], [(-1.0 if o.dead else 1.0) for o in offs]
        js = [None]
        for j in range(1, len(alive)):
            a, b = alive[j - 1], alive[j]
            adjacent = b == a + 1
            P = self.corner[b] if adjacent else None
            hint = None if adjacent else self.hints.get((a, b))
            r = self.join_pair(offs[j - 1], offs[j], P, hint)
            if r is None:
                if force:
                    r = ('pt', offs[j].q0)
                else:
                    return offs, None, None
            js.append(r)
        dead = {j - 1 + r[1] for j, r in enumerate(js) if r is not None and r[0] == 'dead'}
        dead = {j for j in dead if 0 < j < len(alive) - 1}
        if dead:
            if force:
                return offs, None, None
            return offs, [], [(-1.0 if j in dead else 1.0) for j in range(len(alive))]
        rem = [math.inf]
        for j in range(1, len(alive) - 1):
            rem.append(self.remaining(alive[j], js[j], js[j + 1], offs[j]))
        rem.append(math.inf)
        return offs, js, rem

    # ----- path blocks -----
    def roll(self, path, je, e):
        """convex corner where the offsets do not meet: arc R = d round the corner, forward"""
        a_end, b_st, P = je[1], je[2], je[3]
        g = 3 if cross(sub(a_end, P), e.tangent(a_end)) > 0 else 2
        path.append((g, b_st, self.d))

    def output(self, alive, offs, js):
        st = js[1]
        path = [(1, st[1])]                                   # start point (roll: end of the virtual line)
        if st[0] == 'roll':
            self.roll(path, st, offs[0].e)
        for j in range(1, len(alive) - 1):
            off, je = offs[j], js[j + 1]
            e = off.e
            if e.g == 1:
                path.append((1, je[1]))
            else:
                sw = self.remaining(alive[j], js[j], je, off) / off.rho * (1 if e.sweep > 0 else -1)
                if abs(sw) > math.pi + 1e-7:                    # more than 180 deg: split in two (R format)
                    am = ang(path[-1][1], e.c) + sw / 2
                    path.append((e.g, add(e.c, (math.cos(am), math.sin(am)), off.rho), off.rho))
                path.append((e.g, je[1], off.rho))
            if je[0] == 'roll' and j < len(alive) - 2:
                self.roll(path, je, e)
        return [(b[0], 2 * b[1][1], b[1][0], b[2] if len(b) > 2 else 0.0) for b in path]


# ---------- self check: tool centre path never closer than d to the contour ----------
def _dist(p, e):
    if e.g == 1:
        v = sub(e.p1, e.p0)
        L = dot(v, v)
        t = 0.0 if L == 0 else max(0.0, min(1.0, dot(sub(p, e.p0), v) / L))
        return norm(sub(p, add(e.p0, v, t)))
    a = wrap(ang(p, e.c) - e.a0)
    if (0 <= a <= e.sweep) if e.sweep > 0 else (e.sweep <= a <= 0):
        return abs(norm(sub(p, e.c)) - e.R)
    return min(norm(sub(p, e.p0)), norm(sub(p, e.p1)))


def self_check(cmds, blocks, d, n=40):
    """smallest (distance to the contour - d) along the path; < 0 = the tool cuts into the part"""
    cont = [Elem(cmds[i]['G'], (cmds[i - 1]['Z'], cmds[i - 1]['X'] / 2), (cmds[i]['Z'], cmds[i]['X'] / 2),
                 cmds[i].get('R', 0.0)) for i in range(1, len(cmds))]
    worst, p = math.inf, (blocks[0][2], blocks[0][1] / 2)
    for k, (g, x, z, R) in enumerate(blocks[1:]):
        q = (z, x / 2)
        e = Elem(g if g > 1 and R > 0 else 1, p, q, R)
        for i in range(n + 1):
            if k == 0 and i == 0 or k == len(blocks) - 2 and i == n:
                continue                                      # open ends
            if e.g == 1:
                pt = add(p, sub(q, p), i / n)
            else:
                a = e.a0 + e.sweep * i / n
                pt = add(e.c, (math.cos(a), math.sin(a)), R)
            worst = min(worst, min(_dist(pt, c) for c in cont) - d)
        p = q
    return worst


def kill_offset(cmds, mode, d, start_angle):
    """cmds -> (centre path blocks [(G, X, Z, R)], warnings)"""
    k = KillOffset(mode, d)
    out = k.solve(cmds, start_angle)
    w = self_check(cmds, out, d)
    if w < -1e-6:
        k.warnings.append(f"SELF CHECK: PATH {-w:.4f} TOO CLOSE TO THE PART, NOT SAFE")
    return out, k.warnings

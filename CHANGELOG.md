# Changelog

**English** · [ខ្មែរ](#ខ្មែរ)

All notable changes to this project. Versions follow [Semantic Versioning](https://semver.org/)
(MAJOR.MINOR.PATCH): MAJOR = the way to use it changes, MINOR = new features, PATCH = bug fixes.

## [1.0.0] – 2026-12-19

First stable release. Everything below is included.

### Compensation
- Tool nose radius compensation for lathe contours, programmed at the tool tip (no G41 / G42 on the machine).
- Elements G1, G2 / G3 with R; corners LTL, LTA, ATL, ATA; OD (turning) and ID (boring); nose R + finish allowance.
- Convex corner where the offsets do not meet → the tool rolls around the corner (arc R = offset).
- Checked against a DMG MORI NLX2500 CAM program: C1 chamfer, nose R0.4 → `X67.5314 Z0 → X70.0 Z-1.2343`.

### Large offset: KILL
- Short lines that a big offset makes disappear are removed: *d_crit* = L / (tan(a1/2) + tan(a2/2)),
  repeated until safe, with a WARNING for each one.
- `offset_kill.py`: the same for arcs and corner rolls on the offset level (first event first), arcs over 180°
  written as two blocks, self check → `WARNING ... NOT SAFE` if the path is still too close to the part.
- Groove arcs deeper than 180° are followed (before, the tool passed over the groove).

### Input / output
- Interactive input point by point (undo / reset), or **batch G-code** (paste or file; modal G / X / Z, comments,
  M30).
- Output: tool tip, or **offset only** (nose centre path). KILL ON / OFF.

### Demo and documents
- **Live demo** in the browser (`index.html`, GitHub Pages) with the same engine in JavaScript, presets and a
  toolpath view; checked identical to the Python version on 414 contours.
- README in English and Khmer, pictures in `docs/`, tests in `test_nose_radius_comp.py`.

### History before 1.0.0
- 2026-12-19 README: live demo link spacing, demo link in the Khmer part; CHANGELOG, CONTRIBUTING, issue template.
- 2026-12-17 README: live demo link.
- 2026-12-08 `index.html` live demo (GitHub Pages).
- 2026-12-05 KILL for large offsets, batch G-code input, offset only mode, roll-around fix before a G3 arc.
- 2026-12-04 First public version (LTL / LTA / ATL / ATA, OD / ID), README keywords.

---

## ខ្មែរ

បញ្ជីការផ្លាស់ប្ដូរសំខាន់ៗ។ លេខ version តាម [Semantic Versioning](https://semver.org/) (MAJOR.MINOR.PATCH):
MAJOR = របៀបប្រើប្ដូរ, MINOR = មុខងារថ្មី, PATCH = ជួសជុល bug។

### [1.0.0] – 2026-12-19

Version មានស្ថេរភាពលើកដំបូង ដែលមានគ្រប់មុខងារខាងក្រោម៖

- **Compensation:** nose radius compensation សម្រាប់ contour ក្រឡឹង program តាមចុង tool (មិនប្រើ G41 / G42)។
  G1, G2 / G3 ជាមួយ R; ជ្រុង LTL, LTA, ATL, ATA; OD និង ID; nose R + allowance; roll ជុំវិញជ្រុង convex។
  ផ្ទៀងផ្ទាត់ជាមួយ program CAM របស់ NLX2500: chamfer C1, nose R0.4 → `X67.5314 Z0 → X70.0 Z-1.2343`។
- **Offset ធំ: KILL:** លុបបន្ទាត់ខ្លីដែល offset ធ្វើឲ្យបាត់ (*d_crit* = L / (tan(a1/2) + tan(a2/2))) រហូតដល់ safe;
  `offset_kill.py` ធ្វើដូចគ្នាសម្រាប់ arc និង roll; arc លើស 180° ជា 2 block; self check → `NOT SAFE`;
  groove ជ្រៅលើស 180° tool ចុះតាមបាន។
- **Input / output:** វាយម្ដងមួយចំណុច ឬ **batch G-code** (paste ឬ file); output ចុង tool ឬ **offset only**;
  KILL ON / OFF។
- **Demo និងឯកសារ:** **Live demo** ក្នុង browser (`index.html`) ដែលប្រើ engine ដូចគ្នាជា JavaScript
  (ផ្ទៀងផ្ទាត់ដូច Python លើ contour 414); README ភាសាអង់គ្លេស និងខ្មែរ; tests។

ប្រវត្តិមុន 1.0.0: មើលភាគ English ខាងលើ។

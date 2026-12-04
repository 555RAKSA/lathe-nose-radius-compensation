# Lathe Nose Radius Compensation

**English** · [ខ្មែរ](#ខ្មែរ)

A small Python program that turns a finished lathe contour (from the drawing) into a **tool-tip program**
that already includes the **tool nose radius compensation** — no G41 / G42 needed on the machine.

It works the way an old-school programmer writes G-code by hand: give the contour point by point,
get the compensated X / Z (and arc R) back.

![example](docs/example.svg)

*Red squares P1…P5 = the compensated program (tool tip). Blue circles = the nose at each point; the green dots show
where the nose touches the contour, so the compensated path cuts the drawn shape exactly.*

![chamfer example](docs/example_chamfer.svg)

*Chamfer case: on a chamfer the tip path is **not** on the drawn line, because the tip is an imaginary point
(the corner of the square around the nose). If the tip were programmed on the drawn 45° chamfer, the nose would stay
√2·R from it and leave 0.41·R of material. The compensated points P2, P3, P5, P6 move the tip so the nose touches
the chamfer (green dots).*

## Why compensate?

![no compensation vs compensated](docs/compare_no_comp.svg)

*Same contour, nose R1.5. **1** – the tip programmed on the X / Z of the drawing: material is left on every chamfer and
radius (orange, 4.75 mm² in this half section). **2** – the compensated program from this tool: nothing left, nothing
over-cut. Areas measured on a 0.02 mm raster, tolerance 0.03 mm.*

## Lines or a true arc

The same shape drawn two ways, nose R0.8 (G-code from the drawing as given, `G01 / G03`):

| 3 lines (110°, 130°, 150°) – LTL | line – G3 R8 – line, tangent – LTA / ATL |
|---|---|
| `G01 X40 Z0`<br>`G01 X46.241 Z-1.136`<br>`G01 X52.000 Z-3.552`<br>`G01 X60 Z-10.4802` | `G01 X40 Z0`<br>`G01 X44.528 Z-0.824`<br>`G03 X52.912 Z-4.342 R8.000`<br>`G01 X60 Z-10.4802` |
| `G1 X38.6822 Z0`<br>`G1 X45.4534 Z-1.2325`<br>`G1 X51.6446 Z-3.8298`<br>`G1 X59.7856 Z-10.8802` | `G1 X38.6821 Z0`<br>`G1 X43.4753 Z-0.8723`<br>`G3 X52.6977 Z-4.742 R8.8`<br>`G1 X59.7856 Z-10.8802` |
| ![lines](docs/case_lines.svg) | ![arc](docs/case_arc.svg) |

Left on the part (half section, 0.01 mm raster): tip on the drawing **3.87 mm²** in both cases → compensated **0.00 mm²**,
no over-cut. The arc keeps its centre; its radius grows by the nose (R8 → R8.8, convex).

## Features

- Elements: **G1** line, **G2 / G3** arc with **R**
- All corner types: **LTL** (line–line), **LTA** (line–arc), **ATL** (arc–line), **ATA** (arc–arc)
- Convex corner where the offsets do not meet → the tool **rolls around the corner**
- **OD** (outside turning) and **ID** (boring)
- Nose radius + **finish allowance**
- Interactive: type one element at a time, see the result at once (undo / reset)
- Pure Python 3, no libraries

## Run

```
python nose_radius_comp.py
```
(Windows: double-click `Run.bat`)

```
Select Mode ([1] OD, [2] ID): 1
Enter nose radius R: 0.4
Enter allowance (finish stock) (Enter = 0.0):
Enter start X1: 68
Enter start Z1: 0
Enter _PrevAn (edge before the start) (Enter = 90.0):
Next element G1 / G2 / G3 (Enter = 1): 1
Enter X2 (Enter = 68.0): 70
Enter Z2 (Enter = 0.0): -1
...                                  (Enter = next element)
Next element G1 / G2 / G3 (Enter = 1):
Enter X2 (Enter = 70.0):
Enter Z2 (Enter = -1.0): -20

After Offset (Compensated tip XZ) {
 G1 X67.5314 Z0
 G1 X70.0 Z-1.2343
 G1 X70.0 Z-20.4
}
```
The point of a corner is known when the **next** element is given; the last point is always
the normal offset of the end.

Use it from your own code:

```python
from nose_radius_comp import NoseComp, block
contour = [{'G': 1, 'X': 68, 'Z': 0},
           {'G': 1, 'X': 70, 'Z': -1},
           {'G': 1, 'X': 70, 'Z': -20}]
for b in NoseComp('OD', nose=0.4).run(contour):
    print(block(*b))
```

## How it works

X is a **diameter**, so every radial distance is `X / 2`. Angles are
`_An = atan2(ΔX/2, ΔZ)` in degrees (0° = +Z, 90° = +X).

1. **Offset.** Each element is moved away from the material by `Offs = nose R + allowance`
   (the path of the nose **centre**).
   Line → parallel line. Arc → same centre, radius `R + Offs` (convex) or `R − Offs` (concave).
2. **Corners.** The two offset elements are joined:
   - **LTL** – bisector: half angle `_Dan = (_An − _PrevAn) / 2`, distance `Offs / cos(_Dan)`
     in the direction `_An − 90 − _Dan`.
   - **LTA / ATL** – tangent point of the offset line on the offset arc (`asin`).
   - **ATA** – crossing of the two offset circles (law of cosines).
   - Offsets that do not meet (convex, not tangent) → an arc of radius `Offs` around the corner.
3. **Centre → tip.** The machine is programmed at the tip point:
   OD `X − 2R, Z − R`, ID `X + 2R, Z − R` (R = nose radius).

**ID** uses the same formulas with the offset on the other side (`Offs` negative).

## Checked

- Finish of a C1 chamfer, nose R0.4: `X67.5314 Z0 → X70.0 Z-1.2343` — the same as a
  DMG MORI NLX2500 CAM program (`X67.531 Z0 → X70. Z-1.234`).
- `python test_nose_radius_comp.py` – known answers for LTL / LTA / ATL / ATA, OD and ID.

## Limits

- Arcs up to 180° (R is always positive).
- A concave arc with R ≤ offset is cut as a straight line (the nose cannot follow it).
- G2 / G3 are used as given in the contour: check the arc direction convention of your machine
  (front / rear turret).
- This is the compensation only: no roughing passes, no checks for gouges on very short elements.
- **Always check the program on the machine (dry run / single block) before cutting.**

## License

MIT © 2026 Phrak Raksa — see [LICENSE](LICENSE).

## Keywords

tool nose radius compensation · TNRC · G41 / G42 equivalent · imaginary tool tip · tip-point programming ·
CNC lathe · turning · boring · G-code · Fanuc · Siemens Sinumerik · DMG MORI NLX · cutter compensation ·
contour offset · CAD/CAM · Python · CNC education · TVET · Khmer

---

## ខ្មែរ

កម្មវិធី Python តូចមួយ ដែលបំប្លែង contour របស់គំនូរ (ការងារក្រឡឹង) ទៅជា **program តាមចុង tool (tip point)**
ដែលបានគិត **nose radius compensation** រួចហើយ — មិនចាំបាច់ប្រើ G41 / G42 លើម៉ាស៊ីនទេ។

វាធ្វើការដូចអ្នកសរសេរ G-code ដោយដៃ៖ វាយ contour ម្ដងមួយចំណុច ហើយទទួលបាន X / Z (និង R របស់ arc)
ដែលបាន compensate រួច។

![example](docs/example.svg)

*ការ៉េក្រហម P1…P5 = program ដែលបាន compensate (ចុង tool)។ រង្វង់ខៀវ = nose នៅចំណុចនីមួយៗ ហើយចំណុចបៃតង
បង្ហាញកន្លែងដែល nose ប៉ះ contour ដូច្នេះផ្លូវដែលបាន compensate កាត់ចេញរាងដូចគំនូរពិតប្រាកដ។*

![chamfer example](docs/example_chamfer.svg)

*ករណី chamfer: នៅលើ chamfer ផ្លូវ tip **មិននៅលើ** បន្ទាត់គំនូរទេ ព្រោះ tip ជាចំណុចស្រមើស្រមៃ (ជ្រុងនៃការ៉េជុំវិញ nose)។
បើ program tip នៅលើ chamfer 45° តាមគំនូរ nose នឹងនៅឆ្ងាយ √2·R ហើយទុក material 0.41·R មិនបានកាត់។
ចំណុច P2, P3, P5, P6 ដែលបាន compensate រំកិល tip ដើម្បីឲ្យ nose ប៉ះ chamfer (ចំណុចបៃតង)។*

### ហេតុអ្វីត្រូវ compensate?

![no compensation vs compensated](docs/compare_no_comp.svg)

*Contour ដូចគ្នា, nose R1.5។ **1** – program tip តាម X / Z របស់គំនូរផ្ទាល់: នៅសល់ material លើ chamfer និង radius
ទាំងអស់ (ពណ៌ទឹកក្រូច, 4.75 mm² ក្នុងពាក់កណ្ដាល section នេះ)។ **2** – program ដែលបាន compensate ដោយកម្មវិធីនេះ:
គ្មាន material នៅសល់ និងគ្មានការកាត់ចូល part។ ផ្ទៃវាស់លើ raster 0.02 mm, tolerance 0.03 mm។*

### បន្ទាត់ ឬ arc ពិត

រាងដូចគ្នា គូរពីរបៀប, nose R0.8 (មើលតារាង និងរូបខាងលើក្នុងភាគ English)។
- **បន្ទាត់ ៣** (110°, 130°, 150°) → ជ្រុង LTL ៣ កន្លែង
- **បន្ទាត់ – G3 R8 – បន្ទាត់** (tangent) → LTA / ATL។ Arc រក្សាផ្ចិតដដែល ហើយកាំធំឡើងដោយ nose (R8 → R8.8, convex)

Material នៅសល់: program tip តាមគំនូរ **3.87 mm²** ទាំងពីរករណី → បាន compensate **0.00 mm²** ហើយគ្មានការកាត់ចូល part។

### មុខងារ

- Element: **G1** បន្ទាត់, **G2 / G3** arc ជាមួយ **R**
- ជ្រុងគ្រប់ប្រភេទ: **LTL** (line–line), **LTA** (line–arc), **ATL** (arc–line), **ATA** (arc–arc)
- ជ្រុង convex ដែល offset មិនជួបគ្នា → tool **រំកិលជុំវិញជ្រុង**
- **OD** (ក្រឡឹងខាងក្រៅ) និង **ID** (ចោះខាងក្នុង)
- Nose radius + **allowance** សម្រាប់ finish
- វាយម្ដងមួយ element ហើយឃើញលទ្ធផលភ្លាម (undo / reset)
- Python 3 សុទ្ធ មិនត្រូវការ library

### របៀបរត់

```
python nose_radius_comp.py
```
(Windows: ចុចពីរដងលើ `Run.bat`)

### របៀបគណនា

X ជា **អង្កត់ផ្ចិត** ដូច្នេះចម្ងាយតាមកាំគឺ `X / 2`។ មុំ `_An = atan2(ΔX/2, ΔZ)` គិតជាដឺក្រេ
(0° = +Z, 90° = +X)។

1. **Offset:** element នីមួយៗរំកិលចេញពី material ដោយ `Offs = nose R + allowance` (ផ្លូវរបស់ **ផ្ចិត** nose)។
   បន្ទាត់ → បន្ទាត់ស្រប។ Arc → ផ្ចិតដដែល កាំ `R + Offs` (convex) ឬ `R − Offs` (concave)។
2. **ជ្រុង:** ភ្ជាប់ element ពីរដែលបាន offset៖
   - **LTL** – bisector: ពាក់កណ្ដាលមុំ `_Dan = (_An − _PrevAn) / 2`, ចម្ងាយ `Offs / cos(_Dan)`
     តាមទិស `_An − 90 − _Dan`
   - **LTA / ATL** – ចំណុច tangent រវាងបន្ទាត់ offset និង arc offset (`asin`)
   - **ATA** – ចំណុចប្រសព្វរវាងរង្វង់ offset ពីរ (law of cosines)
   - Offset មិនជួបគ្នា (convex មិន tangent) → arc កាំ `Offs` ជុំវិញជ្រុង
3. **ផ្ចិត → ចុង:** ម៉ាស៊ីនត្រូវ program តាមចុង tool:
   OD `X − 2R, Z − R`, ID `X + 2R, Z − R` (R = nose radius)។

### ការផ្ទៀងផ្ទាត់

- Finish chamfer C1, nose R0.4: `X67.5314 Z0 → X70.0 Z-1.2343` ដូច program CAM របស់ DMG MORI NLX2500
  (`X67.531 Z0 → X70. Z-1.234`)
- `python test_nose_radius_comp.py` – test ដែលដឹងចម្លើយ សម្រាប់ LTL / LTA / ATL / ATA, OD និង ID

### ចំណុចកំណត់

- Arc មិនលើស 180° (R វិជ្ជមានជានិច្ច)
- Arc concave ដែល R ≤ offset ត្រូវកាត់ជាបន្ទាត់ត្រង់ (nose ធំជាង arc)
- G2 / G3 ប្រើតាម contour ដែលបញ្ចូល: សូមពិនិត្យទិស arc របស់ម៉ាស៊ីនបង (turret មុខ / ក្រោយ)
- នេះជាតែការគណនា compensation ប៉ុណ្ណោះ: មិនមាន rough pass ឬការពិនិត្យ gouge លើ element ខ្លីៗទេ
- **ត្រូវពិនិត្យ program លើម៉ាស៊ីន (dry run / single block) ជានិច្ច មុនពេលកាត់ពិត**

### License

MIT © 2026 Phrak Raksa — មើល [LICENSE](LICENSE)

### ពាក្យគន្លឹះ

ការគណនា nose radius · tool nose radius compensation · G41 / G42 · ចុង tool ស្រមើស្រមៃ · ម៉ាស៊ីនក្រឡឹង CNC ·
ក្រឡឹង · G-code · Fanuc · Siemens · ការអប់រំ CNC · TVET

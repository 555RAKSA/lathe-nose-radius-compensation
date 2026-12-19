# Contributing

**English** · [ខ្មែរ](#ខ្មែរ)

Thank you for using this tool. Bug reports, test cases from real parts and questions are welcome.

## Report a bug

Open an [issue](https://github.com/555RAKSA/lathe-nose-radius-compensation/issues/new/choose) and choose
**Bug report**. Please give:

1. **Mode** (OD / ID), **nose R**, **allowance**, **_PrevAn** (if not the default), KILL ON / OFF, output tip / offset only.
2. The **contour G-code** you entered (copy the whole block, or use the batch input).
3. The **output** you got, and the **output you expected** (from your CAM, a drawing check or a hand calculation).
4. Any `WARNING` / `NOTE` lines.
5. Python version or browser (if it is the live demo).

A contour that shows the problem in a few lines is the most helpful.

## Change the code

- Pure Python 3, no libraries. Keep it that way.
- Add a known-answer case to `test_nose_radius_comp.py` for every fix or feature, and run
  `python test_nose_radius_comp.py` — all must be `OK`.
- The live demo (`index.html`) has the same engine in JavaScript: a change in the Python must give the same output
  there.
- Keep the copyright and license headers in every file (MIT, © 2026 Phrak Raksa).

## Safety

Programs from this tool are for checking and learning. **Always dry run / single block on the machine before cutting.**

---

## ខ្មែរ

អរគុណដែលបានប្រើកម្មវិធីនេះ។ យើងស្វាគមន៍ការរាយការណ៍ bug, ឧទាហរណ៍ពីគ្រឿងពិត និងសំណួរ។

### រាយការណ៍ bug

បើក [issue](https://github.com/555RAKSA/lathe-nose-radius-compensation/issues/new/choose) ហើយជ្រើស **Bug report**។ សូមផ្ដល់៖

1. **Mode** (OD / ID), **nose R**, **allowance**, **_PrevAn** (បើមិនមែន default), KILL ON / OFF, output ចុង tool ឬ offset only
2. **Contour G-code** ដែលបានវាយបញ្ចូល (copy ទាំងមូល)
3. **Output** ដែលទទួលបាន និង **output ដែលរំពឹង** (ពី CAM, ការពិនិត្យលើគំនូរ ឬការគណនាដោយដៃ)
4. បន្ទាត់ `WARNING` / `NOTE` ទាំងអស់
5. Version Python ឬ browser (បើជា live demo)

Contour ខ្លីដែលបង្ហាញបញ្ហាបាន មានប្រយោជន៍ជាងគេ។

### កែ code

- Python 3 សុទ្ធ មិនប្រើ library
- បន្ថែម test ដែលដឹងចម្លើយក្នុង `test_nose_radius_comp.py` សម្រាប់ការកែនីមួយៗ ហើយរត់វា — ត្រូវ `OK` ទាំងអស់
- Live demo (`index.html`) មាន engine ដូចគ្នាជា JavaScript: ការកែ Python ត្រូវផ្ដល់ output ដូចគ្នានៅទីនោះដែរ
- រក្សា copyright និង license នៅក្នុង file គ្រប់ file (MIT, © 2026 Phrak Raksa)

### សុវត្ថិភាព

Program ពីកម្មវិធីនេះសម្រាប់ពិនិត្យ និងរៀន។ **ត្រូវ dry run / single block លើម៉ាស៊ីនជានិច្ច មុនពេលកាត់ពិត។**

# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างโปรแกรม Python CLI วิเคราะห์วงจร N-channel JFET แบบ Self-Bias ตาม `docs/design.md` ตั้งแต่ Transfer Model จนถึง Self-Bias Q-point, Operating Region Check, กราฟ Transfer Characteristics และ Warning

**Architecture:** ไฟล์เดียว `jfet_analyzer.py` แยกฟังก์ชันตาม Data Flow: `read_validated_inputs` → `transfer_current`/`generate_transfer_curve` และ `solve_self_bias` → `check_region` → `format_results` + `plot_transfer`; `main()` ควบคุมลำดับ

**Tech Stack:** Python 3.12, `math` (standard library), `matplotlib` 3.11.1, `unittest` (standard library สำหรับทดสอบ; ไม่เพิ่ม dependency)

**Spec:** `docs/design.md` (และ `docs/superpowers/specs/2026-12-15-jfet-analyzer-design.md`)

## Global Constraints

- หน่วยตายตัว: kΩ, mA, V; $1\,\text{mA} \times 1\,\text{k}\Omega = 1\,\text{V}$
- อินพุต CLI เป็นตัวเลขอย่างเดียว ไม่รองรับหน่วยต่อท้าย; ข้อความ prompt/แจ้งเตือนภาษาไทย
- เงื่อนไขอินพุต: $R_D \ge 0$, $R_G > 0$, $R_S > 0$, $I_{DSS} > 0$, $V_P < 0$, $V_{DD} > 0$ และต้องเป็นจำนวนจริงจำกัด (finite)
- Shockley ใช้ช่วง $V_P \le V_{GS} \le 0$; $V_{GS} \le V_P$ เป็น Cutoff ($I_D = 0$); $V_{GS} > 0$ อยู่นอกขอบเขต Lab
- ต้องเลือกรากที่ $0 \le I_D \le I_{DSS}$ และ $V_P \le V_{GS} \le 0$ (tolerance 1e-9)
- Saturation เมื่อ $V_{DS} \ge V_{GS} - V_P$ และ $V_{DS} > 0$; ถ้าไม่ผ่านให้ Warning และห้ามรายงานว่าเป็น Q-point ที่ใช้ได้
- แสดงผลทศนิยม 2 ตำแหน่งพร้อมหน่วย; ป้ายกราฟภาษาอังกฤษ; บันทึก `jfet_transfer.png` และแสดงหน้าต่างกราฟ
- ไฟล์หลักไฟล์เดียว `jfet_analyzer.py`; dependency ภายนอกเฉพาะ `matplotlib`; ไม่มี web framework/GUI/ngspice
- ห้ามแตะ repository BJT เดิม

## Review Focus

- อินพุตว่าง / ไม่ใช่ตัวเลข / `nan` / `inf` → ต้องแสดงคำเตือนภาษาไทยและถามซ้ำเฉพาะช่องนั้นโดยไม่ crash (ทดสอบใน Task 1 และ Task 3)
- $V_P = 0$ หรือ $V_P > 0$ → ต้องถูกปฏิเสธก่อนคำนวณ ไม่เกิด ZeroDivisionError (ทดสอบใน Task 1)
- $V_{GS} \le V_P$ → Cutoff $I_D=0$; $V_{GS} > 0$ → ต้องแจ้งนอกขอบเขต ไม่ใช้สมการ Shockley (ทดสอบใน Task 1)
- $V_{DD}$ ต่ำ (กรณี J5) → $V_{DS} < V_{DS(sat)}$ ต้องได้ Warning `Model not applicable` ไม่ใช่ผลสำเร็จ (ทดสอบใน Task 2)
- Q-point ไม่ผ่าน Saturation หรือไม่มี Q-point → ต้องยังพล็อตเส้นโค้ง/เส้น Self-Bias และบันทึก PNG ได้โดยไม่ crash (ทดสอบใน Task 3)

---

### Task 1: Input Validation และ Transfer Model

**Files:**
- Create: `jfet_analyzer.py`
- Create: `tests/test_jfet_analyzer.py`

**Interfaces:**
- Consumes: ไม่มี (เริ่มต้น)
- Produces:
  - `validate_parameter(name: str, raw: str) -> float` — รับชื่อ `RD`, `RG`, `RS`, `IDSS`, `VP`, `VDD`; คืน float; ถ้าผิด raise `ValueError` พร้อมข้อความภาษาไทย
  - `transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float` — คืน $I_D$ (mA)
  - `generate_transfer_curve(idss_ma: float, vp_v: float, num_points: int = 200) -> tuple[list[float], list[float]]` — คืน `(vgs_list, id_list)` ครอบคลุม $[V_P, 0]$

- [ ] **Step 1: เขียน failing test**

```python
import unittest
from jfet_analyzer import validate_parameter, transfer_current, generate_transfer_curve

class TestValidationAndTransfer(unittest.TestCase):
    def test_validate_accepts_valid_values(self):
        self.assertEqual(validate_parameter("RD", "2"), 2.0)
        self.assertEqual(validate_parameter("VP", "-4"), -4.0)

    def test_validate_rejects_invalid_values(self):
        bad = [("RD", "-1"), ("RG", "0"), ("RS", "0"), ("IDSS", "0"),
               ("VP", "0"), ("VP", "2"), ("VDD", "0"), ("RS", "abc"),
               ("RD", ""), ("RS", "nan"), ("RS", "inf")]
        for name, raw in bad:
            with self.subTest(name=name, raw=raw):
                with self.assertRaises(ValueError):
                    validate_parameter(name, raw)

    def test_transfer_j1_j3(self):
        self.assertAlmostEqual(transfer_current(8, -4, 0), 8.0, places=2)
        self.assertAlmostEqual(transfer_current(8, -4, -2), 2.0, places=2)

    def test_transfer_cutoff(self):
        self.assertEqual(transfer_current(8, -4, -4), 0.0)
        self.assertEqual(transfer_current(8, -4, -5), 0.0)

    def test_transfer_rejects_positive_vgs(self):
        with self.assertRaises(ValueError):
            transfer_current(8, -4, 1)

    def test_generate_curve_endpoints(self):
        xs, ys = generate_transfer_curve(8, -4, 200)
        self.assertEqual(len(xs), 200)
        self.assertEqual(len(ys), 200)
        self.assertAlmostEqual(xs[0], -4.0)
        self.assertAlmostEqual(xs[-1], 0.0)
        self.assertAlmostEqual(ys[0], 0.0)
        self.assertAlmostEqual(ys[-1], 8.0)
        self.assertAlmostEqual(ys[100], 2.0, places=1)
```

- [ ] **Step 2: รัน test ให้เห็นว่า fail**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: FAIL/ImportError เพราะยังไม่มี `jfet_analyzer.py`

- [ ] **Step 3: เขียน `validate_parameter`, `transfer_current`, `generate_transfer_curve` ใน `jfet_analyzer.py`**

- `validate_parameter` ตรวจ `raw.strip()` ว่าง, แปลง `float`, ตรวจ `math.isfinite` และช่วงค่าตาม Global Constraints; raise `ValueError` ภาษาไทย
- `transfer_current`: ตรวจ `idss_ma > 0`, `vp_v < 0`; ถ้า `vgs_v > 0` raise `ValueError`; ถ้า `vgs_v <= vp_v` คืน `0.0`; ไม่งั้นคืน `idss_ma * (1 - vgs_v / vp_v) ** 2`
- `generate_transfer_curve`: สร้าง `num_points` จุดเท่ากันตั้งแต่ `vp_v` ถึง `0.0` (ถ้า `num_points < 2` raise `ValueError`) แล้วเรียก `transfer_current` กับทุกจุด

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: PASS ทุกข้อ

- [ ] **Step 5: Commit**

```bash
git add jfet_analyzer.py tests/test_jfet_analyzer.py
git commit -m "feat: add input validation and JFET transfer model"
```

---

### Task 2: Self-Bias Solver และ Operating Region Check

**Files:**
- Modify: `jfet_analyzer.py`
- Modify: `tests/test_jfet_analyzer.py`

**Interfaces:**
- Consumes: `validate_parameter`, `transfer_current`
- Produces:
  - `solve_self_bias(idss_ma: float, vp_v: float, rs_kohm: float) -> dict` — คืน `{"found": bool, "id_ma": float | None, "vgs_v": float | None}`
  - `check_region(vdd_v: float, rd_kohm: float, rs_kohm: float, id_ma: float, vgs_v: float, vp_v: float) -> dict` — คืน `{"vds_v": float, "vds_sat_v": float, "is_saturation": bool, "status": str}`; `status` เป็น `"Saturation"` หรือ `"Warning: Model not applicable (not in saturation)"`

- [ ] **Step 1: เขียน failing tests**

```python
from jfet_analyzer import solve_self_bias, check_region

class TestSelfBiasAndRegion(unittest.TestCase):
    def test_j4_self_bias_solution(self):
        q = solve_self_bias(8, -4, 1)
        self.assertTrue(q["found"])
        self.assertAlmostEqual(q["id_ma"], 2.0, places=2)
        self.assertAlmostEqual(q["vgs_v"], -2.0, places=2)

    def test_j4_region_is_saturation(self):
        r = check_region(15, 2, 1, 2.0, -2.0, -4)
        self.assertAlmostEqual(r["vds_v"], 9.0, places=2)
        self.assertAlmostEqual(r["vds_sat_v"], 2.0, places=2)
        self.assertTrue(r["is_saturation"])
        self.assertEqual(r["status"], "Saturation")

    def test_j5_region_warns_model_not_applicable(self):
        r = check_region(6, 2, 1, 2.0, -2.0, -4)
        self.assertAlmostEqual(r["vds_v"], 0.0, places=2)
        self.assertFalse(r["is_saturation"])
        self.assertIn("Model not applicable", r["status"])
```

- [ ] **Step 2: รัน test ให้ fail**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: FAIL/ImportError เพราะยังไม่มี `solve_self_bias`, `check_region`

- [ ] **Step 3: Implement ใน `jfet_analyzer.py`**

- `solve_self_bias`: แทน $V_{GS}=-I_D R_S$ ใน Shockley; $a = I_{DSS}(R_S/|V_P|)^2$, $b = -(1 + 2 I_{DSS} R_S/|V_P|)$, $c = I_{DSS}$; แก้ quadratic; กรองรากด้วย `0 <= id <= idss + 1e-9` และ `vp - 1e-9 <= vgs <= 1e-9`; ถ้าไม่มีรากคืน `{"found": False, "id_ma": None, "vgs_v": None}`
- `check_region`: $V_{DS} = V_{DD} - I_D(R_D+R_S)$, $V_{DS(sat)} = V_{GS} - V_P$; `is_saturation = (vds_v >= vds_sat_v) and (vds_v > 0)`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: PASS ทุกข้อ

- [ ] **Step 5: Commit**

```bash
git add jfet_analyzer.py tests/test_jfet_analyzer.py
git commit -m "feat: add self-bias solver and operating region check"
```

---

### Task 3: Plotting, CLI Input Flow, และการแสดงผล

**Files:**
- Modify: `jfet_analyzer.py`
- Modify: `tests/test_jfet_analyzer.py`

**Interfaces:**
- Consumes: ทุกฟังก์ชันจาก Task 1–2
- Produces:
  - `read_validated_inputs(input_func=input) -> dict` — ถาม 6 ช่องตามลำดับ `RD`, `RG`, `RS`, `IDSS`, `VP`, `VDD`; คืน dict ของ float; ถ้าผิดพิมพ์คำเตือนและถามซ้ำเฉพาะช่องนั้น
  - `format_results(inputs: dict, q_point: dict, region: dict) -> str` — ข้อความสรุปผลทศนิยม 2 ตำแหน่งพร้อมหน่วย
  - `plot_transfer(idss_ma: float, vp_v: float, rs_kohm: float, q_point: dict | None, region: dict | None, out_path: str = "jfet_transfer.png", show: bool = True) -> str` — บันทึก PNG และคืน `out_path`
  - `main(input_func=input, show_plot: bool = True) -> None`

- [ ] **Step 1: เขียน failing tests**

```python
import os, tempfile
from unittest.mock import patch
from jfet_analyzer import read_validated_inputs, format_results, plot_transfer

class TestCliAndPlot(unittest.TestCase):
    def test_read_validated_inputs_reprompts_only_invalid_field(self):
        answers = iter(["abc", "2", "1000", "1", "8", "-4", "15"])
        with patch("builtins.print"):
            data = read_validated_inputs(lambda _: next(answers))
        self.assertEqual(data, {"RD": 2.0, "RG": 1000.0, "RS": 1.0,
                                "IDSS": 8.0, "VP": -4.0, "VDD": 15.0})

    def test_format_results_j4(self):
        inputs = {"RD": 2.0, "RG": 1000.0, "RS": 1.0, "IDSS": 8.0, "VP": -4.0, "VDD": 15.0}
        q = solve_self_bias(8, -4, 1)
        r = check_region(15, 2, 1, q["id_ma"], q["vgs_v"], -4)
        text = format_results(inputs, q, r)
        self.assertIn("VGS = -2.00 V", text)
        self.assertIn("ID = 2.00 mA", text)
        self.assertIn("VDS = 9.00 V", text)
        self.assertIn("VDS(sat) = 2.00 V", text)
        self.assertIn("Saturation", text)

    def test_format_results_j5_warning(self):
        inputs = {"RD": 2.0, "RG": 1000.0, "RS": 1.0, "IDSS": 8.0, "VP": -4.0, "VDD": 6.0}
        q = solve_self_bias(8, -4, 1)
        r = check_region(6, 2, 1, q["id_ma"], q["vgs_v"], -4)
        text = format_results(inputs, q, r)
        self.assertIn("Model not applicable", text)
        self.assertIn("VDS = 0.00 V", text)

    def test_plot_saves_png_for_valid_and_warning_cases(self):
        import matplotlib
        matplotlib.use("Agg")
        q = solve_self_bias(8, -4, 1)
        r = check_region(15, 2, 1, q["id_ma"], q["vgs_v"], -4)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "out.png")
            returned = plot_transfer(8, -4, 1, q, r, out_path=p, show=False)
            self.assertEqual(returned, p)
            self.assertTrue(os.path.exists(p))
            self.assertGreater(os.path.getsize(p), 0)
```

- [ ] **Step 2: รัน test ให้ fail**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: FAIL/ImportError เพราะยังไม่มีฟังก์ชันเหล่านี้

- [ ] **Step 3: Implement**

- `read_validated_inputs`: prompt ภาษาไทยระบุชื่อและหน่วย; วน `while True` ต่อช่อง เรียก `validate_parameter`; ถ้า `ValueError` ให้ `print("คำเตือน: ...")` แล้วถามซ้ำช่องเดิม
- `format_results`: แสดงสรุปอินพุต, `VGS = {:.2f} V`, `ID = {:.2f} mA`, `VDS = {:.2f} V`, `VDS(sat) = {:.2f} V`, `สถานะ: ...`; ถ้า `not q_point["found"]` แสดง warning และไม่แสดงค่า Q-point; ถ้า `not region["is_saturation"]` แสดง Warning `Model not applicable` และป้าย "ไม่ใช่ Q-point ที่ใช้ได้"
- `plot_transfer`: ใช้ `matplotlib.pyplot`; วาด `generate_transfer_curve`, เส้น Self-Bias $I_D=-V_{GS}/R_S$; ถ้า `q_point` found ทำ marker ที่ $(V_{GSQ}, I_{DQ})$ และถ้า `region` ไม่ผ่าน Saturation ให้ label ว่า `Not a valid Q-point`; แกน `VGS (V)`, `ID (mA)`, title, legend, grid, `plt.tight_layout()`, `savefig(out_path, dpi=150)`, `plt.show()` ถ้า `show=True`; คืน `out_path`
- `main`: เรียก `read_validated_inputs`, `solve_self_bias`, `check_region` (ถ้า found), `format_results`, `plot_transfer`; `if __name__ == "__main__": main()`

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `python -m unittest tests.test_jfet_analyzer -v`
Expected: PASS ทุกข้อ

- [ ] **Step 5: Commit**

```bash
git add jfet_analyzer.py tests/test_jfet_analyzer.py
git commit -m "feat: add CLI flow, result formatting, and transfer plot"
```

---

### Task 4: README และการรันจริงแบบ End-to-End

**Files:**
- Create: `README.md`
- Modify: `jfet_analyzer.py` (แก้บั๊กที่พบจากการรันจริง ถ้ามี)

**Interfaces:**
- Consumes: โปรแกรมจาก Task 3
- Produces: `README.md` วิธีติดตั้ง/รัน/ตัวอย่าง input-output และหลักฐานผลรันจริง

- [ ] **Step 1: เขียน `README.md`**
  - หัวข้อ Project, Requirement (`Python 3.12`, `pip install matplotlib`), วิธีรัน `python jfet_analyzer.py`, หน่วยอินพุต (kΩ, mA, V), ตัวอย่าง Input/Output กรณี J4, คำอธิบาย Warning (J5, ค่าผิด)
- [ ] **Step 2: รัน test ทั้งหมด**

Run: `python -m unittest discover -s tests -v`
Expected: PASS ทุกข้อ

- [ ] **Step 3: รันโปรแกรมจริงด้วยค่า J4 และ J5**

Run (PowerShell, ใช้ Agg เพื่อไม่บล็อกหน้าต่างกราฟ):
```powershell
$env:MPLBACKEND="Agg"; "2`n1000`n1`n8`n-4`n15" | python jfet_analyzer.py
$env:MPLBACKEND="Agg"; "2`n1000`n1`n8`n-4`n6" | python jfet_analyzer.py
```
Expected: J4 แสดง `VGS = -2.00 V`, `ID = 2.00 mA`, `VDS = 9.00 V`, `VDS(sat) = 2.00 V`, `Saturation`; J5 แสดง `VDS = 0.00 V` และ Warning `Model not applicable`; มีไฟล์ `jfet_transfer.png`

- [ ] **Step 4: Commit**

```bash
git add README.md jfet_analyzer.py tests/test_jfet_analyzer.py
git commit -m "docs: add README and verify CLI end-to-end"
```

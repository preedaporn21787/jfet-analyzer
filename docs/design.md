# Lab 05 — JFET Analyzer: Design Document

- **Project:** JFET Self-Bias Analyzer (N-channel JFET)
- **Course:** ENG29 2121 Computer Programming for Electrical Engineers
- **วันที่:** 2026-12-15
- **สถานะเอกสาร:** Step 3–4 — Requirements, Input/Output Contract และ Architecture Diagram (พร้อมสำหรับเริ่ม Step 5)

---

## 1. Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าและผู้เรียนอิเล็กทรอนิกส์จำเป็นต้องคำนวณวงจร N-channel JFET แบบ Self-Bias เพื่อหาจุดทำงาน Q-point และดูกราฟ Transfer Characteristics ประกอบการเรียน/ตรวจการบ้าน แต่การคำนวณด้วยมือต้องทำหลายขั้นตอน ได้แก่ แทนสมการ Shockley ร่วมกับเส้น Self-Bias แก้สมการกำลังสอง เลือกรากที่อยู่ในช่วงทางกายภาพ ตรวจสอบว่าอยู่ใน Saturation หรือไม่ และวาดกราฟ ซึ่งเสียเวลาและเกิดข้อผิดพลาดได้ง่าย โดยเฉพาะเรื่องหน่วย (mA, kΩ, V) และการเลือกรากที่ผิด

โปรแกรมนี้จึงมีเป้าหมายรับค่าพารามิเตอร์ของวงจรผ่านเทอร์มินัล ตรวจสอบความถูกต้องของอินพุต คำนวณ Q-point ตามสมการ Shockley พร้อมตรวจสอบเงื่อนไข Saturation และพล็อตกราฟ Transfer Characteristics ที่แสดงจุดตัดระหว่างเส้นโค้ง Shockley กับเส้น Self-Bias Line เพื่อให้ผู้ใช้เห็นความสัมพันธ์ของตัวแปรและตรวจสอบผลลัพธ์ได้ด้วยตนเอง

---

## 2. Functional Requirements (อย่างน้อย 3 ข้อ)

| ID | ข้อกำหนด | Input | Output |
|---|---|---|---|
| **FR-01** | **Transfer Model:** คำนวณกระแส $I_D$ ตามสมการ Shockley $I_D = I_{DSS}\left(1 - V_{GS}/V_P\right)^2$ ในช่วง $V_P \le V_{GS} \le 0$ สำหรับ N-channel JFET ($V_P < 0$) และสร้างชุดข้อมูลสำหรับกราฟ Transfer Curve | $I_{DSS}$ (mA), $V_P$ (V), $V_{GS}$ (V) ค่าเดี่ยว หรือช่วง $V_{GS}$ สำหรับ sweep | $I_D$ (mA) ที่สอดคล้องกับช่วงที่กำหนด; กรณี $V_{GS} \le V_P$ จัดเป็น Cutoff และคืน $I_D = 0$; กรณี $V_{GS} > 0$ แจ้งเตือนว่าอยู่นอกขอบเขตของ Lab นี้ |
| **FR-02** | **รับอินพุตและตรวจสอบทีละค่า:** รับค่าพารามิเตอร์วงจรผ่าน CLI ทีละค่าตามลำดับ และตรวจสอบว่าเป็นจำนวนจริงจำกัดและอยู่ในช่วงที่กำหนด ถ้าค่าผิดให้แสดงข้อความเตือนภาษาไทยแล้วถามซ้ำเฉพาะช่องนั้น | $R_D$ (kΩ), $R_G$ (kΩ), $R_S$ (kΩ), $I_{DSS}$ (mA), $V_P$ (V), $V_{DD}$ (V) | ชุดพารามิเตอร์ที่ผ่านการตรวจสอบ หรือข้อความเตือนและคำถามซ้ำเฉพาะช่องที่ผิด |
| **FR-03** | **Self-Bias Solver:** หา Q-point จากจุดตัดของสมการ Shockley กับเส้น Self-Bias $V_{GS} = -I_D R_S$ (เนื่องจาก $V_G \approx 0$ และกระแสเกต $I_G \approx 0$) โดยเลือกรากที่อยู่ในช่วงทางกายภาพ $0 \le I_D \le I_{DSS}$ และ $V_P \le V_{GS} \le 0$ | $I_{DSS}$ (mA), $V_P$ (V), $R_S$ (kΩ) | $I_{DQ}$ (mA), $V_{GSQ}$ (V), สถานะว่าพบรากที่ใช้ได้หรือไม่; ถ้าไม่มีรากที่ผ่านเงื่อนไข ให้แจ้งเตือนและไม่รายงาน Q-point ที่ใช้ได้ |
| **FR-04** | **ตรวจสอบ Operating Region:** คำนวณ $V_{DS} = V_{DD} - I_D(R_D + R_S)$ และ $V_{DS(sat)} = V_{GS} - V_P$ แล้วตรวจเงื่อนไข Saturation ของ N-channel JFET คือ $V_{DS} \ge V_{GS} - V_P$ (และ $V_{DS} > 0$) | $V_{DD}$, $R_D$, $R_S$, $I_D$, $V_{GS}$, $V_P$ (หน่วย V, kΩ, mA) | $V_{DS}$ (V), $V_{DS(sat)}$ (V), สถานะ `Saturation` หรือคำเตือน `Model not applicable / ไม่อยู่ใน Saturation` |
| **FR-05** | **แสดงผลลัพธ์ใน CLI:** แสดงสรุปอินพุต ค่า Q-point และสถานะ โดยตัวเลขทศนิยม 2 ตำแหน่งพร้อมหน่วย | ผลจาก FR-02 ถึง FR-04 | ข้อความสรุปในเทอร์มินัล: $V_{GS}$ (V), $I_D$ (mA), $V_{DS}$ (V), $V_{DS(sat)}$ (V), สถานะ และคำเตือน (ถ้ามี) |
| **FR-06** | **พล็อต Transfer Characteristics:** วาดเส้นโค้ง Shockley สำหรับ $V_{GS} \in [V_P, 0]$, เส้น Self-Bias $I_D = -V_{GS}/R_S$, และทำเครื่องหมายจุด Q-point พร้อมบันทึกเป็นไฟล์ภาพและแสดงหน้าต่างกราฟ | ข้อมูลเส้นโค้งจาก FR-01, ค่า Q-point จาก FR-03/FR-04, $R_S$ | ไฟล์ `jfet_transfer.png` และหน้าต่างกราฟที่มีแกน $V_{GS}$ (V), $I_D$ (mA), title, legend, grid; ถ้า Q-point ใช้ไม่ได้หรือไม่มีราก ให้ยังวาดกราฟและแสดงคำเตือน/ป้ายกำกับตามกรณี |
| **FR-07** | **รองรับ $R_G$ ตามวงจร Self-Bias:** รับและตรวจสอบ $R_G > 0$ แต่ไม่นำไปคำนวณ Q-point | $R_G$ (kΩ) | ค่า $R_G$ ถูกบันทึกในสรุปอินพุต; ไม่มีผลต่อ $I_D$ และ $V_{GS}$ เพราะ $I_G \approx 0$ |

---

## 3. Non-functional Requirements (อย่างน้อย 2 ข้อ)

| ID | ข้อกำหนด |
|---|---|
| **NFR-01** | **หน่วยสอดคล้องตลอดระบบ:** ใช้หน่วย mA, kΩ, V โดยที่ $1\,\text{mA} \times 1\,\text{k}\Omega = 1\,\text{V}$ ไม่ผสมหน่วย SI กับ mA/kΩ โดยไม่แปลง และต้องแสดงหน่วยกำกับทุกค่าอินพุต/เอาต์พุตและแกนกราฟ |
| **NFR-02** | **ตรวจสอบและแจ้งเตือนอย่างปลอดภัย:** โปรแกรมต้องไม่ crash เมื่อผู้ใช้ป้อนค่าผิด และต้องไม่รายงานผลสำเร็จหรือ Q-point ที่ใช้ได้เมื่ออินพุตไม่ถูกต้อง ไม่มีรากทางกายภาพ หรือ $V_{DS}$ ไม่ผ่านเงื่อนไข Saturation |
| **NFR-03** | **ใช้งานง่ายและรวดเร็ว:** ข้อความ prompt/คำเตือนเป็นภาษาไทย ผู้ใช้กรอกตัวเลขอย่างเดียว (ไม่ต้องพิมพ์หน่วย) และโปรแกรมทำงานเสร็จและแสดงกราฟภายในไม่กี่วินาที |
| **NFR-04** | **เรียบง่ายและพอร์ตได้:** เขียนเป็นโปรแกรม Python 3.12 หลักไฟล์เดียว (`jfet_analyzer.py`) ใช้ `math` จาก standard library ในการคำนวณ และใช้ `matplotlib` เป็น dependency ภายนอกเพียงตัวเดียว รันได้ใน VS Code integrated terminal บน Windows และทำเสร็จภายในเวลา 3 ชั่วโมง |
| **NFR-05** | **ตรวจสอบย้อนกลับได้:** ผลการคำนวณต้องอธิบายเทียบกับสมการ Shockley และสมการ Self-Bias ได้ และมี Acceptance Criteria/ผลการทดสอบบันทึกใน `docs/validation.md` |

---

## 4. Acceptance Criteria (อย่างน้อย 4 กรณี)

ค่าตัวเลขยอมรับความคลาดเคลื่อน ±0.01 จากการปัดทศนิยม 2 ตำแหน่ง

| AC | Case | Input | Expected Behavior |
|---|---|---|---|
| **AC-01** | J1 — Transfer ที่ $V_{GS}=0$ | $I_{DSS}=8$ mA, $V_P=-4$ V, $V_{GS}=0$ V | $I_D = I_{DSS} = 8.00$ mA (แสดงผลเป็น mA) |
| **AC-02** | J2 — Transfer ที่ Cutoff | $I_{DSS}=8$ mA, $V_P=-4$ V, $V_{GS}=V_P=-4$ V | เข้าสู่ Cutoff: $I_D = 0.00$ mA |
| **AC-03** | J3 — Transfer ที่จุดกึ่งกลาง | $I_{DSS}=8$ mA, $V_P=-4$ V, $V_{GS}=-2$ V | $I_D = 8\left(1 - \frac{-2}{-4}\right)^2 = 2.00$ mA และค่าในโปรแกรมตรงกับสูตร |
| **AC-04** | J4 — Self-Bias ปกติ | $V_{DD}=15$ V, $R_D=2$ kΩ, $R_S=1$ kΩ, $I_{DSS}=8$ mA, $V_P=-4$ V, $R_G=1000$ kΩ | ได้ $I_{DQ}=2.00$ mA, $V_{GSQ}=-2.00$ V, $V_{DSQ}=9.00$ V, $V_{DS(sat)}=2.00$ V และสถานะ **Saturation** (ราก 8 mA ให้ $V_{GS}=-8$ V ซึ่งอยู่นอกช่วง $V_P \le V_{GS} \le 0$ จึงไม่เลือก) |
| **AC-05** | J5 — Self-Bias ที่ $V_{DD}$ ต่ำ | ใช้ค่า J4 แต่เปลี่ยน $V_{DD}=6$ V | คำนวณได้ $I_{DQ}=2.00$ mA, $V_{GSQ}=-2.00$ V, $V_{DSQ}=0.00$ V, $V_{DS(sat)}=2.00$ V ซึ่ง $V_{DS} < V_{GS} - V_P$ ต้องแสดง **WARNING ว่าไม่อยู่ใน Saturation / Model not applicable** และต้องไม่รายงานว่าเป็น Q-point ที่ใช้ได้ (ยังแสดงค่าพร้อมป้ายกำกับว่าไม่ใช่ Q-point ที่ใช้ได้และยังพล็อตกราฟ) |
| **AC-06** | J6 — ค่า Model Limit / อินพุตผิด | ตัวอย่าง: $V_P = +2$ V หรือ $V_P = 0$ V; $V_{GS}=+1$ V; $R_S \le 0$; $I_{DSS} \le 0$; $V_{DD} \le 0$; $R_D < 0$; หรือพิมพ์ข้อความที่ไม่ใช่ตัวเลข | ต้องแสดงข้อความเตือนที่เหมาะสมและไม่ใช้สมการ Shockley กับค่าที่อยู่นอกขอบเขต; ช่องอินพุต CLI ที่ผิดต้องถามซ้ำเฉพาะช่องนั้นและโปรแกรมต้องไม่ crash |
| **AC-07** | การแสดงกราฟ | รันกรณี J4 (อินพุตถูกต้องและอยู่ใน Saturation) | ต้องมีไฟล์ `jfet_transfer.png` และหน้าต่างกราฟที่แสดงเส้นโค้ง Shockley, เส้น Self-Bias Line, จุด Q-point ที่ตำแหน่ง $(V_{GSQ}, I_{DQ})$, แกนมีหน่วย V และ mA, มี legend และ grid |

---

## 5. Input / Output Contract

### 5.1 หน่วยที่ใช้ทั้งระบบ
- กระแส: **mA**
- ความต้านทาน: **kΩ**
- แรงดัน: **V**
- ใช้ความสัมพันธ์ $1\,\text{mA} \times 1\,\text{k}\Omega = 1\,\text{V}$ และไม่ผสมหน่วย SI ในสูตรโดยไม่แปลง
- อินพุตเป็นจำนวนจริงจำกัด (finite) พิมพ์ตัวเลขอย่างเดียว ไม่รองรับหน่วยต่อท้าย เช่น `10k` หรือ `2mA`

### 5.2 Input Contract

| อินพุต | ความหมาย | หน่วย | แหล่งที่มา | ขอบเขต/เงื่อนไข | นำไปใช้กับ |
|---|---|---|---|---|---|
| $R_D$ | ตัวต้านทาน Drain | kΩ | CLI (ถามทีละค่า) | จำนวนจริง, $R_D \ge 0$ | คำนวณ $V_{DS}$ |
| $R_G$ | ตัวต้านทาน Gate ลงกราวด์ | kΩ | CLI | จำนวนจริง, $R_G > 0$ | ตรวจสอบและบันทึกในสรุป; ไม่มีผลต่อ Q-point ($I_G \approx 0$) |
| $R_S$ | ตัวต้านทาน Source | kΩ | CLI | จำนวนจริง, $R_S > 0$ | $V_{GS} = -I_D R_S$, เส้น Self-Bias, $V_{DS}$ |
| $I_{DSS}$ | กระแส Drain–Source อิ่มตัวที่ $V_{GS}=0$ | mA | CLI | จำนวนจริง, $I_{DSS} > 0$ | สมการ Shockley, Self-Bias Solver, ช่วง $I_D$ ของกราฟ |
| $V_P$ | Pinch-off voltage $V_{GS(off)}$ ของ N-channel JFET | V | CLI | จำนวนจริง, $V_P < 0$ (และ $V_P \ne 0$) | สมการ Shockley, ตรวจ Saturation, ช่วงแกน $V_{GS}$ |
| $V_{DD}$ | แรงดันแหล่งจ่าย Drain | V | CLI | จำนวนจริง, $V_{DD} > 0$ | คำนวณ $V_{DS}$ และตรวจ Saturation |
| $V_{GS}$ | แรงดัน Gate–Source (สำหรับ Transfer Model: ค่าเดี่ยวหรือช่วง sweep) | V | Transfer Model (ใช้ประเมินค่าเดี่ยวและสร้างเส้นโค้ง $V_P \to 0$) | จำนวนจริง; ช่วงที่ใช้สมการ Shockley: $V_P \le V_{GS} \le 0$; ถ้า $V_{GS} \le V_P$ เป็น Cutoff ($I_D=0$); ถ้า $V_{GS}>0$ อยู่นอกขอบเขตของ Lab นี้ | คำนวณ $I_D$ ตาม Shockley |

**หมายเหตุ:** CLI หลักถามค่าพารามิเตอร์วงจร 6 ค่า ($R_D, R_G, R_S, I_{DSS}, V_P, V_{DD}$) ส่วน $V_{GS}$ เป็นอินพุตของ Transfer Model ที่ใช้ทั้งการประเมินค่าเดี่ยวสำหรับตรวจสอบ (เช่น กรณี J1–J3) และการสร้างชุดข้อมูลช่วง $V_P$ ถึง 0 สำหรับกราฟ

### 5.3 Output Contract

| เอาต์พุต | รายละเอียด | หน่วย/รูปแบบ |
|---|---|---|
| ชุดพารามิเตอร์ที่ผ่านการตรวจสอบ | ค่าอินพุตทั้ง 6 ค่าที่ผ่าน validation | kΩ, mA, V |
| ผล Transfer Model | $I_D$ ที่ค่า $V_{GS}$ ที่กำหนด หรือชุดข้อมูล $(V_{GS}, I_D)$ สำหรับกราฟ | mA (และ V สำหรับ $V_{GS}$) |
| Q-point | $I_{DQ}$, $V_{GSQ}$ | mA, V; ทศนิยม 2 ตำแหน่ง |
| Operating point | $V_{DSQ}$, $V_{DS(sat)}$ | V; ทศนิยม 2 ตำแหน่ง |
| สถานะ | อย่างน้อยหนึ่งใน: `Saturation` (Q-point ใช้ได้) / `Warning: ไม่อยู่ใน Saturation — Model not applicable` / `Warning: ไม่พบ Q-point ที่ใช้ได้` | ข้อความภาษาไทย/อังกฤษตามที่กำหนด |
| กราฟ | ไฟล์ `jfet_transfer.png` และหน้าต่างกราฟ: เส้นโค้ง Shockley, เส้น Self-Bias, จุด Q-point, แกนมีหน่วย, legend, grid | PNG + หน้าต่าง matplotlib; ป้ายกราฟภาษาอังกฤษ |
| ข้อความแจ้งเตือน | เหตุผลของค่าที่ผิด/เงื่อนไขที่ใช้ไม่ได้ | ข้อความภาษาไทยในเทอร์มินัล |

### 5.4 กรณีที่โปรแกรมต้องไม่ให้คำตอบอย่างมั่นใจ (Warning / Error)
1. **อินพุตไม่ถูกต้อง:** ไม่ใช่ตัวเลข, ว่าง, NaN/Inf, หรืออยู่นอกช่วง ($R_D<0$, $R_G \le 0$, $R_S \le 0$, $I_{DSS} \le 0$, $V_P \ge 0$, $V_{DD} \le 0$) → แจ้งเตือนและถามซ้ำเฉพาะช่องใน CLI; ไม่มีผลลัพธ์ Q-point
2. **$V_{GS} > 0$ ใน Transfer Model:** อยู่นอกขอบเขตของ Lab นี้ → แจ้งเตือน/ปฏิเสธ ไม่ใช้สมการ Shockley
3. **ไม่มีรากทางกายภาพ:** สมการ Self-Bias กับ Shockley ไม่มีรากที่ตรงกับ $0 \le I_D \le I_{DSS}$ และ $V_P \le V_{GS} \le 0$ → แจ้งเตือนว่าไม่พบ Q-point ที่ใช้ได้; ยังพล็อตกราฟเส้นโค้งและเส้น Self-Bias โดยไม่มี marker Q-point
4. **Q-point ไม่อยู่ใน Saturation:** $V_{DS} < V_{GS} - V_P$ หรือ $V_{DS} \le 0$ → แจ้งเตือน `Model not applicable`; ยังแสดงค่าที่คำนวณได้พร้อมป้ายว่า "ไม่ใช่ Q-point ที่ใช้ได้" และพล็อตกราฟ แต่ต้องไม่รายงานว่าผ่าน Saturation

---

## 6. Out-of-Scope

- วงจรไบแอสแบบอื่น เช่น Voltage-Divider Bias, Fixed-Bias, Source-Bias แบบอื่น
- P-channel JFET (Lab นี้ศึกษาเฉพาะ N-channel JFET)
- Output Characteristic ($I_D$ เทียบ $V_{DS}$), AC analysis, Small-signal model, Frequency response
- ผลกระทบที่ไม่ใช่อุดมคติ เช่น Channel-length modulation, Gate leakage, Breakdown, อุณหภูมิ
- Web application, Flask, GUI, ngspice, Playwright MCP, MOSFET
- การรองรับหน่วยต่อท้ายอินพุต (เช่น `10k`, `2mA`) หรือการแปลงหน่วย SI อัตโนมัติ
- การบันทึกผลหลายกรณีลงฐานข้อมูลหรือส่งออก CSV (ไม่จำเป็นสำหรับ PoC ในคาบนี้)

---

## 7. Architecture / Data Flow Diagram (Step 4)

### 7.1 Data Flow Diagram

```mermaid
flowchart TD
    IN["User Inputs (CLI)<br/>RD, RG, RS (kΩ)<br/>IDSS (mA), VP (V), VDD (V)"] --> VAL["Validate Inputs<br/>numeric / finite / range checks<br/>invalid → Thai warning + re-prompt same field"]
    VAL -->|valid| TM["Transfer Model<br/>ID = IDSS (1 - VGS/VP)^2<br/>VP ≤ VGS ≤ 0; cutoff if VGS ≤ VP"]
    VAL -->|valid| SB["Self-Bias Solver<br/>VGS = -ID·RS<br/>solve quadratic, select physical root"]
    TM --> PLOT["Plot Transfer Characteristics<br/>Shockley curve + Self-Bias line + Q marker"]
    SB --> REG["Operating Region Check<br/>VDS = VDD - ID(RD+RS)<br/>VDS(sat) = VGS - VP"]
    SB --> PLOT
    REG -->|saturation OK| RES["Results<br/>VGS, ID, VDS, VDS(sat), Status<br/>2 decimal places + units"]
    REG -->|VDS < VGS - VP| WARN["Warning: Model not applicable<br/>not a valid Q-point<br/>values labelled, still plotted"]
    WARN --> RES
    RES --> OUT["Save jfet_transfer.png<br/>+ show plot window"]
    PLOT --> OUT
```

**สรุปเส้นทางข้อมูล:** `Input → Validate → Transfer Model / Self-Bias Solver → Operating Region Check → Results + Plot + Warning` โดยฟังก์ชันทั้งหมดอยู่ในไฟล์ `jfet_analyzer.py` และใช้ `matplotlib` เฉพาะขั้นพล็อต

### 7.2 หน้าที่ของแต่ละโมดูล/ฟังก์ชัน

| โมดูล/ฟังก์ชัน | Input | Output | หน้าที่ |
|---|---|---|---|
| `main()` | — | — | ควบคุมลำดับการทำงาน: รับอินพุต → ตรวจสอบ → คำนวณ Transfer/Self-Bias → ตรวจ Region → แสดงผลและพล็อต |
| `read_validated_inputs()` | ข้อความจากผู้ใช้ทาง CLI ทีละช่อง | ค่าพารามิเตอร์ที่ผ่านการตรวจสอบ (float) | ถามค่าตามลำดับ; เรียก validation; ถ้าผิดแสดงข้อความเตือนภาษาไทยและถามซ้ำเฉพาะช่องนั้น |
| `validate_parameter()` | ชื่อพารามิเตอร์, ข้อความตัวเลข | ค่าตัวเลข หรือข้อความ error | ตรวจว่าเป็นจำนวนจริงจำกัดและอยู่ในเงื่อนไข: $R_D \ge 0$, $R_G > 0$, $R_S > 0$, $I_{DSS} > 0$, $V_P < 0$, $V_{DD} > 0$ |
| `transfer_current()` | `idss_ma`, `vp_v`, `vgs_v` | `id_ma` (mA) หรือ error | คำนวณ $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$ ในช่วง $V_P \le V_{GS} \le 0$; ถ้า $V_{GS} \le V_P$ คืน 0 (Cutoff); ถ้า $V_{GS} > 0$ แจ้งนอกขอบเขต |
| `generate_transfer_curve()` | `idss_ma`, `vp_v`, จำนวนจุด (ค่าเริ่มต้น ~200) | ชุดข้อมูล $(V_{GS}, I_D)$ | สร้างจุดข้อมูล $V_{GS}$ ตั้งแต่ $V_P$ ถึง 0 สำหรับวาดเส้นโค้ง Shockley |
| `solve_self_bias()` | `idss_ma`, `vp_v`, `rs_kohm` | `idq_ma`, `vgsq_v`, สถานะพบ/ไม่พบราก | สร้างสมการกำลังสองจาก $V_{GS} = -I_D R_S$ และสมการ Shockley; เลือกรากที่ $0 \le I_D \le I_{DSS}$ และ $V_P \le V_{GS} \le 0$; ถ้าไม่มีให้แจ้งเตือน |
| `check_region()` | `vdd_v`, `rd_kohm`, `rs_kohm`, `idq_ma`, `vgsq_v`, `vp_v` | `vds_v`, `vds_sat_v`, สถานะ Saturation / Warning | คำนวณ $V_{DS} = V_{DD} - I_D(R_D+R_S)$ และ $V_{DS(sat)} = V_{GS} - V_P$; ตรวจ $V_{DS} \ge V_{DS(sat)}$ และ $V_{DS} > 0$; ถ้าไม่ผ่านคืน Warning `Model not applicable` |
| `plot_transfer()` | `idss_ma`, `vp_v`, `rs_kohm`, ข้อมูลเส้นโค้ง, Q-point, สถานะ | ไฟล์ `jfet_transfer.png` + หน้าต่างกราฟ | วาดเส้นโค้ง Shockley, เส้น Self-Bias $I_D = -V_{GS}/R_S$, marker Q-point, แกนมีหน่วย V/mA, legend, grid; บันทึก PNG และแสดงกราฟ (ป้ายภาษาอังกฤษ) |
| `format_and_print_results()` | พารามิเตอร์อินพุต, ผล Q-point, ผล Region, คำเตือน | ข้อความสรุปในเทอร์มินัล | แสดงสรุปอินพุต, $V_{GS}$, $I_D$, $V_{DS}$, $V_{DS(sat)}$, สถานะ และคำเตือน (ทศนิยม 2 ตำแหน่ง) |

### 7.3 Design reviewed and approved by me

**Design reviewed and approved by me** — 2026-12-15

เหตุผลที่เลือกโครงสร้างนี้: แยก Input Validation, Transfer Model, Self-Bias Solver, Operating Region Check และ Plot/Results ออกจากกัน เพราะแต่ละส่วนตรงกับสมการ/เงื่อนไขทางวิศวกรรมที่ตรวจสอบได้ชัดเจน ทำให้ทดสอบ Transfer Model (กรณี J1–J3) แยกจาก Self-Bias Solver (กรณี J4–J5) ได้ และยังคงเป็นโปรแกรมไฟล์เดียวที่รันง่ายในเวลา 3 ชั่วโมง

---

## 8. Decision Log (สรุปจากขั้น Brainstorming)

| หัวข้อ | การตัดสินใจ | เหตุผล |
|---|---|---|
| รูปแบบการนำเสนอ | Python CLI + กราฟ matplotlib | รับอินพุต/ตรวจสอบ/แจ้งเตือนได้ตรงไปตรงมา และทำเสร็จได้ในเวลา 3 ชั่วโมง |
| หน่วยและการรับอินพุต | หน่วยตายตัว mA, kΩ, V; พิมพ์ตัวเลขอย่างเดียว; ค่าผิดถามซ้ำเฉพาะช่อง | ลดความซับซ้อนของ parser และลดความผิดพลาดเรื่องหน่วย |
| Q-point ไม่อยู่ใน Saturation / ไม่มีราก | แจ้งเตือน, แสดงค่าพร้อมป้ายว่าไม่ใช่ Q-point ที่ใช้ได้ (ถ้ามีค่า), ยังพล็อตกราฟ | ผู้ใช้เห็นสาเหตุและเห็นกราฟประกอบ ไม่ทำให้เข้าใจผิดว่าเป็นผลที่ใช้ได้ |
| การแสดงผล | แสดง $V_{GS}, I_D, V_{DS}, V_{DS(sat)}$ และสถานะ; ทศนิยม 2 ตำแหน่ง | ตรวจสอบกับสมการและ Operating Region ได้ครบ |
| กราฟ | ป้ายภาษาอังกฤษ; บันทึก `jfet_transfer.png` และแสดงหน้าต่างกราฟ | เลี่ยงปัญหา Thai font ใน matplotlib และมีไฟล์ภาพสำหรับส่งงาน |
| $R_G$ | รับและตรวจสอบ $R_G > 0$ แต่ไม่ใช้คำนวณ Q-point | กระแสเกต $\approx 0$ จึงไม่มีผลต่อ $V_{GS}$ และ $I_D$ |

---

## 9. เอกสารที่เกี่ยวข้องและขั้นตอนถัดไป

- รีวิวและบันทึกการตัดสินใจจากขั้น Brainstorming: `docs/ideas.md`
- เอกสารออกแบบเชิงเทคนิคฉบับเต็ม: `docs/superpowers/specs/2026-12-15-jfet-analyzer-design.md`
- **ขั้นตอนถัดไป (Step 5–6):** เขียนแผนงานและสร้าง `jfet_analyzer.py` ตาม Architecture Diagram นี้ โดยเริ่มจาก Transfer Model ก่อน แล้วเพิ่ม Self-Bias Solver และตรวจ Operating Region

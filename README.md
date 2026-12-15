# JFET Analyzer

**ENG29 2121 · Computer Programming for Electrical Engineers**  
**Lab 05 — Individual JFET Project**

## Overview

Python CLI tool for analyzing N-channel JFET Self-Bias circuits. Computes the Transfer Characteristic (Shockley equation) and solves for the Self-Bias Q-point, including Operating Region checks.

## Features

- **Input Validation** — Validates all 6 circuit parameters ($R_D, R_G, R_S, I_{DSS}, V_P, V_{DD}$) in Thai language prompts
- **Transfer Model** — Computes $I_D = I_{DSS}\left(1 - V_{GS}/V_P\right)^2$ for $V_P \le V_{GS} \le 0$
- **Self-Bias Solver** — Solves quadratic from $V_{GS} = -I_D R_S$ combined with Shockley equation; selects physically valid root
- **Operating Region Check** — Computes $V_{DS}$ and checks $V_{DS} \ge V_{GS} - V_P$ (Saturation condition)
- **Transfer Characteristic Plot** — Generates `jfet_transfer.png` with the Shockley curve, Q-point marker, and dashed guide lines in a clean textbook style
- **Unit Consistency** — Uses mA, kΩ, V throughout with $1\,\text{mA} \times 1\,\text{k}\Omega = 1\,\text{V}$

## Installation

```powershell
# Clone or download this repository
git clone <repository-url>
cd jfet-analyzer

# Install matplotlib (required for plotting)
python -m pip install matplotlib
```

## Usage

Run the CLI in the integrated terminal:

```powershell
python jfet_analyzer.py
```

You will be prompted for the 6 parameters one at a time (values only, no units needed):

```
R_D (kΩ): 2
R_G (kΩ): 1000
R_S (kΩ): 1
I_DSS (mA): 8
V_P (V): -4
V_DD (V): 15
```

### Example Output

```
=== สรุปอินพุต ===
R_D = 2.00 kΩ, R_G = 1000.00 kΩ, R_S = 1.00 kΩ
I_DSS = 8.00 mA, V_P = -4.00 V, V_DD = 15.00 V

=== ผลการวิเคราะห์ ===
VGS = -2.00 V
ID = 2.00 mA
VDS = 9.00 V
VDS(sat) = 2.00 V
สถานะ: Saturation
```

A plot window will open showing the Shockley transfer curve with the Q-point and dashed guide lines. The figure is also saved as `jfet_transfer.png`.

## Verification

Six test cases (J1–J6) have been verified:

| Case | Description | Result |
|------|-------------|--------|
| J1 | Transfer at $V_{GS} = 0$ → $I_D = I_{DSS}$ | PASS |
| J2 | Cutoff ($V_{GS} = V_P$) → $I_D = 0$ | PASS |
| J3 | Transfer at $V_{GS} = -2$ V → $I_D = 2.00$ mA | PASS |
| J4 | Self-Bias Q-point, Saturation | PASS |
| J5 | Low $V_{DD}$ → Warning (Model not applicable) | PASS |
| J6 | Invalid input → Validation error | PASS |

See `docs/validation.md` for detailed input/expected/observed tables.

## Output Files

- `jfet_transfer.png` — Plot of Transfer Characteristic with Q-point
- `docs/ideas.md` — Brainstorming + AI Review
- `docs/design.md` — Requirements, Architecture, Design decisions
- `docs/validation.md` — Verification results with 6 test cases
# Lab 05 — Verification Results (Validation Document)

**Course:** ENG29 2121 · Computer Programming for Electrical Engineers  
**Date:** 2026-12-15  
**Project:** JFET Self-Bias Analyzer  

Verified by: Student (Individual)  
**Minimum 4 cases required:** ✓ 6 cases documented below  

---

## Verification Cases

| Case | Input (Parameter Values) | Expected Behavior | Observed Result | PASS / FAIL |
|------|--------------------------|-------------------|-----------------|-------------|
| **J1** | $I_{DSS} = 8$ mA, $V_P = -4$ V, $V_{GS} = 0$ V | $I_D = I_{DSS} = 8.00$ mA (at $V_{GS}=0$, Shocksley gives full current) | $I_D = 8.00$ mA | PASS |
| **J2** | $I_{DSS} = 8$ mA, $V_P = -4$ V, $V_{GS} = V_P = -4$ V | Cutoff: $I_D \approx 0.00$ mA ( $V_{GS} \le V_P$ ) | $I_D = 0.00$ mA | PASS |
| **J3** | $I_{DSS} = 8$ mA, $V_P = -4$ V, $V_{GS} = -2$ V | $I_D = 8\left(1 - \frac{-2}{-4}\right)^2 = 2.00$ mA | $I_D = 2.00$ mA | PASS |
| **J4** | $V_{DD} = 15$ V, $R_D = 2$ kΩ, $R_S = 1$ kΩ, $I_{DSS} = 8$ mA, $V_P = -4$ V, $R_G = 1000$ kΩ | $I_{DQ} = 2.00$ mA, $V_{GSQ} = -2.00$ V, $V_{DSQ} = 9.00$ V, $V_{DS(sat)} = 2.00$ V, **Saturation** | $I_{DQ} = 2.00$ mA, $V_{GSQ} = -2.00$ V, $V_{DSQ} = 9.00$ V, $V_{DS(sat)} = 2.00$ V, **Saturation** | PASS |
| **J5** | Same as J4 but $V_{DD} = 6$ V | $V_{DS} < V_{GS} - V_P$ → **WARNING**: Model not applicable (not in Saturation). Do not report valid Q-point. | $V_{DS} = 0.00$ V, **Warning: Model not applicable**, status: not valid Q-point | PASS |
| **J6** | Invalid input: $V_P = +2$ V (positive, not < 0) | Validation error: $V_P$ ต้องน้อยกว่า 0 V สำหรับ N-channel JFET; program re-prompts, does not crash | ValueError raised, prompted to re-enter $V_P$ | PASS |

---

## Reference Calculations

### J1 — Transfer at $V_{GS} = 0$
$$I_D = I_{DSS}\left(1 - \frac{0}{-4}\right)^2 = 8 \times 1 = 8.00\text{ mA}$$

### J2 — Cutoff ($V_{GS} = V_P = -4$ V)
$$V_{GS} \le V_P \Rightarrow I_D = 0.00\text{ mA}$$

### J3 — Transfer at $V_{GS} = -2$ V
$$I_D = 8\left(1 - \frac{-2}{-4}\right)^2 = 8\left(1 - 0.5\right)^2 = 8 \times 0.25 = 2.00\text{ mA}$$

### J4 — Self-Bias Q-Point
- Solve: $V_{GS} = -I_D R_S$ and $I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$
- With $I_{DSS}=8$, $V_P=-4$, $R_S=1$:
  - Quadratic: $a = idss \cdot (rs/|vp|)^2 = 8 \cdot (1/4) = 2$, $b = -(1 + 2 \cdot 8 \cdot 1) = -17$, $c = 8$
  - Roots: $I_D \approx 2.0$ mA (physical) and $I_D \approx 2.0$ mA (extraneous)
  - $V_{GSQ} = -I_{DQ} R_S = -2.00$ V
  - $V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S) = 15 - 2(2 + 1) = 15 - 6 = 9.00$ V
  - $V_{DS(sat)} = V_{GS} - V_P = -2 - (-4) = 2.00$ V
  - Check: $V_{DS} = 9.00 \ge V_{DS(sat)} = 2.00$ → **Saturation** ✓

### J5 — Low $V_{DD}$ Warning
- Same Q-point: $I_{DQ} = 2.00$ mA, $V_{GSQ} = -2.00$ V
- $V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S) = 6 - 2(2 + 1) = 6 - 6 = 0.00$ V
- $V_{DS(sat)} = 2.00$ V (unchanged)
- Check: $V_{DS} = 0.00 < V_{DS(sat)} = 2.00$ → **Warning: Model not applicable** ✓
- Also $V_{DS} = 0$ is not $> 0$, so the condition $V_{DS} > 0$ fails too.

### J6 — Input Validation
- $V_P = +2$ V fails the rule $V_P < 0$ for N-channel JFET
- `validate_parameter("VP", "2")` raises `ValueError`
- CLI re-prompts for $V_P$ until a valid (negative) value is entered
- Program does not crash

---

## Summary

- **6/6 cases** passed verification.
- Transfer Model (J1–J3) verified against Shockley equation with ±0.01 mA tolerance.
- Self-Bias Solver (J4–J5) verified: Q-point found correctly, Warning shown when $V_{DS} < V_{GS} - V_P$.
- Input validation (J6) confirmed: invalid values are rejected and re-prompted; no crash.
- All outputs use correct units (mA, kΩ, V) with 2 decimal places where specified.
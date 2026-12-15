"""N-channel JFET Self-Bias Analyzer (CLI + matplotlib).

Units: resistance in kOhm, current in mA, voltage in V.
"""

import math

_VALIDATION_RULES = {
    "RD": ("R_D", "kΩ", lambda v: v >= 0, "ต้องมากกว่าหรือเท่ากับ 0 kΩ"),
    "RG": ("R_G", "kΩ", lambda v: v > 0, "ต้องมากกว่า 0 kΩ"),
    "RS": ("R_S", "kΩ", lambda v: v > 0, "ต้องมากกว่า 0 kΩ"),
    "IDSS": ("I_DSS", "mA", lambda v: v > 0, "ต้องมากกว่า 0 mA"),
    "VP": ("V_P", "V", lambda v: v < 0, "ต้องน้อยกว่า 0 V"),
    "VDD": ("V_DD", "V", lambda v: v > 0, "ต้องมากกว่า 0 V"),
}


def validate_parameter(name, raw):
    """Validate one raw CLI parameter and return its float value."""
    if name not in _VALIDATION_RULES:
        raise ValueError(f"ไม่รู้จักพารามิเตอร์: {name}")

    label, unit, check, condition_text = _VALIDATION_RULES[name]
    text = "" if raw is None else str(raw).strip()

    if text == "":
        raise ValueError(f"กรุณากรอกค่า {label} ({unit}) เป็นตัวเลข")

    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"ค่า {label} ต้องเป็นตัวเลข ({text!r} ใช้ไม่ได้)")

    if not math.isfinite(value):
        raise ValueError(f"ค่า {label} ต้องเป็นจำนวนจริงจำกัด")

    if not check(value):
        raise ValueError(f"ค่า {label} {condition_text} (ได้รับ {value:g} {unit})")

    return value


def transfer_current(idss_ma, vp_v, vgs_v):
    """Return drain current ID (mA) from Shockley's equation for VP <= VGS <= 0."""
    if not (math.isfinite(idss_ma) and math.isfinite(vp_v) and math.isfinite(vgs_v)):
        raise ValueError("ค่าพารามิเตอร์ต้องเป็นจำนวนจริงจำกัด")
    if idss_ma <= 0:
        raise ValueError("I_DSS ต้องมากกว่า 0 mA")
    if vp_v >= 0:
        raise ValueError("V_P ต้องน้อยกว่า 0 V สำหรับ N-channel JFET")
    if vgs_v > 0:
        raise ValueError("V_GS > 0 อยู่นอกขอบเขตของ Lab นี้ (ต้องมี V_P <= V_GS <= 0)")
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def generate_transfer_curve(idss_ma, vp_v, num_points=200):
    """Return (vgs_list, id_list) sampled uniformly from VP to 0 V."""
    if num_points < 2:
        raise ValueError("จำนวนจุดสำหรับกราฟต้องมีอย่างน้อย 2 จุด")
    vgs_list = [
        vp_v + (0.0 - vp_v) * index / (num_points - 1)
        for index in range(num_points)
    ]
    vgs_list[-1] = 0.0
    id_list = [transfer_current(idss_ma, vp_v, vgs) for vgs in vgs_list]
    return vgs_list, id_list

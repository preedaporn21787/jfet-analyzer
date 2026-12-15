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


def solve_self_bias(idss_ma, vp_v, rs_kohm):
    """Solve Shockley + VGS = -ID*RS and return the physical Q-point."""
    if not all(math.isfinite(value) for value in (idss_ma, vp_v, rs_kohm)):
        raise ValueError("ค่าพารามิเตอร์ต้องเป็นจำนวนจริงจำกัด")
    if idss_ma <= 0 or vp_v >= 0 or rs_kohm <= 0:
        raise ValueError("ต้องมี I_DSS > 0, V_P < 0 และ R_S > 0")

    ratio = rs_kohm / abs(vp_v)
    a = idss_ma * ratio ** 2
    b = -(1.0 + 2.0 * idss_ma * ratio)
    c = idss_ma
    discriminant = b * b - 4.0 * a * c
    if discriminant < 0:
        return {"found": False, "id_ma": None, "vgs_v": None}

    sqrt_disc = math.sqrt(discriminant)
    roots = [(-b - sqrt_disc) / (2.0 * a), (-b + sqrt_disc) / (2.0 * a)]
    tolerance = 1e-9
    for id_ma in sorted(roots):
        vgs_v = -id_ma * rs_kohm
        if (-tolerance <= id_ma <= idss_ma + tolerance
                and vp_v - tolerance <= vgs_v <= tolerance):
            id_clean = min(max(id_ma, 0.0), idss_ma)
            return {"found": True, "id_ma": id_clean, "vgs_v": -id_clean * rs_kohm}

    return {"found": False, "id_ma": None, "vgs_v": None}


def check_region(vdd_v, rd_kohm, rs_kohm, id_ma, vgs_v, vp_v):
    """Compute VDS and check whether the Q-point is in saturation."""
    vds_v = vdd_v - id_ma * (rd_kohm + rs_kohm)
    vds_sat_v = vgs_v - vp_v
    is_saturation = (vds_v >= vds_sat_v) and (vds_v > 0)
    status = (
        "Saturation"
        if is_saturation
        else "Warning: Model not applicable (not in saturation)"
    )
    return {
        "vds_v": vds_v,
        "vds_sat_v": vds_sat_v,
        "is_saturation": is_saturation,
        "status": status,
    }


_INPUT_ORDER = [
    ("RD", "R_D", "kΩ"),
    ("RG", "R_G", "kΩ"),
    ("RS", "R_S", "kΩ"),
    ("IDSS", "I_DSS", "mA"),
    ("VP", "V_P", "V"),
    ("VDD", "V_DD", "V"),
]


def read_validated_inputs(input_func=input):
    """Prompt for the six circuit parameters, re-asking only invalid fields."""
    values = {}
    for name, label, unit in _INPUT_ORDER:
        while True:
            raw = input_func(f"{label} ({unit}): ")
            try:
                values[name] = validate_parameter(name, raw)
                break
            except ValueError as exc:
                print(f"คำเตือน: {exc} กรุณากรอกใหม่")
    return values


def format_results(inputs, q_point, region):
    """Format the CLI summary and results as a Thai text block."""
    lines = [
        "",
        "=== สรุปอินพุต ===",
        (
            f"R_D = {inputs['RD']:.2f} kΩ, R_G = {inputs['RG']:.2f} kΩ, "
            f"R_S = {inputs['RS']:.2f} kΩ"
        ),
        (
            f"I_DSS = {inputs['IDSS']:.2f} mA, V_P = {inputs['VP']:.2f} V, "
            f"V_DD = {inputs['VDD']:.2f} V"
        ),
        "",
        "=== ผลการวิเคราะห์ ===",
    ]

    if not q_point or not q_point.get("found"):
        lines.append(
            "Warning: ไม่พบ Q-point ที่ใช้ได้ "
            "(ไม่มีรากที่อยู่ในช่วง V_P <= V_GS <= 0)"
        )
        return "\n".join(lines)

    lines.append(f"VGS = {q_point['vgs_v']:.2f} V")
    lines.append(f"ID = {q_point['id_ma']:.2f} mA")

    if region is None:
        lines.append("สถานะ: ไม่ได้ตรวจ Operating Region")
        return "\n".join(lines)

    lines.append(f"VDS = {region['vds_v']:.2f} V")
    lines.append(f"VDS(sat) = {region['vds_sat_v']:.2f} V")
    lines.append(f"สถานะ: {region['status']}")
    if not region["is_saturation"]:
        lines.append(
            "Warning: Model not applicable — ค่าที่คำนวณได้ไม่ใช่ Q-point ที่ใช้ได้ "
            "(VDS < VGS - VP หรือ VDS <= 0)"
        )
    return "\n".join(lines)


def plot_transfer(
    idss_ma,
    vp_v,
    rs_kohm,
    q_point=None,
    region=None,
    out_path="jfet_transfer.png",
    show=True,
    show_self_bias=True,
):
    """Plot the Shockley curve, optional self-bias line, and Q-point; save as PNG."""
    import matplotlib.pyplot as plt

    vgs_curve, id_curve = generate_transfer_curve(idss_ma, vp_v)
    fig, ax = plt.subplots(figsize=(8, 5))

    ax.plot(
        vgs_curve,
        id_curve,
        label="Shockley: ID = IDSS(1 - VGS/VP)^2",
        color="#07766e",
        linewidth=2.5,
    )

    if show_self_bias:
        vgs_line = [vp_v, 0.0]
        id_line = [-vgs / rs_kohm for vgs in vgs_line]
        ax.plot(
            vgs_line,
            id_line,
            label="Self-Bias Line: ID = -VGS/RS",
            color="#a65a2c",
            linewidth=2,
        )

    span = abs(vp_v)
    ax.set_xlim(vp_v - 0.05 * span, 0.05 * span)
    ax.set_ylim(0.0, idss_ma * 1.1)

    if q_point and q_point.get("found"):
        q_vgs = q_point["vgs_v"]
        q_id = q_point["id_ma"]
        valid_point = region is None or region.get("is_saturation", False)
        marker = "o" if valid_point else "X"
        color = "#a65a2c" if valid_point else "#4b5a68"
        marker_label = (
            f"Q-point ({q_vgs:.2f} V, {q_id:.2f} mA)"
            if valid_point
            else f"Not a valid Q-point ({q_vgs:.2f} V, {q_id:.2f} mA)"
        )
        ax.scatter(
            [q_vgs],
            [q_id],
            color=color,
            marker=marker,
            s=90,
            zorder=5,
            label=marker_label,
        )
        ax.annotate(
            "Q" if valid_point else "Not a valid Q-point",
            xy=(q_vgs, q_id),
            xytext=(8, 8),
            textcoords="offset points",
            color=color,
            fontweight="bold",
        )

    if q_point is None or not q_point.get("found"):
        ax.text(
            0.02,
            0.95,
            "Warning: No valid Q-point in VP <= VGS <= 0",
            transform=ax.transAxes,
            color="#4b5a68",
            va="top",
            fontweight="bold",
        )
    elif region is not None and not region.get("is_saturation", False):
        ax.text(
            0.02,
            0.95,
            "Warning: Model not applicable\n(not a valid Q-point)",
            transform=ax.transAxes,
            color="#4b5a68",
            va="top",
            fontweight="bold",
        )

    ax.set_title("N-Channel JFET Self-Bias Transfer Characteristic")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    if show:
        plt.show()
    plt.close(fig)
    return out_path


def main(input_func=input, show_plot=True):
    """Run the full CLI pipeline: inputs -> solver -> region -> output -> plot."""
    values = read_validated_inputs(input_func)
    q_point = solve_self_bias(values["IDSS"], values["VP"], values["RS"])
    region = None
    if q_point["found"]:
        region = check_region(
            values["VDD"],
            values["RD"],
            values["RS"],
            q_point["id_ma"],
            q_point["vgs_v"],
            values["VP"],
        )
    print(format_results(values, q_point, region))
    plot_transfer(
        values["IDSS"],
        values["VP"],
        values["RS"],
        q_point,
        region,
        show=show_plot,
    )


if __name__ == "__main__":
    main()

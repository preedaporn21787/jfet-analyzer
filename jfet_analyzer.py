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
):
    """Plot the Shockley transfer curve and Q-point in textbook style.

    The figure shows only the Shockley model curve, the Q-point, dashed
    guide lines, and arrow axes. The self-bias line and red warning overlays
    are intentionally omitted to match the reference transfer diagram.
    """
    import matplotlib.pyplot as plt

    curve_color = "#07766e"
    axis_color = "#4b5a68"
    guide_color = "#7fa8a4"
    q_color = "#a65a2c"

    vgs_curve, id_curve = generate_transfer_curve(idss_ma, vp_v)
    fig, ax = plt.subplots(figsize=(7.0, 5.4))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    span = abs(vp_v)
    ax.set_xlim(vp_v, 0.10 * span)
    ax.set_ylim(0.0, idss_ma * 1.12)

    # Draw the axes as arrows, textbook style.
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    arrow = {
        "arrowstyle": "-|>",
        "color": axis_color,
        "lw": 1.6,
        "shrinkA": 0,
        "shrinkB": 0,
        "mutation_scale": 16,
    }
    ax.annotate(
        "",
        xy=(1.02, 0.0),
        xycoords="axes fraction",
        xytext=(0.0, 0.0),
        arrowprops=arrow,
        annotation_clip=False,
    )
    ax.annotate(
        "",
        xy=(0.0, 1.02),
        xycoords="axes fraction",
        xytext=(0.0, 0.0),
        arrowprops=arrow,
        annotation_clip=False,
    )

    # Shockley transfer curve only.
    ax.plot(
        vgs_curve,
        id_curve,
        color=curve_color,
        linewidth=2.8,
        solid_capstyle="round",
        zorder=3,
    )

    # Q-point with dashed guides back to both axes.
    if q_point and q_point.get("found"):
        q_vgs = q_point["vgs_v"]
        q_id = q_point["id_ma"]
        dash = (0, (4, 3))
        ax.plot(
            [vp_v, q_vgs],
            [q_id, q_id],
            color=guide_color,
            linewidth=1.0,
            linestyle=dash,
            zorder=2,
        )
        ax.plot(
            [q_vgs, q_vgs],
            [0.0, q_id],
            color=guide_color,
            linewidth=1.0,
            linestyle=dash,
            zorder=2,
        )
        ax.scatter(
            [q_vgs],
            [q_id],
            color=q_color,
            s=70,
            edgecolors="none",
            zorder=5,
        )
        ax.annotate(
            "Q",
            xy=(q_vgs, q_id),
            xytext=(12, 13),
            textcoords="offset points",
            color=q_color,
            fontsize=14,
            fontweight="bold",
            fontstyle="italic",
        )

    # Curve label.
    ax.text(
        0.55,
        0.76,
        "Shockley model",
        transform=ax.transAxes,
        color=curve_color,
        fontsize=12.5,
        ha="left",
        va="center",
    )

    # Axis labels and reference ticks.
    ax.text(
        -0.015,
        1.07,
        r"$\mathbf{I}_{\mathbf{D}}$",
        transform=ax.transAxes,
        color=axis_color,
        fontsize=15,
        ha="right",
        va="bottom",
    )
    ax.text(
        -0.015,
        0.965,
        r"$I_{DSS}$",
        transform=ax.transAxes,
        color=axis_color,
        fontsize=11,
        ha="right",
        va="center",
    )
    ax.annotate(
        r"$V_P$",
        xy=(vp_v, 0.0),
        xytext=(0, -9),
        textcoords="offset points",
        color=axis_color,
        fontsize=12,
        ha="center",
        va="top",
        annotation_clip=False,
    )
    ax.annotate(
        "0 V",
        xy=(0.0, 0.0),
        xytext=(0, -9),
        textcoords="offset points",
        color=axis_color,
        fontsize=11,
        ha="center",
        va="top",
        annotation_clip=False,
    )
    ax.text(
        1.01,
        -0.10,
        r"$\mathbf{V}_{\mathbf{GS}}$",
        transform=ax.transAxes,
        color=axis_color,
        fontsize=15,
        ha="right",
        va="top",
    )

    fig.tight_layout()
    fig.savefig(
        out_path,
        dpi=150,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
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

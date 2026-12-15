"""Generate a transfer plot showing only the Shockley curve.

The J4/J5 images are intentionally left untouched; this script writes a
separate file, ``jfet_transfer_shockley.png``, without the self-bias line.
"""

import matplotlib

matplotlib.use("Agg")

from jfet_analyzer import solve_self_bias, check_region, plot_transfer


def main():
    idss_ma = 8.0
    vp_v = -4.0
    rs_kohm = 1.0
    rd_kohm = 2.0
    vdd_v = 15.0

    q_point = solve_self_bias(idss_ma, vp_v, rs_kohm)
    region = None
    if q_point["found"]:
        region = check_region(
            vdd_v,
            rd_kohm,
            rs_kohm,
            q_point["id_ma"],
            q_point["vgs_v"],
            vp_v,
        )
        print(
            f"Q-point: VGS = {q_point['vgs_v']:.2f} V, "
            f"ID = {q_point['id_ma']:.2f} mA"
        )

    out_path = plot_transfer(
        idss_ma,
        vp_v,
        rs_kohm,
        q_point,
        region,
        out_path="jfet_transfer_shockley.png",
        show=False,
        show_self_bias=False,
    )
    print(f"Plot saved to: {out_path}")


if __name__ == "__main__":
    main()

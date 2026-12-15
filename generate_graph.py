import matplotlib
matplotlib.use('Agg')

import sys
import os

# Set up Python to handle UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from jfet_analyzer import (
    solve_self_bias, check_region, plot_transfer
)

# J4 case: valid self-bias with saturation
print("=== J4: Self-Bias Q-point (Saturation) ===")
q = solve_self_bias(8, -4, 1)
print(f"Q-point found: {q['found']}")
if q['found']:
    print(f"I_D = {q['id_ma']:.2f} mA")
    print(f"V_GS = {q['vgs_v']:.2f} V")

r = check_region(15, 2, 1, q['id_ma'], q['vgs_v'], -4)
print(f"V_DS = {r['vds_v']:.2f} V")
print(f"V_DS(sat) = {r['vds_sat_v']:.2f} V")
print(f"Status: {r['status']}")
print(f"Is Saturation: {r['is_saturation']}")

# Generate the transfer plot for J4
print("\n=== Generating Transfer Plot for J4 ===")
out_path = plot_transfer(8, -4, 1, q, r, show=False, out_path="jfet_transfer_J4.png")
print(f"Plot saved to: {out_path}")

if os.path.exists(out_path):
    size = os.path.getsize(out_path)
    print(f"File size: {size} bytes")
else:
    print("ERROR: Plot file not created!")

# J5 case: low VDD (not in saturation)
print("\n=== J5: Low VDD (Not in Saturation) ===")
q2 = solve_self_bias(8, -4, 1)
r2 = check_region(6, 2, 1, q2['id_ma'], q2['vgs_v'], -4)
print(f"V_DS = {r2['vds_v']:.2f} V")
print(f"V_DS(sat) = {r2['vds_sat_v']:.2f} V")
print(f"Status: {r2['status']}")
print(f"Is Saturation: {r2['is_saturation']}")

# Generate the transfer plot for J5
print("\n=== Generating Transfer Plot for J5 ===")
out_path2 = plot_transfer(8, -4, 1, q2, r2, show=False, out_path="jfet_transfer_J5.png")
print(f"Plot saved to: {out_path2}")

if os.path.exists(out_path2):
    size2 = os.path.getsize(out_path2)
    print(f"File size: {size2} bytes")
else:
    print("ERROR: Plot file not created!")

print("\n=== Done ===")

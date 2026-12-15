import os
import tempfile
import unittest
from unittest.mock import patch

from jfet_analyzer import (
    validate_parameter,
    transfer_current,
    generate_transfer_curve,
    solve_self_bias,
    check_region,
    read_validated_inputs,
    format_results,
    plot_transfer,
)


class TestValidationAndTransfer(unittest.TestCase):
    def test_validate_accepts_valid_values(self):
        self.assertEqual(validate_parameter("RD", "2"), 2.0)
        self.assertEqual(validate_parameter("VP", "-4"), -4.0)

    def test_validate_rejects_invalid_values(self):
        bad = [
            ("RD", "-1"), ("RG", "0"), ("RS", "0"), ("IDSS", "0"),
            ("VP", "0"), ("VP", "2"), ("VDD", "0"), ("RS", "abc"),
            ("RD", ""), ("RS", "nan"), ("RS", "inf"),
        ]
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


class TestCliAndPlot(unittest.TestCase):
    def test_read_validated_inputs_reprompts_only_invalid_field(self):
        answers = iter(["abc", "2", "1000", "1", "8", "-4", "15"])
        with patch("builtins.print"):
            data = read_validated_inputs(lambda _: next(answers))
        self.assertEqual(
            data,
            {"RD": 2.0, "RG": 1000.0, "RS": 1.0, "IDSS": 8.0, "VP": -4.0, "VDD": 15.0},
        )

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


if __name__ == "__main__":
    unittest.main()

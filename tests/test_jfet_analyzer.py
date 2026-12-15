import unittest

from jfet_analyzer import validate_parameter, transfer_current, generate_transfer_curve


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


if __name__ == "__main__":
    unittest.main()

"""Regression and input-qualification checks for the offline benchmark."""
from pathlib import Path
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from analysis import m205, m25
from analysis.io import DEFAULT_INPUTS, ROOT, case_inputs, lock, verify
from a11_core import Profile, audit, clamped_sample


class SupportTests(unittest.TestCase):
    def test_a11_synthetic_13_of_21_counterexample(self):
        """Synthetic unit test copied from A11's published support example."""
        x = tuple(float(i) for i in range(21))
        reference = Profile(x, tuple(min(i, 12) / 12 for i in range(21)))
        computed = Profile(x[:13], reference.values[:13])
        naive = sum((clamped_sample(computed, p) - y) ** 2 for p, y in zip(x, reference.values))
        result = audit(reference, computed)
        self.assertEqual(naive, 0)
        self.assertEqual(result["supported_reference_samples"], 13)
        self.assertEqual(result["reference_samples"], 21)
        self.assertEqual(result["overlap_rmse"], 0.0)
        self.assertFalse(result["full_domain_eligible"])
        self.assertEqual(result["verdict"], "FAIL_INCOMPLETE_SUPPORT")
        print("Synthetic A11 unit test: naive RMSE=0; support=13/21; strict verdict=FAIL_INCOMPLETE_SUPPORT")

    def test_bad_headers_and_coordinates(self):
        with TemporaryDirectory() as base:
            f = Path(base) / "synthetic.csv"
            f.write_text("target_x_m,y_mm,U_m_s,V_m_s\n0,0,1,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "declared units"):
                m205.load(f, "PIV")
            f.write_text("target_x_mm,y_mm,U_m_s,V_m_s\n0,450,1,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid station, height or velocity"):
                m205.load(f, "PIV")
            f.write_text("target_x_mm,y_mm,U_m_s,V_m_s\n0,1,1,0\n0,1,1,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate position"):
                m205.load(f, "PIV")

    def test_missing_input_cli(self):
        with TemporaryDirectory() as base:
            completed = subprocess.run(
                [sys.executable, "-m", "analysis", "run", "m205", "--inputs", base],
                cwd=ROOT, capture_output=True, text=True,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertIn("Missing pinned input", completed.stderr)

    def test_swapped_model_pin_and_headers(self):
        cache = Path(os.environ.get("SWBLI_TEST_INPUTS", DEFAULT_INPUTS))
        inputs = lock()
        sa = m205.FILES["SA"]
        sst = m205.FILES["SST"]
        with self.assertRaisesRegex(ValueError, "SHA-256/size mismatch"):
            verify(cache / "m205" / sa, inputs["m205"][sst])
        with self.assertRaisesRegex(ValueError, "unexpected model/solver zones"):
            m25.bands.read_model_zip(cache / "m25/sa_radial_profiles.zip", "SST-Vm")


class RealCaseTests(unittest.TestCase):
    def test_m205_station_counts_and_metric_flip(self):
        cache = Path(os.environ.get("SWBLI_TEST_INPUTS", DEFAULT_INPUTS))
        directory, _ = case_inputs("m205", cache)
        profiles = {model: m205.load(directory / file, model) for model, file in m205.FILES.items()}
        rows, paired = m205.metrics(profiles)
        self.assertEqual(len(paired), 348)
        self.assertEqual(len(rows), 20)
        self.assertEqual(m205.pool(rows, m205.SIX)["SA"]["n"], 202)
        self.assertEqual(m205.pool(rows, m205.SIX)["SST"]["n"], 202)
        self.assertEqual(m205.pool(rows, m205.TEN)["SA"]["n"], 348)
        self.assertEqual(m205.pool(rows, m205.TEN)["SST"]["n"], 348)
        self.assertAlmostEqual(m205.pool(rows, m205.SIX)["SA"]["mae_u"], 0.1072633485)
        self.assertAlmostEqual(m205.pool(rows, m205.TEN)["SST"]["mae_u"], 0.0874362562)
        flips = [a["x_mm"] for a, b in zip(rows[::2], rows[1::2])
                 if m205.winner(a["mae_u"], b["mae_u"]) != m205.winner(abs(a["bias_u"]), abs(b["bias_u"]))]
        self.assertEqual(len(flips), 4)
        wall, _ = m205.walls(directory)
        self.assertAlmostEqual(wall["SST"]["length_mm"], 14.72378926)

    def test_m25_window_totals_counterexample_and_wall_support(self):
        cache = Path(os.environ.get("SWBLI_TEST_INPUTS", DEFAULT_INPUTS))
        directory, _ = case_inputs("m25", cache)
        models, piv = m25.models_and_piv(directory)
        scan, groups, agreement = m25.window_scan(models, piv)
        self.assertEqual((len(scan), len(groups), len(agreement)), (8208, 27, 2736))
        self.assertEqual(sum(r["pref_B"] == "SST-Vm" for r in scan), 6516)
        self.assertEqual(sum(g["width_3mm_flip"] for g in groups), 26)
        self.assertEqual(sum(g["unanimous"] for g in agreement), 2359)
        _, example = m25.choose_examples(models, piv, scan)
        self.assertEqual([r["pref_B"] for r in example], ["SST-Vm", "SA"])
        rows, obs, _, _ = m25.walls(directory)
        self.assertEqual(obs["n_common_pressure_taps"], 46)
        self.assertGreater(min(r["cf_length_mm"] for r in rows if r["model"] == "SST-Vm"),
                           max(r["cf_length_mm"] for r in rows if r["model"] == "SA"))

    def test_replay_products_are_pinned(self):
        # Checked-in summaries and figures are a stable reference for future replays.
        for case in ("m205", "m25", "hmve"):
            path = ROOT / "results" / case / "summary.json"
            self.assertTrue(json.loads(path.read_text(encoding="utf-8")))
            self.assertTrue(path.with_name(case + ".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()


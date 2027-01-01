import os
import sys
import unittest

import numpy as np
import torch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from core.dkd import dkd_loss
from core.dsp import autocorr_rpm_estimator, design_minimum_phase_fir, fast_kurtogram


class TestCoreDspAndDkd(unittest.TestCase):
    def test_autocorr_rpm_removes_dc_bias_and_validates_length(self):
        fs = 12000.0
        t = np.arange(4096) / fs
        # Heavy gravity/DC bias (+5.0) on a 30 Hz (1800 RPM) sine wave
        sig = 5.0 + np.sin(2.0 * np.pi * 30.0 * t)
        est_rpm = autocorr_rpm_estimator(sig, fs=fs, min_rpm=1200, max_rpm=3600)
        self.assertAlmostEqual(est_rpm, 1800.0, delta=30.0)

        with self.assertRaises(ValueError):
            autocorr_rpm_estimator(np.zeros(10), fs=fs, min_rpm=1200, max_rpm=3600)

    def test_fast_kurtogram_handles_high_max_level_and_impulse_band(self):
        fs = 25600.0
        t = np.arange(4096) / fs
        carrier = np.sin(2.0 * np.pi * 4000.0 * t)
        env = np.zeros_like(t)
        env[::400] = 1.0
        sig = carrier * env + 0.02 * np.random.default_rng(0).standard_normal(len(t))
        fc, bw, kurt = fast_kurtogram(sig, fs=fs, max_level=8)
        self.assertTrue(np.isfinite(fc))
        self.assertTrue(np.isfinite(bw))
        self.assertTrue(np.isfinite(kurt))
        self.assertGreater(fc, 0.0)
        self.assertGreater(bw, 0.0)

    def test_design_minimum_phase_fir_supports_large_num_taps(self):
        num_taps = 1200
        taps = design_minimum_phase_fir(
            num_taps=num_taps,
            bands=[0, 1000, 1500, 6000],
            desired=[1, 1, 0, 0],
            fs=12000,
        )
        self.assertEqual(len(taps), num_taps)
        self.assertTrue(np.all(np.isfinite(taps)))
        early_energy = float(np.sum(taps[: num_taps // 4] ** 2))
        late_energy = float(np.sum(taps[num_taps // 4 :] ** 2))
        self.assertGreater(early_energy, late_energy)

    def test_dkd_loss_extreme_logits_zero_parity_and_validation(self):
        logits_t = torch.tensor([[50.0, 0.0, 0.0], [0.0, 45.0, -5.0]], dtype=torch.float32)
        logits_s = logits_t.clone().requires_grad_(True)
        target = torch.tensor([0, 1], dtype=torch.long)

        loss = dkd_loss(logits_s, logits_t, target, alpha=1.0, beta=8.0, temperature=4.0)
        self.assertTrue(torch.isfinite(loss).item())
        self.assertAlmostEqual(loss.item(), 0.0, places=5)
        loss.backward()
        self.assertTrue(torch.all(torch.isfinite(logits_s.grad)).item())

        with self.assertRaises(ValueError):
            dkd_loss(logits_t, logits_t, target, alpha=1.0, beta=1.0, temperature=0.0)
        with self.assertRaises(ValueError):
            dkd_loss(logits_t[:, :1], logits_t[:, :1], target, alpha=1.0, beta=1.0, temperature=1.0)


if __name__ == '__main__':
    unittest.main()

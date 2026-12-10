"""Unit tests for iir.py. Run with: python -m unittest"""
import unittest
import numpy as np
from scipy import signal
from iir import IIRFilter
from design import FS, SOS  # the cadence band-pass


def run(sos, x):
    f = IIRFilter(sos)
    return np.array([f.dofilter(v) for v in x])


class TestIIRFilter(unittest.TestCase):
    def test_impulse_response(self):
        """Time domain: the impulse response matches scipy's reference implementation."""
        x = np.zeros(10 * FS)
        x[0] = 1
        np.testing.assert_allclose(run(SOS, x), signal.sosfilt(SOS, x), atol=1e-12)

    def test_frequency_response(self):
        """Frequency domain: the steady-state gain for a sine matches |H(f)| of the design."""
        t = np.arange(30 * FS) / FS
        for f in [0.2, 1.5, 10, 50]:
            y = run(SOS, np.sin(2 * np.pi * f * t))[-10 * FS:]  # last 10 s, after the transient
            gain = np.sqrt(2 * np.mean(y ** 2))                # sine amplitude from its RMS
            expected = abs(signal.sosfreqz(SOS, [f], fs=FS)[1][0])
            self.assertAlmostEqual(gain / expected, 1, delta=0.01, msg=f"{f} Hz")


if __name__ == "__main__":
    unittest.main()

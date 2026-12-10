"""Benchmarks coding approaches for the 2nd order IIR section on the cadence band-pass.

Usage: python benchmark.py
Each approach filters the same noise (Python floats, as pyFirmata2 delivers them) and must give
the same output as iir.py. The time per sample is compared with the sampling interval.
"""
import timeit
import numpy as np
from design import FS, SOS
from iir import IIR2Filter


class NumpyArrayFilter:
    """Direct Form II, coefficients kept in numpy arrays and indexed, as in the lecture notes."""

    def __init__(self, sos):
        self.b, self.a = sos[:3], sos[3:]
        self.w1 = self.w2 = 0.0

    def dofilter(self, x):
        w = x - self.a[1] * self.w1 - self.a[2] * self.w2
        y = self.b[0] * w + self.b[1] * self.w1 + self.b[2] * self.w2
        self.w2, self.w1 = self.w1, w
        return y


class NumpyScalarFilter(IIR2Filter):
    """Same code as iir.py, but the coefficients stay numpy scalars instead of Python floats."""

    def __init__(self, sos):
        super().__init__(sos)
        self.b0, self.b1, self.b2, _, self.a1, self.a2 = sos


class DirectForm1Filter:
    """Direct Form I: separate delay lines for the input and the output."""

    def __init__(self, sos):
        self.b0, self.b1, self.b2, _, self.a1, self.a2 = map(float, sos)
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0

    def dofilter(self, x):
        y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2 - self.a1 * self.y1 - self.a2 * self.y2
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, y
        return y


def run_chain(section, x):
    """Filters x one sample at a time through a chain of 2nd order sections."""
    chain = [section(row) for row in SOS]
    y = []
    for v in x:
        for s in chain:
            v = s.dofilter(v)
        y.append(v)
    return y


x = np.random.default_rng(0).normal(size=50_000).tolist()
reference = run_chain(IIR2Filter, x)
print(f"Time per sample for {len(SOS)} sections (the sampling interval is {1e6 / FS:.0f} µs):")
for name, section in [("numpy arrays (lecture notes)", NumpyArrayFilter),
                      ("numpy scalars", NumpyScalarFilter),
                      ("Direct Form I, floats", DirectForm1Filter),
                      ("Direct Form II, floats (iir.py)", IIR2Filter)]:
    np.testing.assert_allclose(run_chain(section, x), reference, atol=1e-9)
    seconds = min(timeit.repeat(lambda: run_chain(section, x), number=1, repeat=5))
    print(f"  {name:32s} {seconds / len(x) * 1e6:.2f} µs")

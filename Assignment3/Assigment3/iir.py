"""Real-time IIR filter as a chain of 2nd order sections, processing one sample at a time."""


class IIR2Filter:
    """One 2nd order section in Direct Form II.

    sos is one row of scipy's second order sections: b0, b1, b2, a0, a1, a2 (with a0 = 1).
    """

    def __init__(self, sos):
        # Plain floats: numpy scalars are about 2x slower, indexing numpy arrays 4x (benchmark.py).
        self.b0, self.b1, self.b2, _, self.a1, self.a2 = map(float, sos)
        self.w1 = self.w2 = 0.0  # delay line

    def dofilter(self, x):
        w = x - self.a1 * self.w1 - self.a2 * self.w2
        y = self.b0 * w + self.b1 * self.w1 + self.b2 * self.w2
        self.w2, self.w1 = self.w1, w
        return y


class IIRFilter:
    """Chain of 2nd order sections, e.g. from scipy.signal.butter(..., output="sos")."""

    def __init__(self, sos):
        self.sections = [IIR2Filter(row) for row in sos]

    def dofilter(self, x):
        for section in self.sections:
            x = section.dofilter(x)
        return x

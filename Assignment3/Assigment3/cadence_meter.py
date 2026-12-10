"""Real-time cycling cadence meter: an ADXL335 strapped to the calf, its X axis on A0.

The Arduino runs the stock StandardFirmata. pyFirmata2 calls callback() for every sample, which
band-passes it with the IIR filter from design.py. A pedal stroke is the filtered signal rising
above +THRESHOLD after it has been below -THRESHOLD; the cadence is 60 s over the time between strokes.
Usage: python cadence_meter.py [serial port]   (the port is auto-detected if omitted)
"""
import sys
import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from pyfirmata2 import Arduino
from adxl335 import to_g
from design import FS, SOS
from iir import IIRFilter

THRESHOLD = 0.2   # g, hysteresis of the stroke detector (the filtered swing is about +-1 g)
TIMEOUT = 2 * FS  # samples without a stroke before the cadence reads 0 (i.e. below 30 rpm)
WINDOW = 10 * FS  # samples on screen (10 s)


class CadenceMeter:
    def __init__(self):
        self.iir = IIRFilter(SOS)
        self.n = 0                    # samples so far: the time base, n / FS seconds
        self.armed = False            # the filtered signal has been below -THRESHOLD
        self.last_stroke = -TIMEOUT   # sample number of the last stroke
        self.rpm = 0
        self.new = []                 # (raw, filtered) samples not plotted yet
        self.busy = self.slowest = 0  # total and longest time in the callback (s)
        self.checked = None           # perf_counter() at the last timing check
        self.status, self.warning = "waiting for data", False

        self.fig, self.ax = plt.subplots(figsize=(9, 5))
        t = np.arange(-WINDOW, 0) / FS
        self.buffer = np.zeros((WINDOW, 2))
        self.lines = self.ax.plot(t, self.buffer, lw=1)
        self.ax.legend(self.lines, ["raw X", "filtered X"], loc="lower left")
        for level in (-THRESHOLD, THRESHOLD):
            self.ax.axhline(level, color="gray", ls=":", lw=1)
        self.ax.set(xlabel="time (s)", ylabel="acceleration (g)", ylim=(-3.5, 2.5))
        self.readout = self.ax.text(0.02, 0.95, "", transform=self.ax.transAxes, fontsize=28, va="top")
        self.ani = animation.FuncAnimation(self.fig, self.update, interval=50, cache_frame_data=False)

    def callback(self, value):
        start = time.perf_counter()
        x = to_g(value, 0)
        y = self.iir.dofilter(x)
        self.n += 1
        if y < -THRESHOLD:
            self.armed = True
        elif self.armed and y > THRESHOLD:
            self.armed = False
            gap = self.n - self.last_stroke  # in samples, so it relies on the true rate being FS
            self.rpm = 60 * FS / gap if gap < TIMEOUT else 0
            self.last_stroke = self.n
        self.new.append((x, y))
        duration = time.perf_counter() - start
        self.busy += duration
        self.slowest = max(self.slowest, duration)
        if self.n % FS == 0:
            self.check_timing()

    def check_timing(self):
        """Once per FS samples: is the callback faster than the sampling interval, and is the rate FS?"""
        now = time.perf_counter()
        if self.checked is not None:  # skip the first second, which includes the start-up
            rate = FS / (now - self.checked)
            mean = self.busy / FS
            self.status = (f"sampling rate {rate:.0f} Hz, callback {mean * 1e6:.0f} µs "
                           f"(longest {self.slowest * 1e6:.0f} µs) of {1e6 / FS:.0f} µs")
            self.warning = self.slowest > 1 / FS or abs(rate - FS) > 0.05 * FS
            if self.warning:
                print("WARNING:", self.status, file=sys.stderr)
        self.checked, self.busy, self.slowest = now, 0, 0

    def update(self, _frame):
        new, self.new = self.new, []  # swap first so samples arriving meanwhile aren't lost
        if new:
            self.buffer = np.append(self.buffer, new, axis=0)[-WINDOW:]
            for line, column in zip(self.lines, self.buffer.T):
                line.set_ydata(column)
        rpm = self.rpm if self.n - self.last_stroke < TIMEOUT else 0
        self.readout.set_text(f"{rpm:.0f} rpm")
        self.ax.set_title(self.status, color="red" if self.warning else "black")


port = sys.argv[1] if len(sys.argv) > 1 else Arduino.AUTODETECT
try:
    board = Arduino(port)
except Exception as error:
    sys.exit(f"Could not connect to the Arduino: {error}")
try:
    meter = CadenceMeter()
    board.samplingOn(1000 // FS)
    board.analog[0].register_callback(meter.callback)
    board.analog[0].enable_reporting()
    plt.show()
finally:
    board.exit()  # always release the serial port

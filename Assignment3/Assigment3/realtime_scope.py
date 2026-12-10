"""Real-time scope for the three ADXL335 accelerometer axes, using pyFirmata2.

The Arduino must run the stock StandardFirmata (57600 baud, 5 V analogue reference).
Usage: python realtime_scope.py [serial port]   (the port is auto-detected if omitted)
"""
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from pyfirmata2 import Arduino
from adxl335 import to_g

FS = 500          # sampling rate (Hz); 57600 baud carries 3 channels up to ~650 Hz
WINDOW = 10 * FS  # number of samples on screen (10 s)
AXES = "XYZ"      # analogue inputs A0, A1, A2


class ScrollingPlot:
    def __init__(self):
        self.fig, self.ax = plt.subplots()
        t = np.arange(-WINDOW, 0) / FS
        self.buffers = [np.zeros(WINDOW) for _ in AXES]
        self.lines = [self.ax.plot(t, buf, label=name)[0] for name, buf in zip(AXES, self.buffers)]
        self.ax.set(xlabel="time (s)", ylabel="acceleration (g)", ylim=(-3, 3))
        self.ax.legend(loc="upper left")
        self.new_samples = [[] for _ in AXES]
        self.ani = animation.FuncAnimation(self.fig, self.update, interval=50, cache_frame_data=False)

    def callback(self, channel):
        def add_sample(value):
            # Called by pyFirmata2's serial thread for every sample.
            self.new_samples[channel].append(to_g(value, channel))
        return add_sample

    def update(self, _frame):
        for i in range(len(AXES)):
            # Swap in an empty list first so samples arriving meanwhile aren't lost.
            new, self.new_samples[i] = self.new_samples[i], []
            self.buffers[i] = np.append(self.buffers[i], new)[-WINDOW:]
            self.lines[i].set_ydata(self.buffers[i])
        return self.lines


port = sys.argv[1] if len(sys.argv) > 1 else Arduino.AUTODETECT
try:
    board = Arduino(port)
except Exception as error:
    sys.exit(f"Could not connect to the Arduino: {error}")
try:
    plot = ScrollingPlot()
    board.samplingOn(1000 // FS)  # whole milliseconds, so FS must divide 1000
    for channel in range(len(AXES)):
        board.analog[channel].register_callback(plot.callback(channel))
        board.analog[channel].enable_reporting()
    plt.show()
finally:
    board.exit()  # always release the serial port

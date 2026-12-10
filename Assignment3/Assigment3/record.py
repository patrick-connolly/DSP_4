"""Records the ADXL335's X, Y and Z axes to a file for offline analysis.

Usage: python record.py recording.npz [seconds]   (default 60 s)
The file holds the raw readings (0..1 of the 5 V reference) as x, y, z, and the sampling rate as fs.
"""
import sys
import time
import numpy as np
from pyfirmata2 import Arduino

FS = 500  # sampling rate (Hz); 57600 baud carries 3 channels up to ~650 Hz

filename = sys.argv[1]
duration = float(sys.argv[2]) if len(sys.argv) > 2 else 60
data = [[], [], []]

try:
    board = Arduino(Arduino.AUTODETECT)
except Exception as error:
    sys.exit(f"Could not connect to the Arduino: {error}")
try:
    board.samplingOn(1000 // FS)
    for channel in range(3):
        board.analog[channel].register_callback(data[channel].append)
        board.analog[channel].enable_reporting()
    print(f"Recording for {duration:.0f} s...")
    time.sleep(duration)
finally:
    board.exit()

n = min(map(len, data))
print(f"{n} samples per axis: {n / duration:.0f} Hz (expected {FS} Hz)")
np.savez(filename, x=data[0][:n], y=data[1][:n], z=data[2][:n], fs=FS)

"""Band-pass filter design for the cadence meter, checked against a ride recorded with record.py.

The ADXL335 is strapped to the calf. Its X axis swings once per pedal stroke on top of gravity
(about -1 g), with weaker harmonics at 2x and 3x the cadence and some road vibration.
A band-pass over the range of cycling cadence keeps one clean wave per stroke.

Usage: python design.py [recording.npz]   (default ride.npz)
Plots the spectrum, the filter's response and the filtered ride, and saves them as PDFs.
"""
import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from adxl335 import to_g
from iir import IIRFilter

FS = 500           # sampling rate (Hz) of the recording and of the real-time meter
BAND = (0.7, 2.2)  # pass band (Hz), i.e. 42..132 rpm
SOS = signal.butter(2, BAND, "bandpass", fs=FS, output="sos")  # two 2nd order sections

if __name__ == "__main__":
    rec = np.load(sys.argv[1] if len(sys.argv) > 1 else "ride.npz")
    if rec["fs"] != FS:
        sys.exit(f"The recording is at {rec['fs']} Hz but the filter is designed for {FS} Hz.")
    print("SOS (b0 b1 b2 a0 a1 a2):\n", SOS)
    x = to_g(rec["x"], 0)
    t = np.arange(len(x)) / FS
    iir = IIRFilter(SOS)
    y = np.array([iir.dofilter(v) for v in x])  # one sample at a time, as in real time

    # Spectrum of the ride (FFT for analysis only) and the filter's frequency response.
    freq = np.fft.rfftfreq(len(x), 1 / FS)[1:]  # [1:] skips DC, which is mostly gravity
    spectrum = np.abs(np.fft.rfft(x))[1:]
    _, h = signal.sosfreqz(SOS, freq, fs=FS)
    delay = -np.diff(np.unwrap(np.angle(h))) / np.diff(2 * np.pi * freq)  # group delay (s)

    fig, (mag, gd) = plt.subplots(2, 1, sharex=True, figsize=(7, 5))
    mag.plot(freq, 20 * np.log10(spectrum / spectrum.max()), lw=0.5, label="X axis of the ride")
    mag.plot(freq, 20 * np.log10(abs(h)), lw=2, label="band-pass filter")
    mag.set(ylabel="magnitude (dB)", ylim=(-80, 5))
    mag.secondary_xaxis("top", functions=(lambda f: 60 * f, lambda rpm: rpm / 60)).set_xlabel("rpm")
    mag.legend(loc="lower right")
    gd.plot(freq[1:], delay)
    gd.set(xlabel="frequency (Hz)", ylabel="group delay (s)", xlim=(0, 6), ylim=(0, 1))
    fig.tight_layout()
    fig.savefig("design_spectrum.pdf")

    fig, (whole, zoom) = plt.subplots(2, 1, figsize=(7, 5))
    part = (t > 55) & (t < 70)  # includes a bump (~64.5 s) and a short pause in pedalling
    for ax, s in [(whole, slice(None)), (zoom, part)]:
        ax.plot(t[s], x[s], lw=0.5, label="raw X")
        ax.plot(t[s], y[s], lw=1, label="filtered X")
        ax.set(xlabel="time (s)", ylabel="acceleration (g)", ylim=(-3.5, 2.5))
    whole.legend(loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig("design_filtered.pdf")
    plt.show()

# DSP Assignment 3: real-time IIR filtering

An Arduino Uno samples an analogue signal and streams it to Python with
[pyFirmata2](https://github.com/berndporr/pyFirmata2), where it is filtered in real time.

## 1. Arduino firmware

The Arduino must run the stock **StandardFirmata**. Use either:

- **Arduino IDE:** File → Examples → Firmata → StandardFirmata, then Upload.
- **PlatformIO:** `pio run -t upload` (builds `src/firmata/`, an unmodified copy).

Wiring: ADXL335 VCC → 3.3V, GND → GND, X/Y/Z → A0/A1/A2. **Leave AREF unconnected.**
StandardFirmata uses the default 5 V analogue reference, and 3.3 V on AREF would short against it.

`pio run -e selftest -t upload` flashes an optional board self-test instead.
Read its results with `pio device monitor -e selftest`, then reflash StandardFirmata.

`pio run -e adxl335_cal -t upload` flashes an ADXL335 accelerometer calibration sketch
(X/Y/Z on A0/A1/A2, 3.3V to AREF, button from D2 to GND). Read it with `pio device monitor -e adxl335_cal`.
It needs 3.3 V on AREF, so unplug USB and remove that wire before reflashing StandardFirmata.

## 2. Python setup

Tested with Python 3.14.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt          # macOS / Linux
.venv\Scripts\pip install -r requirements.txt      # Windows
```

## 3. Run

Strap the ADXL335 to the calf as for `ride.npz`, with X (A0) along the shin so that it reads about -1 g
when the leg is upright (check with `realtime_scope.py`), then:

```
.venv/bin/python cadence_meter.py            # port auto-detected
.venv/bin/python cadence_meter.py COM4       # or name the port explicitly
```

Run it from a terminal, not from inside an IDE, because IDEs can leave the serial port locked.
`cadence_meter.py` is the real-time cadence meter. It samples X at 500 Hz and band-passes every sample
in pyFirmata2's callback. It counts a pedal stroke each time the filtered signal rises through +0.2 g
after dropping below -0.2 g, and shows the raw and filtered signals and the cadence in rpm.
Once a second it checks that the callback is faster than the 2 ms sampling interval
and that the sampling rate really is 500 Hz, shows both in the title, and warns in red and on the console if not.

Other scripts:

```
.venv/bin/python realtime_scope.py           # plot X, Y, Z (A0-A2) in g at 500 Hz
.venv/bin/python record.py ride.npz 60       # record X, Y, Z for 60 s to ride.npz
.venv/bin/python design.py                   # filter design, checked against ride.npz
.venv/bin/python benchmark.py                # speed of different IIR filter implementations
.venv/bin/python -m unittest                 # unit tests for the IIR filter class
```

- `iir.py` is the real-time IIR filter: a chain of 2nd order sections (Direct Form II), one sample at a time.
- `design.py` holds the cadence band-pass (2nd order Butterworth, 0.7–2.2 Hz, i.e. 42–132 rpm).
  It plots the ride's spectrum with the filter's response, and the raw against the filtered ride,
  and saves them as `design_spectrum.pdf` and `design_filtered.pdf`.
- `ride.npz` is a 90 s ride with the sensor strapped to the calf.
- `adxl335.py` converts readings to g. Its calibration (`CAL`) was measured with the `adxl335_cal` sketch
  at 3.3 V and scaled to 5 V.
- StandardFirmata's 57600 baud carries three channels up to about 650 Hz, so 1 kHz is only possible on one channel.

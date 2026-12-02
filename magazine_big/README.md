# Pick-and-Place Magazine (BIG motor) — Stepper Controller

Same program as `magazine_small`, tuned for the bigger motor:
**FUYU `FSL40E5010C7`** — NEMA 17 (40 mm) ball-screw linear actuator,
50 mm stroke, 0.05 mm accuracy, up to 25 kg load. STEP/DIR driver + Raspberry Pi 4B.

Control (keyboard, via `main_keyboard.py`):
- **SPACE** — move the tray UP 1 mm (one press = one step)
- **s** — stop any motion immediately
- **r** — home the tray back to 0
- **q** — quit

Only `config.py`, the DIP switches, and the wiring colours differ from the
small magazine — the Python logic is identical.

---

## 1. Hardware

### Driver DIP switches (match the table printed on the driver)
| Switch | Set to | Why |
|--------|--------|-----|
| S1 | OFF | microstep = 8 (1600 pulse/rev) |
| S2 | ON  | " |
| S3 | OFF | " |
| S4 | ? | **current** — set to the big motor's rated current (NEMA 17 is |
| S5 | ? | typically ~1.3-1.7 A). Pick the DIP row on the driver that is at |
| S6 | ? | or just below the motor's rated A. Do NOT exceed the rating. |

### Motor → driver — finding the A/B coil pairs
This FUYU motor's label does NOT print wire colours, so do not assume they match
the small motor. The driver's A+/A-/B+/B- just mean "coil A" and "coil B". You
have 4 wires = 2 coils; keep each coil's two wires together.

**Find the pairs with a multimeter (power OFF, motor unplugged):**
1. Set the meter to ohms. Probe pairs of wires.
2. The two wires reading a small resistance (~1-5 Ω) are ONE coil → A+ and A-.
3. The other two (also low Ω to each other) are the other coil → B+ and B-.
4. A wire from coil A to a wire from coil B reads open/OL.

Within a pair, + vs - only sets which direction is "up" — if up/down is
reversed, swap those two wires or flip `UP_IS_HIGH` in config.py.

FUYU NEMA 17 actuators OFTEN use A+=black, A-=green, B+=red, B-=blue, but
VERIFY with the meter before trusting it.

### Power → driver
- `VCC` → bench PSU **+** (24 V is fine for this driver's 9-42 V input range)
- `GND` → bench PSU **−**
- Current limit the PSU a bit above the motor's rated current (e.g. ~2 A).
- ⚠️ 24 V must NEVER touch the Pi. They share only GND.

### Pi → driver signals (common-cathode / active-high)
| Driver | Pi (BCM) | Pi physical pin |
|--------|----------|-----------------|
| PUL+ | GPIO18 | 12 |
| DIR+ | GPIO23 | 16 |
| ENA+ | GPIO24 | 18 |
| PUL- / DIR- / ENA- | all → GND | 14 |

If the motor does not move, switch to common-anode: tie PUL+/DIR+/ENA+ to
**3.3 V (pin 1)**, move PUL-/DIR-/ENA- to the GPIOs, set `ACTIVE_HIGH = False`.

### Buttons → Pi (each: one leg to GPIO, other leg to GND; internal pull-ups used)
| Button | Pi (BCM) | Pi physical pin |
|--------|----------|-----------------|
| 🟢 start | GPIO5  | 29 |
| 🟡 reset | GPIO6  | 31 |
| 🔴 stop  | GPIO13 | 33 |
Other leg of all three → any GND (e.g. pin 39).

---

## 2. Which set of files to run

Two versions are included:

| OS | Use these files | GPIO library |
|----|-----------------|--------------|
| Raspberry Pi OS | `calibrate.py`, `main.py`, `stepper.py` | `RPi.GPIO` |
| **Ubuntu 24.04** (or either OS) | `calibrate_lgpio.py`, `main_lgpio.py`, `stepper_lgpio.py` | `lgpio` |

The `*_lgpio.py` files work on BOTH Ubuntu and Raspberry Pi OS, so if unsure,
use those. `config.py` is shared by both versions.

## 3. Software setup on the Pi

### Raspberry Pi OS
```bash
sudo apt update
sudo apt install -y python3 python3-pip git python3-rpi.gpio
```
Run the plain files: `python3 calibrate.py`, then `python3 main.py`.

### Ubuntu 24.04 (recommended library: lgpio)
```bash
sudo apt update
sudo apt install -y python3 python3-pip git python3-lgpio gpiod
# allow your user to access the GPIO without sudo:
sudo usermod -aG dialout,gpio $USER   # log out/in after this (gpio group may not exist on Ubuntu; ignore the error if so)
```
If you still get a permission error, run the scripts with `sudo`:
`sudo python3 calibrate_lgpio.py`. Note: if lgpio reports no such gpiochip,
edit `gpiochip_open(0)` in `stepper_lgpio.py` (Pi 5 uses 4, Pi 4 uses 0).

Run the lgpio files: `python3 calibrate_lgpio.py`, then `python3 main_lgpio.py`.

---

## 4. Bring-up order (do this once)

1. **Set DIP switches** as in the table above (power off).
2. Set the bench PSU to 24 V, limit ~1 A, then power the driver.
3. Run the calibration tool:
   ```bash
   python3 calibrate.py
   ```
   - Press `1` — the motor should hold firmly (can't turn the shaft by hand).
     If it doesn't hold, check A/B wiring and `ENABLE_INVERTED`.
   - Press `2` — one full revolution. **Measure the slider travel with calipers.**
     Put that number into `LEAD_MM` in `config.py`.
   - Press `4` — should now move exactly 1 mm. Measure to confirm.
   - If "up" goes the wrong way, flip `UP_IS_HIGH` in `config.py`.

---

## 5. Run it

```bash
python3 main.py          # Raspberry Pi OS
python3 main_lgpio.py    # Ubuntu
```

- 🟢 **green** — one press moves the tray up 1 mm
- 🔴 **red** — stops motion immediately
- 🟡 **yellow** — homes the tray back to 0

---

## 6. Connecting the real robot later

Right now each GREEN button press calls `controller.step_up()` (one 1 mm step).
To drive it from the robot instead, call `controller.step_up()` whenever the
robot signals a pick. Options:
- a GPIO input edge from the robot (add another button/edge handler)
- a serial / TCP message from the robot controller
Each call advances the tray by `STEP_UP_MM`.

---

## Key numbers
- 200 full steps/rev × 8 microsteps = **1600 pulses/rev**
- `pulses_per_mm = 1600 / LEAD_MM`
- lead 1 mm → 1600 pulses/mm · lead 2 mm → 800 · lead 4 mm → 400

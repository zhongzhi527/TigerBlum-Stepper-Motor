# Pick-and-Place Magazine — Stepper Controller

Raises a magazine tray 1 mm each time the robot removes an object, using a
NEMA 11 linear stepper (`28H30H0604A2`, 1.8°, 0.8 A), a STEP/DIR MicrostepDriver,
and a Raspberry Pi 4B. Three buttons:

- 🟢 **green**  — move the tray UP 1 mm (one press = one 1 mm step)
- 🔴 **red**    — stop any motion immediately
- 🟡 **yellow** — home the tray back to 0

---

## 1. Hardware

### Driver DIP switches (match the table printed on the driver)
| Switch | Set to | Why |
|--------|--------|-----|
| S1 | OFF | microstep = 8 (1600 pulse/rev) |
| S2 | ON  | " |
| S3 | OFF | " |
| S4 | ON  | current 0.5 A RMS (safe for a 0.8 A motor) |
| S5 | ON  | " |
| S6 | ON  | " |

### Motor → driver (use the motor label colours)
| Driver | Motor wire |
|--------|-----------|
| A+ | black |
| A- | green |
| B+ | red   |
| B- | blue  |

### Power → driver
- `VCC` → bench PSU **+**, set to **24.0 V**
- `GND` → bench PSU **−**
- Current limit the PSU to ~**1.0 A**.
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

**Keyboard control (recommended):**
```bash
python3 main_keyboard.py   # SPACE=+1mm, s=stop, H=home, r=reset, q=quit, plus typed commands
```

Button versions (physical buttons instead of keyboard):
```bash
python3 main.py          # Raspberry Pi OS
python3 main_lgpio.py    # Ubuntu
```

### Controls (keyboard version)

Instant keys (single key, no Enter):
- **SPACE** — move the plate up 1 mm
- **s** — stop immediately
- **H** — HOME: go to the saved base level (set with `=N`). The base level is
  remembered across restarts (stored in `base_level.txt`).
- **r** — RESET: go to 0 **and** clear all settings (base level back to 0).
- **q** — quit

Typed numbers are a height measured **from the base level**, not from the
machine's true 0. The guides are `MAX_TRAVEL_MM` = **50 mm** tall, so the usable
range shrinks as the base rises:

- base = 0 → you can type **0..50**
- base = `=10` → only 40 mm of guides remain, so you can type **0..40**; typing
  `50` is **rejected** (it would lift the plate 10 mm above the guides)
- in general the range is **0 .. (50 − base)**

| Type | Does (with base = 0) |
|------|------|
| `0`  | go to the base |
| `25` | go to 25 mm above the base (e.g. 25 items × 1 mm) |
| `50` | go to the top of the guides |
| any number 0..(50−base) | go to that height above the base |
| `=10`| set & SAVE the base level to 10 mm (declares current position as 10 mm, no movement). Typed heights are then counted from 10, and the range becomes 0..40. Remembered after a restart. |

The motor's mechanical stroke is ~102 mm; `MAX_TRAVEL_MM` can be raised in
`config.py` if the design ever needs more than the 50 mm guides allow.

**H vs r:** `H` goes to your saved base level (your custom zero). `r` is a full
reset — it drives to 0 and erases the saved base so the next `H` goes to 0 again.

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

"""
Configuration for the BIG magazine stepper controller.

Motor: FUYU FSL40E5010C7 (NEMA 17, 40mm, ball-screw linear actuator,
       50mm stroke, 0.05mm accuracy, up to 25kg load).

This is a bigger/stronger motor than the small one. The code is identical to
magazine_small; only these settings differ. You MUST still measure LEAD_MM
(run calibrate_lgpio.py, press 2 for one revolution, measure the travel).

The two you must get right: MICROSTEPS/STEPS_PER_REV (driver DIP switches) and
LEAD_MM (measured). See README.md.
"""

# ---------------------------------------------------------------------------
# GPIO pin assignments (BCM numbering)
# ---------------------------------------------------------------------------
# Same pins as the small one. If you run BOTH motors from one Pi at the same
# time, give the big motor different pins here (e.g. PUL=12, DIR=16, ENA=20).
PUL_PIN = 18   # -> driver PUL+   (physical pin 12)
DIR_PIN = 23   # -> driver DIR+   (physical pin 16)
ENA_PIN = 24   # -> driver ENA+   (physical pin 18)

BTN_START = 5  # green  (physical pin 29)   (unused in keyboard mode)
BTN_RESET = 6  # yellow (physical pin 31)
BTN_STOP = 13  # red    (physical pin 33)

# ---------------------------------------------------------------------------
# Signal polarity
# ---------------------------------------------------------------------------
# True  = common-cathode wiring: PUL-/DIR-/ENA- tied to Pi GND, GPIO drives + HIGH.
# False = common-anode wiring:  PUL+/DIR+/ENA+ tied to 3.3V, GPIO drives - (inverted).
ACTIVE_HIGH = True
ENABLE_INVERTED = False

# ---------------------------------------------------------------------------
# Motion parameters
# ---------------------------------------------------------------------------
STEPS_PER_REV = 200      # 1.8 deg motor = 200 full steps/rev. Do not change.
MICROSTEPS = 8           # set driver DIP S1..S3 to 1600 pulse/rev = 8 microsteps
PULSES_PER_REV = STEPS_PER_REV * MICROSTEPS  # = 1600

# <-- MEASURE THIS for the big motor's ball screw. Placeholder only!
# Common FUYU FSL40 leads are 5mm or 10mm/rev. Run calibrate_lgpio.py,
# press 2 (one revolution), measure the travel in mm, and put that here.
LEAD_MM = 10.0           # measured: one revolution moved the slider 54mm -> 44mm = 10mm/rev

# Derived: how many pulses to move 1 mm.
PULSES_PER_MM = PULSES_PER_REV / LEAD_MM

# Direction of travel. Flip if "up" moves the slider the wrong way.
UP_IS_HIGH = True

# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
# Big motors have more rotor inertia; start SLOWER so it doesn't stall or buzz.
# If it moves smoothly you can lower this number later to speed it up.
STEP_DELAY = 0.0012      # seconds per pulse half (slower than the small motor)

STEP_UP_MM = 1.0         # how far to move per command
CYCLE_SECONDS = 3.0      # (unused in keyboard mode)

"""
Configuration for the pick-and-place magazine stepper controller.

Edit the values here to match YOUR hardware. The two you must get right are
MICROSTEPS/STEPS_PER_REV (set by the driver DIP switches) and LEAD_MM
(measured from your lead screw). See README.md for how to measure LEAD_MM.
"""

# ---------------------------------------------------------------------------
# GPIO pin assignments (BCM numbering)
# ---------------------------------------------------------------------------
PUL_PIN = 18   # -> driver PUL+   (physical pin 12)
DIR_PIN = 23   # -> driver DIR+   (physical pin 16)
ENA_PIN = 24   # -> driver ENA+   (physical pin 18)

BTN_START = 5  # green  (physical pin 29)
BTN_RESET = 6  # yellow (physical pin 31)
BTN_STOP = 13  # red    (physical pin 33)

# ---------------------------------------------------------------------------
# Signal polarity
# ---------------------------------------------------------------------------
# True  = common-cathode wiring: PUL-/DIR-/ENA- tied to Pi GND, GPIO drives + HIGH.
# False = common-anode wiring:  PUL+/DIR+/ENA+ tied to 3.3V, GPIO drives - (inverted).
# If the motor will not move, flip this and rewire the shared rail accordingly.
ACTIVE_HIGH = True

# Many drivers enable the motor when ENA is NOT energised. Set to True if your
# motor is only powered/held when it should be free, or vice versa. Start False.
ENABLE_INVERTED = False

# ---------------------------------------------------------------------------
# Motion parameters
# ---------------------------------------------------------------------------
STEPS_PER_REV = 200      # 1.8 deg motor = 200 full steps/rev. Do not change.
MICROSTEPS = 8           # driver DIP S1..S3 set to 1600 pulse/rev = 8 microsteps
PULSES_PER_REV = STEPS_PER_REV * MICROSTEPS  # = 1600

LEAD_MM = 6.0            # mm the slider travels per motor revolution (measured: 1mm cmd gave 3mm at LEAD_MM=2.0 -> 6.0)

# Derived: how many pulses to move 1 mm.
PULSES_PER_MM = PULSES_PER_REV / LEAD_MM

# Direction of travel. Flip if "up" moves the slider the wrong way.
UP_IS_HIGH = True

# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
# Speed is controlled by a per-pulse half-delay. The motor now ACCELERATES:
# it starts slow (START_DELAY), ramps down to the fast cruise speed (MIN_DELAY),
# then ramps back up to stop. Ramping lets it reach a much higher top speed
# without stalling than a fixed delay could.
#
#   MIN_DELAY  = top/cruise speed. SMALLER = FASTER. This is the "top speed" dial.
#   START_DELAY= how slow it starts (must be slow enough not to stall at t=0).
#   ACCEL_STEPS= how many pulses it takes to ramp from START_DELAY to MIN_DELAY.
#
# To chase top speed: lower MIN_DELAY (e.g. 0.00012 -> 0.00008 -> 0.00006).
# If the motor buzzes, grinds, or does not move, it is past its limit -> raise
# MIN_DELAY back up. If it stalls right at the start, raise START_DELAY.
MIN_DELAY = 0.00012      # cruise/top speed (was fixed 0.0003). ~4x faster.
START_DELAY = 0.0006     # slow, safe starting speed
ACCEL_STEPS = 120        # pulses spent ramping up (and again ramping down).
                         # Kept short so even a 1 mm move (~267 pulses) reaches
                         # cruise speed. Raise it if fast moves stall mid-ramp.

# Legacy fixed delay, still used by calibrate.py's simple moves.
STEP_DELAY = MIN_DELAY

STEP_UP_MM = 1.0         # how far SPACE moves each press

# Travel limits (mm). The plate must stay between these. Protects the guides:
# the moving plate cannot be driven above the 50 mm support height or below 0.
MIN_TRAVEL_MM = 0.0
MAX_TRAVEL_MM = 50.0     # height of the 50mm side guides (the plate stays within
                         # them). The motor's mechanical stroke is ~102mm, so
                         # this can be raised toward 102 later if the design
                         # ever needs more travel.

CYCLE_SECONDS = 3.0      # (unused in keyboard mode)

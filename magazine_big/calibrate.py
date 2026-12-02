#!/usr/bin/env python3
"""
Calibration + wiring test tool. Run this FIRST, before main.py.

Menu:
  1) Enable + hold     - energise motor; shaft should resist turning by hand.
  2) One revolution UP - sends exactly PULSES_PER_REV pulses. Measure travel
                         with calipers; that distance in mm is your LEAD_MM.
  3) One revolution DN - same, downward.
  4) Move 1 mm UP      - sanity check using the current LEAD_MM in config.
  5) Move 1 mm DN
  6) Disable           - release the motor (free to turn by hand).
  q) Quit
"""

import config
from stepper import Stepper


def main():
    s = Stepper()
    print(__doc__)
    print(f"Current config: PULSES_PER_REV={config.PULSES_PER_REV}, "
          f"LEAD_MM={config.LEAD_MM}, PULSES_PER_MM={config.PULSES_PER_MM:.1f}")
    try:
        while True:
            choice = input("choice> ").strip().lower()
            if choice == "1":
                s.enable()
                print("enabled (holding)")
            elif choice == "2":
                print("one rev UP...")
                s.move_one_rev(up=True)
                print("done - measure how far the slider moved; that is LEAD_MM")
            elif choice == "3":
                print("one rev DOWN...")
                s.move_one_rev(up=False)
            elif choice == "4":
                print(f"moved {s.move_mm(1.0, up=True):.3f} mm up")
            elif choice == "5":
                print(f"moved {s.move_mm(1.0, up=False):.3f} mm down")
            elif choice == "6":
                s.disable()
                print("disabled (free)")
            elif choice == "q":
                break
            else:
                print("pick 1-6 or q")
    finally:
        s.cleanup()


if __name__ == "__main__":
    main()

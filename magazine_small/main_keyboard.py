#!/usr/bin/env python3
"""
Magazine controller driven by the KEYBOARD.
Uses lgpio for the stepper (works on Ubuntu and Raspberry Pi OS).

The plate moves and the side guides are fixed. Travel is limited to
MIN_TRAVEL_MM..MAX_TRAVEL_MM (0..50 mm) so the plate can never crash the guides.

INSTANT KEYS (single key, no Enter):
  SPACE : move the plate UP 1 mm (one press = one step)
  s     : stop any motion immediately
  H     : HOME - go to the saved base level (set with '=N'). The base level is
          remembered across restarts (saved to base_level.txt).
  r     : RESET - go to 0 AND clear all settings (base level back to 0).
  q     : quit

TYPED COMMANDS (type the text, then press Enter):
  <a number>  go to that height measured FROM the base level (mm).
              With base = 0, the range is 0..50. If you set base = 10 with '=10',
              only 40 mm of guide space is left, so the range becomes 0..40 and
              typing 50 is rejected. (25 items = type 25.)
  =10         set the base level to 10 mm: declares the CURRENT position as
              10 mm (no movement) and saves it. 'H' then goes to the base; it is
              remembered after a restart. Typed heights are then counted from 10.

Typed commands begin with a digit or '='. The instant keys only fire when you
are NOT mid-typing. Digits you type are echoed; Backspace works.

Requires: sudo apt install -y python3-lgpio
Run:      python3 main_keyboard.py    (or: sudo python3 main_keyboard.py)
"""

import os
import sys
import termios
import tty
import threading

import config
from stepper_lgpio import Stepper

# File that remembers the base level between runs. Lives next to this script.
BASE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "base_level.txt")


def clamp(mm):
    """Keep a target height inside the allowed travel window."""
    return max(config.MIN_TRAVEL_MM, min(config.MAX_TRAVEL_MM, mm))


def load_base():
    """Read the saved base level from disk, or 0.0 if none/invalid."""
    try:
        with open(BASE_FILE) as f:
            return clamp(float(f.read().strip()))
    except (OSError, ValueError):
        return 0.0


def save_base(mm):
    """Persist the base level to disk."""
    try:
        with open(BASE_FILE, "w") as f:
            f.write(f"{mm:.3f}\n")
    except OSError as e:
        print(f"[warn] could not save base level: {e}")


def clear_base():
    """Remove the saved base level file (reset to default 0)."""
    try:
        os.remove(BASE_FILE)
    except OSError:
        pass


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self._moving = threading.Event()  # set while a move is in progress
        # base level persists across restarts; 'H' goes here
        self.home_mm = load_base()
        if self.home_mm:
            print(f"[info] loaded saved base level = {self.home_mm:.3f} mm")

    def travel_above_base(self):
        """How far the plate may still rise above the base (mm)."""
        return config.MAX_TRAVEL_MM - self.home_mm

    # -- SPACE: one 1 mm step up (capped at the top) -------------------------
    def step_up(self):
        # current height counted from the base
        rel_now = self.stepper.position_mm - self.home_mm
        self.goto_relative(rel_now + config.STEP_UP_MM, label="SPACE")

    # -- typed number: a height measured FROM the base level -----------------
    def goto_relative(self, rel_mm, label="GOTO"):
        """rel_mm is measured from the base. e.g. base=10, rel=25 -> 35 mm."""
        top = self.travel_above_base()
        if rel_mm < -1e-6 or rel_mm > top + 1e-6:
            print(f"[{label}] {rel_mm:.1f} is out of range. With the base at "
                  f"{self.home_mm:.0f} mm you can go 0..{top:.0f} mm above it "
                  f"(guides are {config.MAX_TRAVEL_MM:.0f} mm).")
            return
        self._goto_absolute(self.home_mm + rel_mm, rel_mm, label)

    # -- internal: move to an absolute machine height ------------------------
    def _goto_absolute(self, abs_mm, rel_mm, label):
        if self._moving.is_set():
            print(f"[{label}] ignored - still moving")
            return
        target = clamp(abs_mm)  # physical safety clamp (0..MAX)
        delta = target - self.stepper.position_mm
        if abs(delta) < 1e-6:
            print(f"[{label}] already at {rel_mm:.1f} mm above base "
                  f"({target:.1f} mm absolute)")
            return
        self._moving.set()

        def run():
            try:
                self.stepper.move_mm(abs(delta), up=(delta > 0))
                self.stepper.position_mm = target  # snap to target, avoid drift
                print(f"[{label}] -> {rel_mm:.1f} mm above base "
                      f"({target:.1f} mm absolute)")
            finally:
                self._moving.clear()

        threading.Thread(target=run, daemon=True).start()

    # -- =x: set the base level (no motion), saved across restarts -----------
    def set_base(self, mm):
        if self._moving.is_set():
            print("[=] ignored - still moving")
            return
        mm = clamp(mm)
        self.stepper.position_mm = mm
        self.home_mm = mm
        save_base(mm)
        top = self.travel_above_base()
        print(f"[=] base level set to {mm:.3f} mm and saved. "
              f"You can now type 0..{top:.0f} mm above it. (no movement)")

    # -- s: stop now ---------------------------------------------------------
    def stop(self):
        print("[s] stop")
        self.stepper.cancel()

    # -- H: go to the saved base level (height 0 above base) -----------------
    def home(self):
        print(f"[H] going to base level {self.home_mm:.3f} mm")
        self.stepper.cancel()
        self._goto_absolute(self.home_mm, 0.0, label="H")

    # -- r: reset to 0 AND clear all settings --------------------------------
    def reset(self):
        print("[r] RESET - going to 0 and clearing saved base level")
        self.stepper.cancel()
        self.home_mm = 0.0
        clear_base()
        self._goto_absolute(0.0, 0.0, label="r")


def read_key():
    """Read a single keypress from the terminal (blocking, raw mode)."""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return ch


def run_typed_command(c, text):
    """Parse and execute a typed command line."""
    text = text.strip()
    if not text:
        return
    try:
        if text[0] == "=":
            c.set_base(float(text[1:].strip()))
        elif text[0] in "+-":
            print(f"[?] '{text}' looks like a jog. Type a height measured from "
                  f"the base (e.g. 25) instead.")
        else:
            c.goto_relative(float(text))
    except ValueError:
        print(f"[?] don't understand '{text}'. "
              f"Type a number 0..{config.MAX_TRAVEL_MM:.0f} (e.g. 25) or =10.")


def main():
    c = Controller()
    print("Ready.")
    print("  SPACE=+1mm   s=stop   H=home(base)   r=reset(0, clears base)   q=quit")
    print("  type a number + Enter = height ABOVE the base (0..%.0f mm at base 0)"
          % config.MAX_TRAVEL_MM)
    print("  =N to set & save the base level (then the typed range is 0..%.0f-N)."
          % config.MAX_TRAVEL_MM)
    buf = ""  # characters of a typed command in progress
    try:
        while True:
            key = read_key()

            # ----- single-key instant controls (only when not mid-typing) ---
            if not buf and key == " ":
                threading.Thread(target=c.step_up, daemon=True).start()
                continue
            if not buf and key in ("s", "S"):
                c.stop()
                continue
            if not buf and key in ("h", "H"):
                c.home()
                continue
            if not buf and key in ("r", "R"):
                c.reset()
                continue
            if not buf and key in ("q", "Q"):
                print("\nExiting.")
                break
            if key == "\x03":  # Ctrl-C always quits
                print("\nExiting.")
                break

            # ----- building a typed command ---------------------------------
            if key in ("\r", "\n"):            # Enter -> execute
                if buf:
                    print()                    # move to a fresh line
                    run_typed_command(c, buf)
                    buf = ""
            elif key in ("\x7f", "\b"):        # Backspace
                if buf:
                    buf = buf[:-1]
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
            elif not buf and key not in "0123456789=.":
                # a stray key that is neither an instant control nor the start
                # of a number -> ignore it, don't start a command buffer
                pass
            elif key.isprintable():
                buf += key
                sys.stdout.write(key)          # echo the character
                sys.stdout.flush()
    finally:
        c.stepper.cleanup()


if __name__ == "__main__":
    main()

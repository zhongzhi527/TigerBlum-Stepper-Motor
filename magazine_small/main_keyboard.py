#!/usr/bin/env python3
"""
Magazine controller driven by the KEYBOARD.
Uses lgpio for the stepper (works on Ubuntu and Raspberry Pi OS).

The plate moves and the side guides are fixed. Travel is limited to
MIN_TRAVEL_MM..MAX_TRAVEL_MM (0..50 mm) so the plate can never crash the guides.

INSTANT KEYS (single key, no Enter):
  SPACE : move the plate UP 1 mm (one press = one step)
  s     : stop any motion immediately
  r     : home the plate back to the home level (0 by default, or whatever =x set)
  q     : quit

TYPED COMMANDS (type the text, then press Enter):
  <any number 0..50>  go to that height in mm. 0 = base/home, 50 = max.
                      e.g. 25 (25 items), 7, 13, 50 ... any value in range.
  =10                 declare the CURRENT position to be 10 mm, without moving,
                      AND make 10 mm the new home. After this, 'r' returns to
                      10 mm instead of 0. (Use when the base starts at a custom
                      level.)

Typed commands begin with a digit or '='. The instant keys (SPACE/s/r/q) only
fire when you are NOT mid-typing. Digits you type are echoed; Backspace works.

Requires: sudo apt install -y python3-lgpio
Run:      python3 main_keyboard.py    (or: sudo python3 main_keyboard.py)
"""

import sys
import termios
import tty
import threading

import config
from stepper_lgpio import Stepper


def clamp(mm):
    """Keep a target height inside the allowed travel window."""
    return max(config.MIN_TRAVEL_MM, min(config.MAX_TRAVEL_MM, mm))


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self._moving = threading.Event()  # set while a move is in progress
        self.home_mm = 0.0  # where 'r' returns to; changed by '=x'

    # -- SPACE: one 1 mm step up ---------------------------------------------
    def step_up(self):
        self.goto(self.stepper.position_mm + config.STEP_UP_MM, label="SPACE")

    # -- go to an absolute height (used by typed numbers too) ----------------
    def goto(self, target_mm, label="GOTO"):
        if self._moving.is_set():
            print(f"[{label}] ignored - still moving")
            return
        target = clamp(target_mm)
        if target != target_mm:
            print(f"[{label}] {target_mm:.1f} mm is out of range "
                  f"({config.MIN_TRAVEL_MM:.0f}..{config.MAX_TRAVEL_MM:.0f}); "
                  f"clamped to {target:.1f} mm")
        delta = target - self.stepper.position_mm
        if abs(delta) < 1e-6:
            print(f"[{label}] already at {target:.3f} mm")
            return
        self._moving.set()

        def run():
            try:
                self.stepper.move_mm(abs(delta), up=(delta > 0))
                # snap tracked position to the commanded target (avoids drift)
                self.stepper.position_mm = target
                print(f"[{label}] -> {self.stepper.position_mm:.3f} mm")
            finally:
                self._moving.clear()

        threading.Thread(target=run, daemon=True).start()

    # -- =x: set current position AND the home level (no motion) -------------
    def set_position(self, mm):
        if self._moving.is_set():
            print("[set] ignored - still moving")
            return
        mm = clamp(mm)
        self.stepper.position_mm = mm
        self.home_mm = mm  # 'r' will now return here instead of 0
        print(f"[set] current position = {mm:.3f} mm; home (r) = {mm:.3f} mm "
              f"(no movement)")

    # -- s: stop now ---------------------------------------------------------
    def stop(self):
        print("[s] stop")
        self.stepper.cancel()

    # -- r: home to the set home level (0 by default, or whatever =x set) ----
    def reset(self):
        print(f"[r] homing to {self.home_mm:.3f} mm")
        self.stepper.cancel()
        self.goto(self.home_mm, label="r")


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
            c.set_position(float(text[1:].strip()))
        elif text[0] in "+-":
            # relative jog was removed; only absolute heights are accepted
            print(f"[?] '{text}' looks like a jog. Type an absolute height "
                  f"0..{config.MAX_TRAVEL_MM:.0f} instead (e.g. 25).")
        else:
            c.goto(float(text))
    except ValueError:
        print(f"[?] don't understand '{text}'. "
              f"Type a number 0..{config.MAX_TRAVEL_MM:.0f} (e.g. 25) or =10.")


def main():
    c = Controller()
    print("Ready.")
    print("  SPACE=+1mm   s=stop   r=home   q=quit")
    print("  type a number + Enter to go to that height (0..%.0f mm)"
          % config.MAX_TRAVEL_MM)
    print("  =N to set current height AND home level (r returns here).")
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

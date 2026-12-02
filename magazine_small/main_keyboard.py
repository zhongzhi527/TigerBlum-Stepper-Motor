#!/usr/bin/env python3
"""
Magazine controller driven by the KEYBOARD instead of physical buttons.
Uses lgpio for the stepper (works on Ubuntu and Raspberry Pi OS).

Keys (terminal must be focused):
  SPACE : move the tray UP 1 mm (one press = one step)   [was the green button]
  s     : stop any motion immediately                     [was the red button]
  r     : reset / home the tray back to 0                 [was the yellow button]
  q     : quit

No extra library needed - uses the standard termios/tty for single-key input.

Requires: sudo apt install -y python3-lgpio
Run:      python3 main_keyboard.py    (or: sudo python3 main_keyboard.py)
"""

import sys
import termios
import tty
import threading

import config
from stepper_lgpio import Stepper


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self._moving = threading.Event()  # set while a move is in progress

    # -- SPACE: one 1 mm step up ---------------------------------------------
    def step_up(self):
        if self._moving.is_set():
            print("[SPACE] ignored - still moving")
            return
        self._moving.set()
        try:
            moved = self.stepper.move_mm(config.STEP_UP_MM, up=True)
            print(f"[SPACE] +{moved:.3f} mm -> height {self.stepper.position_mm:.3f} mm")
        finally:
            self._moving.clear()

    # -- s: stop now ---------------------------------------------------------
    def stop(self):
        print("[s] stop")
        self.stepper.cancel()

    # -- r: home to 0 --------------------------------------------------------
    def reset(self):
        print("[r] homing to 0")
        self.stepper.cancel()
        threading.Thread(target=self._home, daemon=True).start()

    def _home(self):
        self._moving.set()
        try:
            if self.stepper.position_mm > 0:
                self.stepper.move_mm(self.stepper.position_mm, up=False)
            self.stepper.position_mm = 0.0
            print("[r] done, position = 0.0 mm")
        finally:
            self._moving.clear()


def read_key():
    """Read a single keypress from the terminal (blocking)."""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return ch


def main():
    c = Controller()
    print("Ready.  SPACE = +1 mm   s = stop   r = home   q = quit")
    try:
        while True:
            key = read_key()
            if key == " ":
                # run the move in a thread so 's' can still interrupt it
                threading.Thread(target=c.step_up, daemon=True).start()
            elif key.lower() == "s":
                c.stop()
            elif key.lower() == "r":
                c.reset()
            elif key.lower() == "q" or key == "\x03":  # q or Ctrl-C
                print("\nExiting.")
                break
    finally:
        c.stepper.cleanup()


if __name__ == "__main__":
    main()

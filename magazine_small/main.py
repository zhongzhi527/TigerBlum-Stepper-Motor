#!/usr/bin/env python3
"""
Magazine controller for a pick-and-place robot (RPi.GPIO version).

Behaviour:
  GREEN  (start) : move the tray UP by STEP_UP_MM (1 mm) once, each press.
  RED    (stop)  : immediately halt any motion in progress.
  YELLOW (reset) : stop and home the tray back to 0.

Each GREEN press = one 1 mm step up. Later, replace the button trigger with a
real robot signal by calling controller.step_up() on each pick.
"""

import time
import threading

import RPi.GPIO as GPIO

import config
from stepper import Stepper


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self._stop_flag = threading.Event()
        self._moving = threading.Event()  # set while a move is in progress

        GPIO.setup(config.BTN_START, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(config.BTN_RESET, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(config.BTN_STOP, GPIO.IN, pull_up_down=GPIO.PUD_UP)

        # Buttons are wired to GND, so pressed == falling edge.
        GPIO.add_event_detect(config.BTN_START, GPIO.FALLING,
                              callback=self._on_green, bouncetime=250)
        GPIO.add_event_detect(config.BTN_RESET, GPIO.FALLING,
                              callback=self._on_reset, bouncetime=250)
        GPIO.add_event_detect(config.BTN_STOP, GPIO.FALLING,
                              callback=self._on_stop, bouncetime=250)

    # -- GREEN: one 1 mm step up per press -----------------------------------
    def _on_green(self, _ch):
        if self._moving.is_set():
            print("[GREEN] ignored - still moving")
            return
        threading.Thread(target=self.step_up, daemon=True).start()

    def step_up(self):
        """Move the tray up by one step (STEP_UP_MM). One press = one step."""
        if self._moving.is_set():
            return
        self._moving.set()
        try:
            moved = self.stepper.move_mm(config.STEP_UP_MM, up=True)
            print(f"[GREEN] +{moved:.3f} mm -> height {self.stepper.position_mm:.3f} mm")
        finally:
            self._moving.clear()

    # -- RED: stop now -------------------------------------------------------
    def _on_stop(self, _ch):
        print("[RED] stop")
        self.stepper.cancel()

    # -- YELLOW: home to 0 ---------------------------------------------------
    def _on_reset(self, _ch):
        print("[YELLOW] homing to 0")
        self.stepper.cancel()
        threading.Thread(target=self._home, daemon=True).start()

    def _home(self):
        self._moving.set()
        try:
            if self.stepper.position_mm > 0:
                self.stepper.move_mm(self.stepper.position_mm, up=False)
            self.stepper.position_mm = 0.0
            print("[YELLOW] done, position = 0.0 mm")
        finally:
            self._moving.clear()

    # -- main loop -----------------------------------------------------------
    def run(self):
        print("Ready. GREEN = +1 mm per press   RED = stop   YELLOW = home.  Ctrl-C to quit.")
        try:
            while not self._stop_flag.is_set():
                time.sleep(0.05)
        except KeyboardInterrupt:
            print("\nExiting.")
        finally:
            self.stepper.cleanup()


if __name__ == "__main__":
    Controller().run()

#!/usr/bin/env python3
"""
Magazine controller using lgpio (works on Ubuntu AND Raspberry Pi OS).

Behaviour:
  GREEN  (start) : move the tray UP by STEP_UP_MM (1 mm) once, each press.
  RED    (stop)  : immediately halt any motion in progress.
  YELLOW (reset) : stop and home the tray back to 0.

Each GREEN press = one 1 mm step up. This stands in for "the robot took an
object"; later you can call controller.step_up() from a real robot signal.

Buttons are wired to GND and use lgpio's internal pull-up; pressed = falling edge.

Requires: sudo apt install -y python3-lgpio
"""

import time
import threading

import lgpio

import config
from stepper_lgpio import Stepper


DEBOUNCE_US = 250000  # 250 ms


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self._stop_flag = threading.Event()
        self._moving = threading.Event()  # set while a move is in progress

        # Reuse the same gpiochip handle the stepper opened.
        self._h = self.stepper._h

        for pin in (config.BTN_START, config.BTN_RESET, config.BTN_STOP):
            lgpio.gpio_claim_alert(self._h, pin, lgpio.FALLING_EDGE,
                                   lgpio.SET_PULL_UP)
            lgpio.gpio_set_debounce_micros(self._h, pin, DEBOUNCE_US)

        self._cb_start = lgpio.callback(self._h, config.BTN_START,
                                        lgpio.FALLING_EDGE, self._edge)
        self._cb_reset = lgpio.callback(self._h, config.BTN_RESET,
                                        lgpio.FALLING_EDGE, self._edge)
        self._cb_stop = lgpio.callback(self._h, config.BTN_STOP,
                                       lgpio.FALLING_EDGE, self._edge)

    # -- single edge handler dispatches by pin -------------------------------
    def _edge(self, chip, gpio, level, tick):
        if gpio == config.BTN_START:
            self._on_green()
        elif gpio == config.BTN_RESET:
            self._on_reset()
        elif gpio == config.BTN_STOP:
            self._on_stop()

    # -- GREEN: one 1 mm step up per press -----------------------------------
    def _on_green(self):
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
    def _on_stop(self):
        print("[RED] stop")
        self.stepper.cancel()

    # -- YELLOW: home to 0 ---------------------------------------------------
    def _on_reset(self):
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

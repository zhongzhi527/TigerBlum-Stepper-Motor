#!/usr/bin/env python3
"""
Magazine controller using lgpio (works on Ubuntu AND Raspberry Pi OS).

Same behaviour as main.py:
  GREEN  (start) : begin / resume cycling (+1 mm every CYCLE_SECONDS)
  YELLOW (reset) : stop and home the tray back to 0
  RED    (stop)  : halt motion immediately and pause

Buttons are wired to GND and use lgpio's internal pull-up; pressed = falling edge.

Requires: sudo apt install -y python3-lgpio
"""

import time
import threading

import lgpio

import config
from stepper_lgpio import Stepper


class State:
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"


DEBOUNCE_US = 250000  # 250 ms


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self.state = State.IDLE
        self._stop_flag = threading.Event()

        # Reuse the same gpiochip handle the stepper opened.
        self._h = self.stepper._h

        for pin in (config.BTN_START, config.BTN_RESET, config.BTN_STOP):
            # Input with internal pull-up; alert on falling edge (press).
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
            self._on_start()
        elif gpio == config.BTN_RESET:
            self._on_reset()
        elif gpio == config.BTN_STOP:
            self._on_stop()

    def _on_start(self):
        if self.state in (State.IDLE, State.PAUSED):
            print("[START] running")
            self.state = State.RUNNING

    def _on_stop(self):
        print("[STOP] halting")
        self.state = State.PAUSED
        self.stepper.cancel()

    def _on_reset(self):
        print("[RESET] homing to 0")
        self.state = State.PAUSED
        self.stepper.cancel()
        threading.Thread(target=self._home, daemon=True).start()

    def _home(self):
        if self.stepper.position_mm > 0:
            self.stepper.move_mm(self.stepper.position_mm, up=False)
        self.stepper.position_mm = 0.0
        self.state = State.IDLE
        print("[RESET] done, position = 0.0 mm, state = IDLE")

    # -- "robot took an object" ---------------------------------------------
    def on_object_removed(self):
        if self.state != State.RUNNING:
            return
        moved = self.stepper.move_mm(config.STEP_UP_MM, up=True)
        print(f"[MOVE] +{moved:.3f} mm -> height {self.stepper.position_mm:.3f} mm")

    def run_timer_demo(self):
        print("Ready. GREEN=start  YELLOW=reset  RED=stop.  Ctrl-C to quit.")
        last = time.time()
        try:
            while not self._stop_flag.is_set():
                if self.state == State.RUNNING and (time.time() - last) >= config.CYCLE_SECONDS:
                    self.on_object_removed()
                    last = time.time()
                time.sleep(0.02)
        except KeyboardInterrupt:
            print("\nExiting.")
        finally:
            self.stepper.cleanup()


if __name__ == "__main__":
    Controller().run_timer_demo()

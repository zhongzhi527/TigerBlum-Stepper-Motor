#!/usr/bin/env python3
"""
Magazine controller for a pick-and-place robot.

Behaviour
---------
The magazine holds objects. Each time an object is removed, the tray rises by
STEP_UP_MM (1 mm) so the next object is at the same pick height.

Until the robot is wired in, this runs in TIMER mode: it rises 1 mm every
CYCLE_SECONDS (3 s) to simulate the robot taking an object.

Buttons
-------
  GREEN  (start) : begin / resume cycling
  YELLOW (reset) : stop cycling and return the tray to 0 (home)
  RED    (stop)  : immediately halt motion and pause

State machine: IDLE -> RUNNING <-> PAUSED, RESET returns to home then IDLE.

Later, replace the timer trigger with a real signal from the robot (a GPIO
input edge, a serial message, etc.) by calling controller.on_object_removed().
"""

import time
import threading

import RPi.GPIO as GPIO

import config
from stepper import Stepper


class State:
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"


class Controller:
    def __init__(self):
        self.stepper = Stepper()
        self.state = State.IDLE
        self._stop_flag = threading.Event()

        GPIO.setup(config.BTN_START, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(config.BTN_RESET, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(config.BTN_STOP, GPIO.IN, pull_up_down=GPIO.PUD_UP)

        # Buttons are wired to GND, so pressed == falling edge.
        GPIO.add_event_detect(config.BTN_START, GPIO.FALLING,
                              callback=self._on_start, bouncetime=250)
        GPIO.add_event_detect(config.BTN_RESET, GPIO.FALLING,
                              callback=self._on_reset, bouncetime=250)
        GPIO.add_event_detect(config.BTN_STOP, GPIO.FALLING,
                              callback=self._on_stop, bouncetime=250)

    # -- button callbacks ----------------------------------------------------
    def _on_start(self, _ch):
        if self.state in (State.IDLE, State.PAUSED):
            print("[START] running")
            self.state = State.RUNNING

    def _on_stop(self, _ch):
        print("[STOP] halting")
        self.state = State.PAUSED
        self.stepper.cancel()  # interrupt any in-progress move

    def _on_reset(self, _ch):
        print("[RESET] homing to 0")
        self.state = State.PAUSED
        self.stepper.cancel()
        # Run the homing move off the callback thread.
        threading.Thread(target=self._home, daemon=True).start()

    def _home(self):
        if self.stepper.position_mm > 0:
            self.stepper.move_mm(self.stepper.position_mm, up=False)
        self.stepper.position_mm = 0.0
        self.state = State.IDLE
        print("[RESET] done, position = 0.0 mm, state = IDLE")

    # -- the event that means "robot took an object" -------------------------
    def on_object_removed(self):
        """Call this each time an object leaves the magazine."""
        if self.state != State.RUNNING:
            return
        moved = self.stepper.move_mm(config.STEP_UP_MM, up=True)
        print(f"[MOVE] +{moved:.3f} mm -> height {self.stepper.position_mm:.3f} mm")

    # -- demo loop -----------------------------------------------------------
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

"""
Low-level stepper driver wrapper for a STEP/DIR microstep driver.

Uses RPi.GPIO. Generates pulses on the PUL pin, sets direction on DIR,
and enables the driver via ENA. Motion is cancellable mid-move so the STOP
button can interrupt a move immediately.
"""

import time
import threading

import RPi.GPIO as GPIO

import config


class Stepper:
    def __init__(self):
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self.position_mm = 0.0  # tracked logical height of the magazine

        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(config.PUL_PIN, GPIO.OUT)
        GPIO.setup(config.DIR_PIN, GPIO.OUT)
        GPIO.setup(config.ENA_PIN, GPIO.OUT)

        self._write(config.PUL_PIN, False)
        self.set_direction(up=True)
        self.disable()

    # -- pin helpers ---------------------------------------------------------
    def _write(self, pin, logical_high):
        """Write a logical level, honouring ACTIVE_HIGH polarity."""
        level = logical_high if config.ACTIVE_HIGH else (not logical_high)
        GPIO.output(pin, GPIO.HIGH if level else GPIO.LOW)

    # -- driver enable -------------------------------------------------------
    def enable(self):
        on = not config.ENABLE_INVERTED
        self._write(config.ENA_PIN, on)
        time.sleep(0.01)  # let the driver wake up

    def disable(self):
        on = config.ENABLE_INVERTED
        self._write(config.ENA_PIN, on)

    # -- direction -----------------------------------------------------------
    def set_direction(self, up):
        want = up if config.UP_IS_HIGH else (not up)
        self._write(config.DIR_PIN, want)
        time.sleep(0.00001)  # DIR setup time before first pulse

    # -- motion --------------------------------------------------------------
    def cancel(self):
        """Request any in-progress move to stop as soon as possible."""
        self._cancel.set()

    def move_pulses(self, pulses, up):
        """Emit `pulses` step pulses. Returns pulses actually sent."""
        with self._lock:
            self._cancel.clear()
            self.set_direction(up)
            self.enable()
            sent = 0
            d = config.STEP_DELAY
            for _ in range(pulses):
                if self._cancel.is_set():
                    break
                GPIO.output(config.PUL_PIN, GPIO.HIGH if config.ACTIVE_HIGH else GPIO.LOW)
                time.sleep(d)
                GPIO.output(config.PUL_PIN, GPIO.LOW if config.ACTIVE_HIGH else GPIO.HIGH)
                time.sleep(d)
                sent += 1
            return sent

    def move_mm(self, mm, up=True):
        """Move the slider `mm` millimetres. Updates tracked position."""
        pulses = int(round(mm * config.PULSES_PER_MM))
        sent = self.move_pulses(pulses, up)
        moved = (sent / config.PULSES_PER_MM) * (1 if up else -1)
        self.position_mm += moved
        return moved

    def move_one_rev(self, up=True):
        """Move exactly one motor revolution. Use this to measure LEAD_MM."""
        return self.move_pulses(config.PULSES_PER_REV, up)

    def cleanup(self):
        self.disable()
        GPIO.cleanup()

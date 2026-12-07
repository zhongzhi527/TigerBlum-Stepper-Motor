"""
Low-level stepper driver wrapper using lgpio (works on Ubuntu AND Raspberry Pi OS).

Generates STEP pulses on PUL, sets DIR, and enables the driver via ENA.
Motion is cancellable mid-move so the STOP button interrupts immediately.

Requires: sudo apt install -y python3-lgpio   (package name on Ubuntu/Pi OS)
"""

import time
import threading

import lgpio

import config


class Stepper:
    def __init__(self):
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self.position_mm = 0.0

        # Open the default GPIO chip. On Pi 4 this is gpiochip0 for the 40-pin header.
        # On some Pi 5 / newer kernels the header is gpiochip4; change if needed.
        self._h = lgpio.gpiochip_open(0)

        for pin in (config.PUL_PIN, config.DIR_PIN, config.ENA_PIN):
            lgpio.gpio_claim_output(self._h, pin, 0)

        self._write(config.PUL_PIN, False)
        self.set_direction(up=True)
        self.disable()

    # -- pin helpers ---------------------------------------------------------
    def _write(self, pin, logical_high):
        level = logical_high if config.ACTIVE_HIGH else (not logical_high)
        lgpio.gpio_write(self._h, pin, 1 if level else 0)

    def _raw(self, pin, high):
        lgpio.gpio_write(self._h, pin, 1 if high else 0)

    # -- driver enable -------------------------------------------------------
    def enable(self):
        self._write(config.ENA_PIN, not config.ENABLE_INVERTED)
        time.sleep(0.01)

    def disable(self):
        self._write(config.ENA_PIN, config.ENABLE_INVERTED)

    # -- direction -----------------------------------------------------------
    def set_direction(self, up):
        want = up if config.UP_IS_HIGH else (not up)
        self._write(config.DIR_PIN, want)
        time.sleep(0.00001)

    # -- motion --------------------------------------------------------------
    def cancel(self):
        self._cancel.set()

    def _delay_for(self, i, pulses, accel, start_d, min_d):
        """Trapezoidal ramp: slow start -> fast cruise -> slow stop.

        Returns the half-pulse delay for pulse index i (0-based) of a move of
        `pulses` total. Linearly interpolates the delay over `accel` pulses at
        each end. For very short moves it ramps as far as it can and back.
        """
        if accel <= 0 or start_d <= min_d:
            return min_d
        # distance (in pulses) from the nearer end of the move
        from_end = min(i, pulses - 1 - i)
        if from_end >= accel:
            return min_d
        # fraction 0..1 through the ramp (0 = just started, 1 = at cruise)
        frac = from_end / accel
        return start_d + (min_d - start_d) * frac

    def move_pulses(self, pulses, up):
        with self._lock:
            self._cancel.clear()
            self.set_direction(up)
            self.enable()
            sent = 0
            pul_on = 1 if config.ACTIVE_HIGH else 0
            pul_off = 0 if config.ACTIVE_HIGH else 1

            # ramp parameters (fall back to a fixed delay if not configured)
            min_d = getattr(config, "MIN_DELAY", config.STEP_DELAY)
            start_d = getattr(config, "START_DELAY", min_d)
            accel = getattr(config, "ACCEL_STEPS", 0)

            for i in range(pulses):
                if self._cancel.is_set():
                    break
                d = self._delay_for(i, pulses, accel, start_d, min_d)
                lgpio.gpio_write(self._h, config.PUL_PIN, pul_on)
                time.sleep(d)
                lgpio.gpio_write(self._h, config.PUL_PIN, pul_off)
                time.sleep(d)
                sent += 1
            return sent

    def move_mm(self, mm, up=True):
        pulses = int(round(mm * config.PULSES_PER_MM))
        sent = self.move_pulses(pulses, up)
        moved = (sent / config.PULSES_PER_MM) * (1 if up else -1)
        self.position_mm += moved
        return moved

    def move_one_rev(self, up=True):
        return self.move_pulses(config.PULSES_PER_REV, up)

    def cleanup(self):
        self.disable()
        lgpio.gpiochip_close(self._h)

# TigerBlum-Stepper-Motor

Stepper-driven "magazine" for a pick-and-place robot. The tray rises 1 mm each
time an object is removed. Runs on a Raspberry Pi 4B with a STEP/DIR microstep
driver. Two motor variants, each in its own folder:

| Folder | Motor | Notes |
|--------|-------|-------|
| [`magazine_small/`](magazine_small/) | NEMA 11 `28H30H0604A2` (1.8°, 0.8 A, T-screw) | LEAD_MM = 6.0 (measured) |
| [`magazine_big/`](magazine_big/) | FUYU `FSL40E5010C7` NEMA 17 ball-screw actuator | LEAD_MM to be measured; higher current |

Both folders contain the same program; only `config.py`, the driver DIP-switch
settings, and the motor wiring colours differ. See each folder's `README.md`.

## Quick start (either folder)
```bash
sudo apt install -y python3-lgpio
cd magazine_small          # or magazine_big
python3 calibrate_lgpio.py # press 1 (hold), 2 (one rev -> measure LEAD_MM)
python3 main_keyboard.py   # SPACE=+1mm  s=stop  r=home  q=quit
```

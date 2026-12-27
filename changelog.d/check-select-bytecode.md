### Fixed

- The test of `check_select.py` passes where Python writes `__pycache__` beside the scripts, as on Linux. It failed the release CI of 1.0.90; the plugins themselves were not affected.

# PyInstaller runtime hook: runs in the frozen app before gui.py.
#
# The Windows build is windowed (console=False), so Python starts with
# sys.stdout and sys.stderr set to None. Dependencies write to them anyway:
# kokoro adds a loguru sink on sys.stderr at import (TypeError: Cannot log to
# objects of type 'NoneType'), and huggingface_hub/tqdm draw download progress
# bars on it. Point both at the null device so those writes go nowhere.
import os
import sys

for _name in ("stdout", "stderr"):
    if getattr(sys, _name) is None:
        setattr(sys, _name, open(os.devnull, "w", encoding="utf-8"))

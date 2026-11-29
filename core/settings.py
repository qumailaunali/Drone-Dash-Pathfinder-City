"""Player settings, saved to data/settings.json."""
import json
import os
import config as C


class Settings(dict):
    def __init__(self):
        super().__init__(C.DEFAULT_SETTINGS)
        try:
            with open(C.SETTINGS_FILE, encoding="utf-8") as f:
                saved = json.load(f)
            self.update({k: v for k, v in saved.items() if k in C.DEFAULT_SETTINGS})
        except (OSError, ValueError):
            pass

    def save(self):
        os.makedirs(C.DATA_DIR, exist_ok=True)
        with open(C.SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self, f, indent=2)

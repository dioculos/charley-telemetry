import json
import os
from pathlib import Path
from typing import Optional
from src.models import Config

CONFIG_DIR = Path("config")
CONFIG_FILE = CONFIG_DIR / "charley-config.json"

class ConfigManager:
    
    def __init__(self):
        CONFIG_DIR.mkdir(exist_ok=True)
        self._config: Optional[Config] = None
    
    def load_config(self) -> Config:
        if self._config is not None:
            return self._config
        
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                    self._config = Config(**data)
                    return self._config
            except Exception as e:
                print(f"Error loading config: {e}, using defaults")
                self._config = Config()
                return self._config
        else:
            self._config = Config()
            self.save_config(self._config)
            return self._config
    
    def save_config(self, config: Config):
        self._config = config
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config.model_dump(), f, indent=2)
    
    def update_config(self, **kwargs) -> Config:
        current = self.load_config()
        updated_data = current.model_dump()
        updated_data.update(kwargs)
        new_config = Config(**updated_data)
        self.save_config(new_config)
        return new_config
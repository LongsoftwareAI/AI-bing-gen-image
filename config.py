# Configuration handler for Bing Image Creator

import os
import yaml
from typing import List, Optional


class Config:
    """Configuration manager for the application."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> dict:
        """Load configuration from YAML file."""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def get_cookies(self) -> List[str]:
        """Get list of Bing cookies."""
        cookies = self.config.get('cookies', [])
        if isinstance(cookies, str):
            return [cookies]
        return cookies if cookies else []
    
    def get_output_folder(self) -> str:
        """Get output folder path."""
        return self.config.get('output_folder', 'output')
    
    def get_headless(self) -> bool:
        """Get headless mode setting."""
        return self.config.get('headless', True)


def load_prompts(prompts_file: str = "prompts.txt") -> List[str]:
    """Load prompts from a text file (one prompt per line)."""
    prompts = []
    if os.path.exists(prompts_file):
        with open(prompts_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    prompts.append(line)
    return prompts

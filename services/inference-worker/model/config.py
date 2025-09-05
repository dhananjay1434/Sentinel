import yaml
import os

def load_config():
    """Load model configuration from YAML file"""
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    with open(config_path) as file:
        config = yaml.safe_load(file)
    return config

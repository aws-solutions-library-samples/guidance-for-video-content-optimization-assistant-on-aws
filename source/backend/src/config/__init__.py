"""
Configuration management for the Video Engagement Optimizer.
"""

from .settings import settings, load_settings, get_bedrock_model_config

__all__ = [
    "settings",
    "load_settings",
    "get_bedrock_model_config"
]

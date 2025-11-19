"""
Configuration settings for the Video Engagement Optimizer backend.

Uses cloud-native configuration via environment variables and AWS Parameter Store.
"""

import os
import boto3
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and AWS Parameter Store.
    """
    
    # YouTube API Configuration
    youtube_api_key: str = Field(..., description="YouTube Data API v3 key")
    
    # AWS Configuration - let boto3 auto-detect region from execution context
    
    # Bedrock Model Configuration
    bedrock_model_id: str = Field(
        default="us.amazon.nova-pro-v1:0",
        description="Bedrock model ID for brand voice analysis"
    )
    
    # Analysis Configuration
    max_videos_to_analyze: int = Field(
        default=15,
        description="Maximum number of videos to analyze per channel"
    )
    analysis_timeout_seconds: int = Field(
        default=300,
        description="Timeout for brand voice analysis in seconds"
    )
    
    # DynamoDB Configuration
    brand_voice_table_name: Optional[str] = Field(
        default=None,
        description="DynamoDB table name for storing brand voice analyses"
    )
    user_sessions_table_name: Optional[str] = Field(
        default=None,
        description="DynamoDB table name for user sessions"
    )
    
    # Development/Testing Configuration
    enable_mock_data: bool = Field(
        default=False,
        description="Enable mock data for development/testing"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    
    class Config:
        case_sensitive = False


def load_settings() -> Settings:
    """
    Load settings from environment variables and AWS Parameter Store.
    
    Returns:
        Settings instance with configuration loaded
    """
    # Load base settings from environment
    settings = Settings()
    
    # Load additional configuration from Parameter Store if available
    try:
        _load_parameter_store_config(settings)
    except Exception as e:
        # Parameter Store is optional - log but don't fail
        import logging
        logging.getLogger(__name__).warning(f"Could not load Parameter Store config: {e}")
    
    return settings


def _load_parameter_store_config(settings: Settings) -> None:
    """
    Load configuration from AWS Parameter Store.
    
    Args:
        settings: Settings instance to update
    """
    try:
        ssm = boto3.client('ssm')  # Let boto3 auto-detect region
        
        # Get configuration path from environment
        project_name = os.getenv('PROJECT_NAME', 'video-engagement-optimizer')
        environment = os.getenv('ENVIRONMENT', 'dev')
        config_path = f"/{project_name}/{environment}/"
        
        # Retrieve parameters
        response = ssm.get_parameters_by_path(
            Path=config_path,
            Recursive=True,
            WithDecryption=True
        )
        
        # Update settings with parameter store values
        for param in response['Parameters']:
            param_name = param['Name'].replace(config_path, '').replace('-', '_')
            param_value = param['Value']
            
            # Map parameter names to settings attributes
            if hasattr(settings, param_name):
                # Convert string values to appropriate types
                current_value = getattr(settings, param_name)
                if isinstance(current_value, bool):
                    param_value = param_value.lower() in ('true', '1', 'yes')
                elif isinstance(current_value, int):
                    param_value = int(param_value)
                
                setattr(settings, param_name, param_value)
        
    except Exception as e:
        # Re-raise to be handled by caller
        raise


def get_bedrock_model_config() -> dict:
    """
    Get Bedrock model configuration for brand voice analysis.
    
    Returns:
        Dictionary with model configuration
    """
    settings = load_settings()
    return {
        "model_id": settings.bedrock_model_id,
        "max_tokens": 4000,
        "temperature": 0.1,  # Low temperature for consistent analysis
        "top_p": 0.9
    }


# Global settings instance
settings = load_settings()

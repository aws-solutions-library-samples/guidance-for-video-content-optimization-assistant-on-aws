"""
Security utilities for credential validation and protection.
"""

import re
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class SecurityValidator:
    """Utility class for security validation and credential protection."""
    
    # Patterns for detecting potentially exposed credentials
    CREDENTIAL_PATTERNS = {
        'aws_access_key': re.compile(r'AKIA[0-9A-Z]{16}'),
        'aws_secret_key': re.compile(r'[A-Za-z0-9/+=]{40}'),
        'youtube_api_key': re.compile(r'AIza[0-9A-Za-z_-]{35}'),
        'generic_api_key': re.compile(r'[a-zA-Z0-9]{32,}'),
    }
    
    @classmethod
    def validate_credential_format(cls, credential: str, credential_type: str) -> bool:
        """
        Validate credential format without exposing the actual value.
        
        Args:
            credential: The credential to validate
            credential_type: Type of credential (aws_access_key, youtube_api_key, etc.)
            
        Returns:
            True if format is valid, False otherwise
        """
        if not credential or not credential.strip():
            return False
        
        pattern = cls.CREDENTIAL_PATTERNS.get(credential_type)
        if pattern:
            return bool(pattern.match(credential.strip()))
        
        return len(credential.strip()) >= 16  # Minimum length check
    
    @classmethod
    def mask_credential(cls, credential: str, show_chars: int = 4) -> str:
        """
        Mask a credential for logging purposes.
        
        Args:
            credential: The credential to mask
            show_chars: Number of characters to show at the end
            
        Returns:
            Masked credential string
        """
        if not credential or len(credential) <= show_chars:
            return "***"
        
        return "*" * (len(credential) - show_chars) + credential[-show_chars:]
    
    @classmethod
    def scan_for_exposed_credentials(cls, text: str) -> Dict[str, list]:
        """
        Scan text for potentially exposed credentials.
        
        Args:
            text: Text to scan
            
        Returns:
            Dictionary of found credential types and their positions
        """
        findings = {}
        
        for cred_type, pattern in cls.CREDENTIAL_PATTERNS.items():
            matches = pattern.finditer(text)
            found_matches = []
            
            for match in matches:
                found_matches.append({
                    'start': match.start(),
                    'end': match.end(),
                    'masked_value': cls.mask_credential(match.group())
                })
            
            if found_matches:
                findings[cred_type] = found_matches
        
        return findings
    
    @classmethod
    def log_credential_usage(cls, credential_type: str, masked_credential: str, context: str = ""):
        """
        Log credential usage for audit purposes.
        
        Args:
            credential_type: Type of credential being used
            masked_credential: Masked version of the credential
            context: Additional context for the usage
        """
        logger.info(
            "Credential usage",
            credential_type=credential_type,
            masked_credential=masked_credential,
            context=context
        )
    
    @classmethod
    def validate_environment_security(cls, env_vars: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate environment variables for security issues.
        
        Args:
            env_vars: Dictionary of environment variables
            
        Returns:
            Dictionary with validation results and recommendations
        """
        results = {
            'secure': True,
            'warnings': [],
            'errors': [],
            'recommendations': []
        }
        
        # Check for common security issues
        sensitive_vars = ['YOUTUBE_API_KEY', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']
        
        for var_name in sensitive_vars:
            if var_name in env_vars:
                value = env_vars[var_name]
                
                # Check if it looks like a placeholder
                if value in ['your_api_key_here', 'your_aws_access_key_id', 'your_aws_secret_access_key']:
                    results['errors'].append(f"{var_name} contains placeholder value")
                    results['secure'] = False
                
                # Check format
                if var_name == 'YOUTUBE_API_KEY' and not cls.validate_credential_format(value, 'youtube_api_key'):
                    results['warnings'].append(f"{var_name} format may be invalid")
                
                if var_name == 'AWS_ACCESS_KEY_ID' and not cls.validate_credential_format(value, 'aws_access_key'):
                    results['warnings'].append(f"{var_name} format may be invalid")
        
        # Check for AWS credentials in environment (recommend IAM roles)
        if 'AWS_ACCESS_KEY_ID' in env_vars and 'AWS_SECRET_ACCESS_KEY' in env_vars:
            results['recommendations'].append(
                "Consider using IAM roles instead of hardcoded AWS credentials for production"
            )
        
        return results


def sanitize_log_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize data for logging by masking sensitive fields.
    
    Args:
        data: Dictionary containing potentially sensitive data
        
    Returns:
        Sanitized dictionary safe for logging
    """
    sensitive_keys = {
        'api_key', 'password', 'secret', 'token', 'credential',
        'youtube_api_key', 'aws_access_key_id', 'aws_secret_access_key'
    }
    
    sanitized = {}
    
    for key, value in data.items():
        key_lower = key.lower()
        
        # Check if key contains sensitive information
        if any(sensitive_key in key_lower for sensitive_key in sensitive_keys):
            sanitized[key] = SecurityValidator.mask_credential(str(value))
        else:
            sanitized[key] = value
    
    return sanitized

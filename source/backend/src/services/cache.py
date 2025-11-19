"""
DynamoDB-based cache for YouTube API responses.
"""

import json
import os
from datetime import datetime, timedelta
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError


class DynamoDBCache:
    """DynamoDB-based cache with TTL support."""
    
    def __init__(self, table_name: str = 'youtube-api-cache', region: Optional[str] = None):
        """
        Initialize DynamoDB cache.
        
        Args:
            table_name: Name of DynamoDB table for cache
            region: AWS region (auto-detected by boto3 in cloud environments)
        """
        self.table_name = table_name
        
        try:
            # Let boto3 auto-detect region from execution context
            self.dynamodb = boto3.resource('dynamodb')
            self.table = self.dynamodb.Table(table_name)
        except Exception as e:
            print(f"Warning: DynamoDB cache initialization failed: {e}")
            self.table = None
    
    def get(self, cache_key: str) -> Optional[Any]:
        """
        Get cached value if not expired.
        
        Args:
            cache_key: Unique cache key
            
        Returns:
            Cached value if found and not expired, None otherwise
        """
        if not self.table:
            return None
            
        try:
            response = self.table.get_item(Key={'cache_key': cache_key})
            
            if 'Item' not in response:
                return None
            
            item = response['Item']
            
            # Check if expired
            expires_at = datetime.fromisoformat(item['expires_at'].replace('Z', '+00:00'))
            if datetime.utcnow().replace(tzinfo=expires_at.tzinfo) > expires_at:
                # Expired - delete it
                self._delete(cache_key)
                return None
            
            # Return cached data
            return json.loads(item['data'])
            
        except Exception as e:
            print(f"Cache get error for key {cache_key}: {e}")
            return None
    
    def set(self, cache_key: str, value: Any, ttl_seconds: int) -> bool:
        """
        Store value in cache with TTL.
        
        Args:
            cache_key: Unique cache key
            value: Value to cache (must be JSON serializable)
            ttl_seconds: Time to live in seconds
            
        Returns:
            True if stored successfully, False otherwise
        """
        if not self.table:
            return False
            
        try:
            now = datetime.utcnow()
            expires_at = now + timedelta(seconds=ttl_seconds)
            
            item = {
                'cache_key': cache_key,
                'data': json.dumps(value, default=str),  # Handle datetime serialization
                'created_at': now.isoformat() + 'Z',
                'expires_at': expires_at.isoformat() + 'Z',
                'ttl_seconds': ttl_seconds
            }
            
            self.table.put_item(Item=item)
            return True
            
        except Exception as e:
            print(f"Cache set error for key {cache_key}: {e}")
            return False
    
    def _delete(self, cache_key: str) -> bool:
        """Delete cache entry."""
        if not self.table:
            return False
            
        try:
            self.table.delete_item(Key={'cache_key': cache_key})
            return True
        except Exception as e:
            print(f"Cache delete error for key {cache_key}: {e}")
            return False
    
    def clear_all(self) -> bool:
        """Clear all cache entries (for testing)."""
        if not self.table:
            return False
            
        try:
            # Scan and delete all items
            response = self.table.scan()
            for item in response.get('Items', []):
                self.table.delete_item(Key={'cache_key': item['cache_key']})
            return True
        except Exception as e:
            print(f"Cache clear error: {e}")
            return False
    
    def stats(self) -> dict:
        """Get cache statistics."""
        if not self.table:
            return {'error': 'Cache not available'}
            
        try:
            response = self.table.scan()
            items = response.get('Items', [])
            
            now = datetime.utcnow()
            active_count = 0
            expired_count = 0
            
            for item in items:
                expires_at = datetime.fromisoformat(item['expires_at'].replace('Z', '+00:00'))
                if now.replace(tzinfo=expires_at.tzinfo) <= expires_at:
                    active_count += 1
                else:
                    expired_count += 1
            
            return {
                'total_items': len(items),
                'active_items': active_count,
                'expired_items': expired_count,
                'table_name': self.table_name
            }
        except Exception as e:
            return {'error': str(e)}


class MockCache:
    """Mock cache for testing."""
    
    def __init__(self):
        self.data = {}
        self.get_call_count = 0
        self.set_call_count = 0
    
    def get(self, cache_key: str) -> Optional[Any]:
        self.get_call_count += 1
        return self.data.get(cache_key)
    
    def set(self, cache_key: str, value: Any, ttl_seconds: int) -> bool:
        self.set_call_count += 1
        self.data[cache_key] = value
        return True
    
    def clear_all(self) -> bool:
        self.data.clear()
        return True
    
    def stats(self) -> dict:
        return {
            'total_items': len(self.data),
            'get_calls': self.get_call_count,
            'set_calls': self.set_call_count
        }

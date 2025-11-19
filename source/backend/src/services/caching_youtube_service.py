"""
Caching wrapper for YouTubeService to reduce API quota usage.
"""

import hashlib
from typing import List, Optional, Tuple

from .cache import DynamoDBCache
from .youtube_service import YouTubeService, YouTubeChannelInfo, YouTubeVideoInfo


class CachingYouTubeService:
    """
    Caching wrapper for YouTubeService that stores results in DynamoDB.
    
    Cache TTL Strategy:
    - Channel info: 1 week (604800s) - subscriber counts change slowly
    - All videos lightweight: 1 week (604800s) - rankings stabilize
    - Recent videos: 3 days (259200s) - balance freshness vs efficiency  
    - Video details: 30 days (2592000s) - rarely change after publication
    """
    
    # Cache TTL constants (in seconds)
    TTL_CHANNEL_INFO = 604800      # 1 week
    TTL_ALL_VIDEOS = 604800        # 1 week  
    TTL_RECENT_VIDEOS = 259200     # 3 days
    TTL_VIDEO_DETAILS = 2592000    # 30 days
    
    def __init__(self, youtube_service: YouTubeService, cache: Optional[DynamoDBCache] = None):
        """
        Initialize caching wrapper.
        
        Args:
            youtube_service: YouTubeService instance to wrap
            cache: Cache backend (defaults to DynamoDBCache)
        """
        self.youtube_service = youtube_service
        self.cache = cache or DynamoDBCache()
    
    def _make_cache_key(self, method: str, *args, **kwargs) -> str:
        """Create consistent cache key from method and parameters."""
        # Normalize parameters for consistent keys
        params = []
        for arg in args:
            params.append(str(arg).lower().strip('@'))
        for key, value in sorted(kwargs.items()):
            params.append(f"{key}={value}")
        
        param_str = "|".join(params)
        # Hash long parameter strings to keep keys manageable
        if len(param_str) > 100:
            param_hash = hashlib.md5(param_str.encode(), usedforsecurity=False).hexdigest()[:16]  # nosec B324
            return f"youtube:{method}:{param_hash}"
        else:
            return f"youtube:{method}:{param_str}"
    
    def get_channel_by_name(self, channel_name: str) -> Optional[YouTubeChannelInfo]:
        """
        Get channel information with caching.
        
        Args:
            channel_name: YouTube channel name
            
        Returns:
            YouTubeChannelInfo if found, None otherwise
        """
        cache_key = self._make_cache_key('get_channel_by_name', channel_name)
        
        # Try cache first
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            print(f"Cache hit for channel: {channel_name}")
            # Reconstruct YouTubeChannelInfo from cached dict
            return YouTubeChannelInfo(**cached_result)
        
        # Cache miss - call API
        print(f"Cache miss for channel: {channel_name}, calling YouTube API")
        result = self.youtube_service.get_channel_by_name(channel_name)
        
        # Cache the result if successful
        if result is not None:
            # Convert to dict for JSON serialization
            result_dict = {
                'channel_id': result.channel_id,
                'channel_name': result.channel_name,
                'subscriber_count': result.subscriber_count,
                'video_count': result.video_count,
                'view_count': result.view_count,
                'description': result.description,
                'created_at': result.created_at.isoformat() if result.created_at else None
            }
            self.cache.set(cache_key, result_dict, self.TTL_CHANNEL_INFO)
        
        return result
    
    def get_all_videos_lightweight(self, channel_id: str) -> List[YouTubeVideoInfo]:
        """
        Get all videos lightweight data with caching.
        
        Args:
            channel_id: YouTube channel ID
            
        Returns:
            List of YouTubeVideoInfo objects
        """
        cache_key = self._make_cache_key('get_all_videos_lightweight', channel_id)
        
        # Try cache first
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            print(f"Cache hit for all videos: {channel_id}")
            # Reconstruct YouTubeVideoInfo objects from cached dicts
            return [YouTubeVideoInfo(**video_dict) for video_dict in cached_result]
        
        # Cache miss - call API
        print(f"Cache miss for all videos: {channel_id}, calling YouTube API")
        result = self.youtube_service.get_all_videos_lightweight(channel_id)
        
        # Cache the result
        if result:
            # Convert to list of dicts for JSON serialization
            result_dicts = []
            for video in result:
                video_dict = {
                    'video_id': video.video_id,
                    'title': video.title,
                    'description': video.description,
                    'published_at': video.published_at.isoformat() if video.published_at else None,
                    'view_count': video.view_count,
                    'like_count': video.like_count,
                    'comment_count': video.comment_count,
                    'duration': video.duration,
                    'thumbnail_url': video.thumbnail_url,
                    'engagement_rate': video.engagement_rate
                }
                result_dicts.append(video_dict)
            
            self.cache.set(cache_key, result_dicts, self.TTL_ALL_VIDEOS)
        
        return result
    
    def get_top_bottom_performers(self, channel_id: str) -> Tuple[List[YouTubeVideoInfo], List[YouTubeVideoInfo]]:
        """
        Get top/bottom performers with caching.
        
        Args:
            channel_id: YouTube channel ID
            
        Returns:
            Tuple of (top_performers, bottom_performers)
        """
        cache_key = self._make_cache_key('get_top_bottom_performers', channel_id)
        
        # Try cache first
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            print(f"Cache hit for top/bottom performers: {channel_id}")
            # Reconstruct from cached data
            top_dicts, bottom_dicts = cached_result['top'], cached_result['bottom']
            top_performers = [YouTubeVideoInfo(**video_dict) for video_dict in top_dicts]
            bottom_performers = [YouTubeVideoInfo(**video_dict) for video_dict in bottom_dicts]
            return top_performers, bottom_performers
        
        # Cache miss - call API
        print(f"Cache miss for top/bottom performers: {channel_id}, calling YouTube API")
        top_performers, bottom_performers = self.youtube_service.get_top_bottom_performers(channel_id)
        
        # Cache the result
        if top_performers and bottom_performers:
            # Convert to dicts for JSON serialization
            top_dicts = []
            bottom_dicts = []
            
            for video in top_performers:
                video_dict = {
                    'video_id': video.video_id,
                    'title': video.title,
                    'description': video.description,
                    'published_at': video.published_at.isoformat() if video.published_at else None,
                    'view_count': video.view_count,
                    'like_count': video.like_count,
                    'comment_count': video.comment_count,
                    'duration': video.duration,
                    'thumbnail_url': video.thumbnail_url,
                    'engagement_rate': video.engagement_rate
                }
                top_dicts.append(video_dict)
            
            for video in bottom_performers:
                video_dict = {
                    'video_id': video.video_id,
                    'title': video.title,
                    'description': video.description,
                    'published_at': video.published_at.isoformat() if video.published_at else None,
                    'view_count': video.view_count,
                    'like_count': video.like_count,
                    'comment_count': video.comment_count,
                    'duration': video.duration,
                    'thumbnail_url': video.thumbnail_url,
                    'engagement_rate': video.engagement_rate
                }
                bottom_dicts.append(video_dict)
            
            cache_data = {'top': top_dicts, 'bottom': bottom_dicts}
            self.cache.set(cache_key, cache_data, self.TTL_ALL_VIDEOS)
        
        return top_performers, bottom_performers
    
    def get_recent_videos(self, channel_id: str, max_results: int = 15) -> List[YouTubeVideoInfo]:
        """
        Get recent videos with caching.
        
        Args:
            channel_id: YouTube channel ID
            max_results: Maximum number of videos to return
            
        Returns:
            List of YouTubeVideoInfo objects
        """
        cache_key = self._make_cache_key('get_recent_videos', channel_id, max_results=max_results)
        
        # Try cache first
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            print(f"Cache hit for recent videos: {channel_id} (max_results={max_results})")
            # Reconstruct YouTubeVideoInfo objects from cached dicts
            return [YouTubeVideoInfo(**video_dict) for video_dict in cached_result]
        
        # Cache miss - call API
        print(f"Cache miss for recent videos: {channel_id} (max_results={max_results}), calling YouTube API")
        result = self.youtube_service.get_recent_videos(channel_id, max_results)
        
        # Cache the result
        if result:
            # Convert to list of dicts for JSON serialization
            result_dicts = []
            for video in result:
                video_dict = {
                    'video_id': video.video_id,
                    'title': video.title,
                    'description': video.description,
                    'published_at': video.published_at.isoformat() if video.published_at else None,
                    'view_count': video.view_count,
                    'like_count': video.like_count,
                    'comment_count': video.comment_count,
                    'duration': video.duration,
                    'thumbnail_url': video.thumbnail_url,
                    'engagement_rate': video.engagement_rate
                }
                result_dicts.append(video_dict)
            
            self.cache.set(cache_key, result_dicts, self.TTL_RECENT_VIDEOS)
        
        return result
    
    def clear_cache(self) -> bool:
        """Clear all cached data."""
        return self.cache.clear_all()
    
    def cache_stats(self) -> dict:
        """Get cache statistics."""
        return self.cache.stats()

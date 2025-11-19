"""
YouTube Data API integration service.

Provides functionality to fetch YouTube channel and video data for brand voice analysis.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from models.brand_voice import YouTubeChannelInfo, YouTubeVideoInfo
from typing import Tuple

logger = logging.getLogger(__name__)


class YouTubeAPIError(Exception):
    """Exception raised for YouTube API errors."""
    
    def __init__(self, message: str, status_code: Optional[int] = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class YouTubeService:
    """
    Service for interacting with the YouTube Data API v3.
    
    Provides methods to fetch channel information and video data for brand voice analysis.
    """
    
    def __init__(self, api_key: str):
        """
        Initialize the YouTube service.
        
        Args:
            api_key: YouTube Data API v3 key
            
        Raises:
            ValueError: If api_key is empty or None
        """
        if not api_key or not api_key.strip():
            raise ValueError("YouTube API key cannot be empty")
            
        self.api_key = api_key.strip()
        self._youtube = None
    
    @property
    def youtube(self):
        """Lazy initialization of YouTube API client."""
        if self._youtube is None:
            try:
                self._youtube = build('youtube', 'v3', developerKey=self.api_key)
            except Exception as e:
                # Log the full error for debugging but don't expose internal details
                logger.warning(f"Failed to initialize YouTube API client: {e}")
                raise YouTubeAPIError("Failed to initialize YouTube API client")
        return self._youtube
    
    def get_channel_by_name(self, channel_name: str) -> Optional[YouTubeChannelInfo]:
        """
        Get channel information by channel name.
        
        Args:
            channel_name: Name of the YouTube channel to search for
            
        Returns:
            YouTubeChannelInfo object if channel found, None otherwise
            
        Raises:
            YouTubeAPIError: If API request fails
        """
        if not channel_name or not channel_name.strip():
            raise ValueError("Channel name cannot be empty")
            
        channel_name = channel_name.strip()
        
        try:
            # First, search for the channel by name
            search_response = self.youtube.search().list(
                q=channel_name,
                type='channel',
                part='id,snippet',
                maxResults=1
            ).execute()
            
            if not search_response.get('items'):
                logger.info(f"No channel found for name: {channel_name}")
                return None
            
            # Get the channel ID from search results
            channel_item = search_response['items'][0]
            channel_id = channel_item['id']['channelId']
            
            # Get detailed channel information
            channels_response = self.youtube.channels().list(
                id=channel_id,
                part='snippet,statistics'
            ).execute()
            
            if not channels_response.get('items'):
                logger.warning(f"Channel details not found for ID: {channel_id}")
                return None
            
            channel_data = channels_response['items'][0]
            snippet = channel_data['snippet']
            statistics = channel_data.get('statistics', {})
            
            # Parse the published date
            published_at = None
            if 'publishedAt' in snippet:
                try:
                    published_at = datetime.fromisoformat(
                        snippet['publishedAt'].replace('Z', '+00:00')
                    )
                except ValueError:
                    logger.warning(f"Could not parse publishedAt: {snippet['publishedAt']}")
            
            return YouTubeChannelInfo(
                channel_id=channel_id,
                channel_name=snippet['title'],
                subscriber_count=int(statistics.get('subscriberCount', 0)) if statistics.get('subscriberCount') else None,
                video_count=int(statistics.get('videoCount', 0)) if statistics.get('videoCount') else None,
                view_count=int(statistics.get('viewCount', 0)) if statistics.get('viewCount') else None,
                description=snippet.get('description'),
                created_at=published_at
            )
            
        except HttpError as e:
            error_details = e.error_details[0] if e.error_details else {}
            error_message = error_details.get('message', str(e))
            raise YouTubeAPIError(f"YouTube API error: {error_message}", e.resp.status)
        except Exception as e:
            # Log the full error for debugging but don't expose internal details
            logger.error(f"Unexpected error fetching channel {channel_name}: {e}")
            raise YouTubeAPIError("Failed to fetch channel information")
    
    def get_all_videos_lightweight(self, channel_id: str, max_videos: int = 500) -> List[YouTubeVideoInfo]:
        """
        Get lightweight data for videos from a channel for performance ranking.
        
        Only fetches basic metrics (views, likes, comments, published_at) to identify
        top/bottom performers efficiently. Limited to prevent resource exhaustion.
        Filters to videos from the last 6 months to focus on current brand voice.
        
        Args:
            channel_id: YouTube channel ID
            max_videos: Maximum number of videos to fetch (default: 500, max: 1000)
            
        Returns:
            List of YouTubeVideoInfo objects with basic metrics only (last 6 months)
            
        Raises:
            YouTubeAPIError: If API request fails
            ValueError: If max_videos exceeds safety limit
        """
        if not channel_id or not channel_id.strip():
            raise ValueError("Channel ID cannot be empty")
        
        # Security: Enforce maximum limit to prevent DoS
        if max_videos > 1000:
            raise ValueError("max_videos cannot exceed 1000 for security reasons")
        
        # Calculate 6 months ago for date filtering
        six_months_ago = datetime.now(timezone.utc) - timedelta(days=180)
        
        try:
            all_videos = []
            next_page_token = None
            pages_fetched = 0
            max_pages = (max_videos // 50) + 1  # 50 videos per page
            
            while pages_fetched < max_pages:
                # Search for videos from the channel
                search_params = {
                    'channelId': channel_id,
                    'type': 'video',
                    'part': 'id',
                    'order': 'date',
                    'maxResults': min(50, max_videos - len(all_videos))  # Don't exceed limit
                }
                
                if next_page_token:
                    search_params['pageToken'] = next_page_token
                
                search_response = self.youtube.search().list(**search_params).execute()
                
                if not search_response.get('items'):
                    break
                
                # Extract video IDs
                video_ids = [item['id']['videoId'] for item in search_response['items']]
                
                # Get basic video statistics
                videos_response = self.youtube.videos().list(
                    id=','.join(video_ids),
                    part='snippet,statistics'
                ).execute()
                
                for video_data in videos_response.get('items', []):
                    if len(all_videos) >= max_videos:
                        break
                        
                    snippet = video_data['snippet']
                    statistics = video_data.get('statistics', {})
                    
                    # Parse the published date
                    published_at = None
                    if 'publishedAt' in snippet:
                        try:
                            published_at = datetime.fromisoformat(
                                snippet['publishedAt'].replace('Z', '+00:00')
                            )
                        except ValueError:
                            continue
                    
                    # Filter to videos from last 6 months only
                    if published_at and published_at < six_months_ago:
                        continue
                    
                    # Calculate engagement rate
                    view_count = int(statistics.get('viewCount', 0)) if statistics.get('viewCount') else 0
                    like_count = int(statistics.get('likeCount', 0)) if statistics.get('likeCount') else 0
                    comment_count = int(statistics.get('commentCount', 0)) if statistics.get('commentCount') else 0
                    engagement_rate = ((like_count + comment_count) / view_count * 100) if view_count > 0 else 0
                    
                    video_info = YouTubeVideoInfo(
                        video_id=video_data['id'],
                        title=snippet['title'],
                        published_at=published_at,
                        view_count=view_count,
                        like_count=like_count,
                        comment_count=comment_count,
                        engagement_rate=engagement_rate,
                        # Lightweight - skip description, tags, thumbnail_url, duration
                    )
                    all_videos.append(video_info)
                
                # Check for next page and limits
                next_page_token = search_response.get('nextPageToken')
                pages_fetched += 1
                
                if not next_page_token or len(all_videos) >= max_videos:
                    break
            
            logger.info(f"Retrieved {len(all_videos)} videos (lightweight, last 6 months) for channel {channel_id}")
            return all_videos
            
        except HttpError as e:
            error_details = e.error_details[0] if e.error_details else {}
            error_message = error_details.get('message', str(e))
            raise YouTubeAPIError(f"YouTube API error: {error_message}", e.resp.status)
        except Exception as e:
            # Log the full error for debugging but don't expose internal details
            logger.error(f"Unexpected error fetching videos for channel {channel_id}: {e}")
            raise YouTubeAPIError("Failed to fetch channel videos")
    
    def get_top_bottom_performers(self, channel_id: str) -> Tuple[List[YouTubeVideoInfo], List[YouTubeVideoInfo]]:
        """
        Get top 5 and bottom 5 performing videos from a channel.
        
        Uses two-phase approach:
        1. Get lightweight data for ALL videos to rank by engagement
        2. Get full details for top/bottom performers only
        
        Args:
            channel_id: YouTube channel ID
            
        Returns:
            Tuple of (top_performers, bottom_performers) with full video details
            
        Raises:
            YouTubeAPIError: If API request fails
        """
        # Phase 1: Get lightweight data for all videos
        all_videos = self.get_all_videos_lightweight(channel_id)
        
        # Filter videos with valid metrics
        valid_videos = [
            v for v in all_videos 
            if v.view_count and v.view_count > 0 and v.engagement_rate is not None
        ]
        
        if len(valid_videos) < 10:
            raise ValueError(f"Need at least 10 videos with valid metrics, found {len(valid_videos)}")
        
        # Sort by engagement rate
        sorted_videos = sorted(valid_videos, key=lambda x: x.engagement_rate, reverse=True)
        
        # Get top 5 and bottom 5 video IDs
        top_video_ids = [v.video_id for v in sorted_videos[:5]]
        bottom_video_ids = [v.video_id for v in sorted_videos[-5:]]
        
        # Phase 2: Get full details for top/bottom performers
        top_performers = self._get_videos_full_details(top_video_ids)
        bottom_performers = self._get_videos_full_details(bottom_video_ids)
        
        logger.info(f"Retrieved top/bottom performers from {len(all_videos)} total videos for channel {channel_id}")
        return top_performers, bottom_performers
    
    def _get_videos_full_details(self, video_ids: List[str]) -> List[YouTubeVideoInfo]:
        """
        Get full video details for specific video IDs.
        
        Args:
            video_ids: List of YouTube video IDs
            
        Returns:
            List of YouTubeVideoInfo objects with full details
        """
        try:
            videos_response = self.youtube.videos().list(
                id=','.join(video_ids),
                part='snippet,statistics,contentDetails'
            ).execute()
            
            videos = []
            for video_data in videos_response.get('items', []):
                snippet = video_data['snippet']
                statistics = video_data.get('statistics', {})
                content_details = video_data.get('contentDetails', {})
                
                # Parse the published date
                published_at = None
                if 'publishedAt' in snippet:
                    try:
                        published_at = datetime.fromisoformat(
                            snippet['publishedAt'].replace('Z', '+00:00')
                        )
                    except ValueError:
                        continue
                
                # Calculate engagement rate
                view_count = int(statistics.get('viewCount', 0)) if statistics.get('viewCount') else 0
                like_count = int(statistics.get('likeCount', 0)) if statistics.get('likeCount') else 0
                comment_count = int(statistics.get('commentCount', 0)) if statistics.get('commentCount') else 0
                engagement_rate = ((like_count + comment_count) / view_count * 100) if view_count > 0 else 0
                
                # Get thumbnail URL
                thumbnail_url = snippet.get('thumbnails', {}).get('high', {}).get('url', '')
                
                video_info = YouTubeVideoInfo(
                    video_id=video_data['id'],
                    title=snippet['title'],
                    published_at=published_at,
                    description=snippet.get('description'),
                    view_count=view_count,
                    like_count=like_count,
                    comment_count=comment_count,
                    duration=content_details.get('duration'),
                    tags=snippet.get('tags', []),
                    thumbnail_url=thumbnail_url,
                    engagement_rate=engagement_rate
                )
                videos.append(video_info)
            
            return videos
            
        except HttpError as e:
            error_details = e.error_details[0] if e.error_details else {}
            error_message = error_details.get('message', str(e))
            raise YouTubeAPIError(f"YouTube API error: {error_message}", e.resp.status)
        except Exception as e:
            raise YouTubeAPIError(f"Unexpected error fetching video details: {e}")
    
    def get_recent_videos(self, channel_id: str, max_results: int = 15) -> List[YouTubeVideoInfo]:
        """
        Get recent videos from a channel.
        
        Args:
            channel_id: YouTube channel ID
            max_results: Maximum number of videos to return (default: 15)
            
        Returns:
            List of YouTubeVideoInfo objects
            
        Raises:
            YouTubeAPIError: If API request fails
        """
        if not channel_id or not channel_id.strip():
            raise ValueError("Channel ID cannot be empty")
            
        if max_results <= 0 or max_results > 50:
            raise ValueError("max_results must be between 1 and 50")
        
        try:
            # Search for recent videos from the channel
            search_response = self.youtube.search().list(
                channelId=channel_id,
                type='video',
                part='id,snippet',
                order='date',
                maxResults=max_results
            ).execute()
            
            if not search_response.get('items'):
                logger.info(f"No videos found for channel: {channel_id}")
                return []
            
            # Extract video IDs
            video_ids = [item['id']['videoId'] for item in search_response['items']]
            
            # Get detailed video information
            videos_response = self.youtube.videos().list(
                id=','.join(video_ids),
                part='snippet,statistics,contentDetails'
            ).execute()
            
            videos = []
            for video_data in videos_response.get('items', []):
                snippet = video_data['snippet']
                statistics = video_data.get('statistics', {})
                content_details = video_data.get('contentDetails', {})
                
                # Parse the published date
                published_at = None
                if 'publishedAt' in snippet:
                    try:
                        published_at = datetime.fromisoformat(
                            snippet['publishedAt'].replace('Z', '+00:00')
                        )
                    except ValueError:
                        logger.warning(f"Could not parse publishedAt: {snippet['publishedAt']}")
                        continue
                
                # Calculate engagement rate
                view_count = int(statistics.get('viewCount', 0)) if statistics.get('viewCount') else 0
                like_count = int(statistics.get('likeCount', 0)) if statistics.get('likeCount') else 0
                comment_count = int(statistics.get('commentCount', 0)) if statistics.get('commentCount') else 0
                engagement_rate = ((like_count + comment_count) / view_count * 100) if view_count > 0 else 0
                
                # Get thumbnail URL
                thumbnail_url = snippet.get('thumbnails', {}).get('high', {}).get('url', '')
                
                video_info = YouTubeVideoInfo(
                    video_id=video_data['id'],
                    title=snippet['title'],
                    published_at=published_at,
                    description=snippet.get('description'),
                    view_count=view_count,
                    like_count=like_count,
                    comment_count=comment_count,
                    duration=content_details.get('duration'),
                    tags=snippet.get('tags', []),
                    thumbnail_url=thumbnail_url,
                    engagement_rate=engagement_rate
                )
                videos.append(video_info)
            
            logger.info(f"Retrieved {len(videos)} videos for channel {channel_id}")
            return videos
            
        except HttpError as e:
            error_details = e.error_details[0] if e.error_details else {}
            error_message = error_details.get('message', str(e))
            raise YouTubeAPIError(f"YouTube API error: {error_message}", e.resp.status)
        except Exception as e:
            raise YouTubeAPIError(f"Unexpected error fetching videos: {e}")
    



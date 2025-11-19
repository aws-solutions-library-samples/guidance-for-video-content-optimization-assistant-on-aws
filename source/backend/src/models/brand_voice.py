"""
Brand voice analysis data models.

These models define the data structures used throughout the brand voice analysis system.
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class BrandVoiceProfile(BaseModel):
    """
    Brand voice analysis profile for a YouTube channel.
    """
    channel_name: str
    channel_id: str
    tone_analysis: str
    vocabulary_patterns: str
    style_characteristics: str
    audience_connection: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    analyzed_videos: int = Field(ge=0)
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AnalysisRequest(BaseModel):
    """
    Request model for brand voice analysis.
    """
    channel_name: str = Field(min_length=1)
    
    @field_validator('channel_name')
    @classmethod
    def validate_channel_name(cls, v: str) -> str:
        """Validate and clean channel name."""
        cleaned = v.strip()
        if not cleaned:
            raise ValueError('Channel name cannot be empty or whitespace only')
        return cleaned


class YouTubeChannelInfo(BaseModel):
    """
    YouTube channel information model.
    """
    channel_id: str
    channel_name: str
    subscriber_count: Optional[int] = None
    video_count: Optional[int] = None
    view_count: Optional[int] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None


class YouTubeVideoInfo(BaseModel):
    """
    YouTube video information model.
    """
    video_id: str
    title: str
    published_at: datetime
    description: Optional[str] = None
    view_count: Optional[int] = None
    like_count: Optional[int] = None
    comment_count: Optional[int] = None
    duration: Optional[str] = None
    tags: Optional[List[str]] = None
    thumbnail_url: Optional[str] = None
    engagement_rate: Optional[float] = None


class VideoPerformance(BaseModel):
    """
    Video performance metrics model.
    """
    video_id: str
    title: str
    view_count: int
    like_count: int
    comment_count: int
    engagement_rate: float
    thumbnail_url: str
    published_at: datetime


class ThumbnailAnalysis(BaseModel):
    """
    Thumbnail visual analysis results.
    """
    dominant_colors: List[str]
    has_text_overlay: bool
    composition_style: str
    visual_elements: List[str]
    overall_style: str


class PerformanceInsights(BaseModel):
    """
    Channel performance analysis results.
    """
    channel_name: str
    avg_engagement_rate: float
    top_performers: List[VideoPerformance]
    bottom_performers: List[VideoPerformance]
    thumbnail_patterns: Dict[str, Any]
    content_recommendations: List[str]
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AnalysisResponse(BaseModel):
    """
    Response model for brand voice analysis.
    """
    success: bool
    data: Optional[BrandVoiceProfile] = None
    performance_data: Optional[PerformanceInsights] = None
    error: Optional[str] = None

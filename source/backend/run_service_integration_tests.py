#!/usr/bin/env python3
"""
Service integration test runner for YouTube API functionality.
Tests service classes with real external APIs.

Run this script when you have a real YouTube API key available.

Usage:
    YOUTUBE_API_KEY="your_real_api_key" python run_service_integration_tests.py
"""

import os
import sys

# Add src directory to path for proper imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from services.youtube_service import YouTubeService


def test_youtube_integration():
    """Test YouTube integration with real API key."""
    api_key = os.getenv('YOUTUBE_API_KEY')
    
    if not api_key or api_key == 'test-api-key':
        print("❌ No real YouTube API key found in YOUTUBE_API_KEY environment variable")
        print("   Set a real API key to run integration tests:")
        print("   YOUTUBE_API_KEY='your_real_key' python run_service_integration_tests.py")
        return False
    
    print("🧪 Running YouTube API Integration Tests")
    print("=" * 50)
    
    try:
        # Initialize service
        youtube_service = YouTubeService(api_key)
        print("✅ YouTube service initialized")
        
        # Test 1: Get channel by name
        print("\n🔍 Test 1: Getting MrBeast channel info...")
        channel_info = youtube_service.get_channel_by_name("MrBeast")
        if channel_info:
            print(f"✅ Found channel: {channel_info.channel_name}")
            print(f"✅ Channel ID: {channel_info.channel_id}")
            print(f"✅ Subscribers: {channel_info.subscriber_count:,}")
            print(f"✅ Videos: {channel_info.video_count:,}")
            channel_id = channel_info.channel_id
        else:
            print("❌ Channel not found")
            return False
        
        # Test 2: Get recent videos
        print("\n🎥 Test 2: Getting recent videos...")
        videos = youtube_service.get_recent_videos(channel_id, max_results=3)
        if videos:
            print(f"✅ Found {len(videos)} recent videos:")
            for i, video in enumerate(videos[:3], 1):
                print(f"   {i}. {video.title[:50]}...")
        else:
            print("❌ Could not get recent videos")
            return False
        
        # Test 3: Get top/bottom performers
        print("\n🏆 Test 3: Getting top/bottom performers...")
        top_performers, bottom_performers = youtube_service.get_top_bottom_performers(channel_id)
        if top_performers and bottom_performers:
            print(f"✅ Found {len(top_performers)} top performers, {len(bottom_performers)} bottom performers")
            print(f"   Top video: {top_performers[0].title[:50]}...")
            print(f"   Bottom video: {bottom_performers[0].title[:50]}...")
        else:
            print("❌ Could not get performance data")
            return False
        
        print("\n" + "=" * 50)
        print("🎉 All YouTube API integration tests passed!")
        print("✅ The YouTube service can successfully:")
        print("   - Get channel information by name")
        print("   - Retrieve recent videos")
        print("   - Analyze top/bottom performers")
        return True
        
    except Exception as e:
        print(f"\n❌ Integration test failed with error: {e}")
        print("   This could be due to:")
        print("   - Invalid API key")
        print("   - API quota exceeded")
        print("   - Network connectivity issues")
        print("   - YouTube API service issues")
        return False


if __name__ == "__main__":
    print("🚀 YouTube API Integration Test Suite")
    print("=" * 50)
    
    success = True
    
    # Run YouTube service tests
    if not test_youtube_integration():
        success = False
    
    if success:
        print("\n🎉 ALL INTEGRATION TESTS PASSED!")
        print("The YouTube API integration is ready for production deployment.")
        sys.exit(0)
    else:
        print("\n❌ Some integration tests failed.")
        print("Check the errors above and ensure you have a valid YouTube API key.")
        sys.exit(1)

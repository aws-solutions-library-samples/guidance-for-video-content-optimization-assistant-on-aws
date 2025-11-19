#!/usr/bin/env python3
"""
Atomic tests for YouTube API functions.

Tests individual YouTube service functions with real API calls.
Saves outputs for inspection and debugging.
"""

import os
import sys
import json
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from services.youtube_service import YouTubeService, YouTubeAPIError


def get_youtube_api_key():
    """Get YouTube API key from environment."""
    api_key = os.getenv('YOUTUBE_API_KEY')
    if not api_key:
        print("❌ YOUTUBE_API_KEY environment variable not set")
        print("   Set it with: export YOUTUBE_API_KEY='your_api_key'")
        return None
    return api_key


def test_get_channel_by_name():
    """Test getting channel info by name."""
    print("📺 Testing get_channel_by_name function...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        youtube_service = YouTubeService(api_key)
        
        # Test with known channel
        channel_name = "MrBeast"
        print(f"   Getting channel info for: {channel_name}")
        
        start_time = datetime.now()
        channel_info = youtube_service.get_channel_by_name(channel_name)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        # Save output
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"channel_info_{start_time.strftime('%Y%m%d_%H%M%S')}.json")
        
        output_data = {
            "test_info": {
                "timestamp": start_time.isoformat(),
                "duration_seconds": duration,
                "channel_name": channel_name,
                "function": "get_channel_by_name"
            },
            "result": channel_info.model_dump() if channel_info else None
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"✅ Channel lookup completed in {duration:.2f} seconds")
        print(f"📄 Output saved to: {output_file}")
        
        if channel_info:
            print(f"✅ Found channel: {channel_info.channel_name}")
            print(f"   Channel ID: {channel_info.channel_id}")
            print(f"   Subscribers: {channel_info.subscriber_count:,}")
            return True
        else:
            print("❌ Channel not found")
            return False
            
    except YouTubeAPIError as e:
        print(f"❌ YouTube API Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_get_recent_videos():
    """Test getting recent videos for a channel."""
    print("🎥 Testing get_recent_videos function...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        youtube_service = YouTubeService(api_key)
        
        # First get a channel
        channel_info = youtube_service.get_channel_by_name("MrBeast")
        if not channel_info:
            print("❌ Could not get channel for video test")
            return False
        
        # Get recent videos
        max_results = 5
        print(f"   Getting {max_results} recent videos for: {channel_info.channel_name}")
        
        start_time = datetime.now()
        videos = youtube_service.get_recent_videos(channel_info.channel_id, max_results=max_results)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        # Save output
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"recent_videos_{start_time.strftime('%Y%m%d_%H%M%S')}.json")
        
        output_data = {
            "test_info": {
                "timestamp": start_time.isoformat(),
                "duration_seconds": duration,
                "channel_name": channel_info.channel_name,
                "channel_id": channel_info.channel_id,
                "max_results": max_results,
                "function": "get_recent_videos"
            },
            "result": [video.model_dump() for video in videos] if videos else []
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"✅ Video lookup completed in {duration:.2f} seconds")
        print(f"📄 Output saved to: {output_file}")
        
        if videos:
            print(f"✅ Found {len(videos)} videos")
            for i, video in enumerate(videos[:3], 1):
                print(f"   {i}. {video.title[:50]}...")
            return True
        else:
            print("❌ No videos found")
            return False
            
    except YouTubeAPIError as e:
        print(f"❌ YouTube API Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_get_all_videos_lightweight():
    """Test getting lightweight data for all videos."""
    print("📊 Testing get_all_videos_lightweight function...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        youtube_service = YouTubeService(api_key)
        
        # Get channel first
        channel_info = youtube_service.get_channel_by_name("MrBeast")
        if not channel_info:
            print("❌ Could not get channel for lightweight test")
            return False
        
        print(f"   Getting lightweight data for ALL videos from: {channel_info.channel_name}")
        
        start_time = datetime.now()
        all_videos = youtube_service.get_all_videos_lightweight(channel_info.channel_id)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        # Save output (first 10 videos only to avoid huge files)
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"all_videos_lightweight_{start_time.strftime('%Y%m%d_%H%M%S')}.json")
        
        output_data = {
            "test_info": {
                "timestamp": start_time.isoformat(),
                "duration_seconds": duration,
                "channel_name": channel_info.channel_name,
                "channel_id": channel_info.channel_id,
                "total_videos": len(all_videos),
                "function": "get_all_videos_lightweight"
            },
            "result": [video.model_dump() for video in all_videos[:10]]  # First 10 only
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"✅ Lightweight fetch completed in {duration:.2f} seconds")
        print(f"📄 Output saved to: {output_file}")
        
        if all_videos:
            print(f"✅ Found {len(all_videos)} total videos")
            # Show engagement rate distribution
            engagement_rates = [v.engagement_rate for v in all_videos if v.engagement_rate is not None]
            if engagement_rates:
                avg_engagement = sum(engagement_rates) / len(engagement_rates)
                print(f"   Average engagement rate: {avg_engagement:.2%}")
            return True
        else:
            print("❌ No videos found")
            return False
            
    except Exception as e:
        print(f"❌ Lightweight fetch error: {e}")
        return False


def test_get_top_bottom_performers():
    """Test getting top and bottom performing videos."""
    print("🏆 Testing get_top_bottom_performers function...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        youtube_service = YouTubeService(api_key)
        
        # Get channel first
        channel_info = youtube_service.get_channel_by_name("MrBeast")
        if not channel_info:
            print("❌ Could not get channel for performance test")
            return False
        
        print(f"   Getting top/bottom performers from: {channel_info.channel_name}")
        
        start_time = datetime.now()
        top_performers, bottom_performers = youtube_service.get_top_bottom_performers(channel_info.channel_id)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        # Save output
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"top_bottom_performers_{start_time.strftime('%Y%m%d_%H%M%S')}.json")
        
        output_data = {
            "test_info": {
                "timestamp": start_time.isoformat(),
                "duration_seconds": duration,
                "channel_name": channel_info.channel_name,
                "channel_id": channel_info.channel_id,
                "function": "get_top_bottom_performers"
            },
            "result": {
                "top_performers": [video.model_dump() for video in top_performers],
                "bottom_performers": [video.model_dump() for video in bottom_performers]
            }
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"✅ Performance analysis completed in {duration:.2f} seconds")
        print(f"📄 Output saved to: {output_file}")
        
        if top_performers and bottom_performers:
            print(f"✅ Found {len(top_performers)} top performers, {len(bottom_performers)} bottom performers")
            print(f"   Top engagement: {top_performers[0].engagement_rate:.2%}")
            print(f"   Bottom engagement: {bottom_performers[-1].engagement_rate:.2%}")
            return True
        else:
            print("❌ No performers found")
            return False
            
    except Exception as e:
        print(f"❌ Performance analysis error: {e}")
        return False


def test_error_handling():
    """Test API error handling."""
    print("🚫 Testing error handling...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        youtube_service = YouTubeService(api_key)
        
        # Test with non-existent channel
        nonexistent_channel = "NonExistentChannel12345XYZ"
        
        start_time = datetime.now()
        result = youtube_service.get_channel_by_name(nonexistent_channel)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        # Save output
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"error_handling_{start_time.strftime('%Y%m%d_%H%M%S')}.json")
        
        output_data = {
            "test_info": {
                "timestamp": start_time.isoformat(),
                "duration_seconds": duration,
                "channel_name": nonexistent_channel,
                "test_type": "error_handling"
            },
            "result": result.model_dump() if result else None
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"📄 Error test output saved to: {output_file}")
        
        if result is None:
            print("✅ Function correctly returned None for non-existent channel")
            return True
        else:
            print("⚠️  Function returned result for non-existent channel")
            return False
            
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False


def main():
    """Run all YouTube API atomic tests."""
    print("🚀 Running YouTube API atomic tests...")
    
    results = {}
    
    # Test 1: Channel lookup
    print("\n" + "="*60)
    print("📺 TEST GET CHANNEL BY NAME")
    print("="*60)
    results['get_channel_by_name'] = test_get_channel_by_name()
    
    # Test 2: Recent videos
    print("\n" + "="*60)
    print("🎥 TEST GET RECENT VIDEOS")
    print("="*60)
    results['get_recent_videos'] = test_get_recent_videos()
    
    # Test 3: Lightweight video fetch
    print("\n" + "="*60)
    print("📊 TEST GET ALL VIDEOS LIGHTWEIGHT")
    print("="*60)
    results['get_all_videos_lightweight'] = test_get_all_videos_lightweight()
    
    # Test 4: Top/bottom performers
    print("\n" + "="*60)
    print("🏆 TEST GET TOP BOTTOM PERFORMERS")
    print("="*60)
    results['get_top_bottom_performers'] = test_get_top_bottom_performers()
    
    # Test 5: Error handling
    print("\n" + "="*60)
    print("🚫 TEST ERROR HANDLING")
    print("="*60)
    results['error_handling'] = test_error_handling()
    
    # Summary
    print("\n📊 Test Results:")
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    print(f"\nOverall: {passed_tests}/{total_tests} tests passed")
    
    return passed_tests == total_tests


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
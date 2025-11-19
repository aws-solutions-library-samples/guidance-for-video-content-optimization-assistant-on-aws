#!/usr/bin/env python3
"""
Test caching functionality for YouTube API service.
"""

import os
import sys
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from services.youtube_service import YouTubeService
from services.caching_youtube_service import CachingYouTubeService
from services.cache import MockCache


def get_youtube_api_key():
    """Get YouTube API key from environment."""
    api_key = os.getenv('YOUTUBE_API_KEY')
    if not api_key:
        print("❌ YOUTUBE_API_KEY environment variable not set")
        return None
    return api_key


def test_cache_behavior():
    """Test that caching works correctly."""
    print("🧪 Testing cache behavior...")
    
    api_key = get_youtube_api_key()
    if not api_key:
        return False
    
    try:
        # Use mock cache for predictable testing
        youtube_service = YouTubeService(api_key)
        mock_cache = MockCache()
        caching_service = CachingYouTubeService(youtube_service, mock_cache)
        
        channel_name = "MrBeast"
        print(f"   Testing with channel: {channel_name}")
        
        # First call - should miss cache and hit API
        print("   First call (should hit API)...")
        start_time = datetime.now()
        result1 = caching_service.get_channel_by_name(channel_name)
        end_time = datetime.now()
        
        if not result1:
            print("❌ Failed to get channel info")
            return False
        
        duration1 = (end_time - start_time).total_seconds()
        print(f"   ✅ First call completed in {duration1:.2f}s")
        print(f"   Cache stats: {mock_cache.stats()}")
        
        # Verify cache was used
        if mock_cache.get_call_count != 1 or mock_cache.set_call_count != 1:
            print(f"❌ Unexpected cache usage: get={mock_cache.get_call_count}, set={mock_cache.set_call_count}")
            return False
        
        # Second call - should hit cache
        print("   Second call (should hit cache)...")
        start_time = datetime.now()
        result2 = caching_service.get_channel_by_name(channel_name)
        end_time = datetime.now()
        
        duration2 = (end_time - start_time).total_seconds()
        print(f"   ✅ Second call completed in {duration2:.2f}s")
        print(f"   Cache stats: {mock_cache.stats()}")
        
        # Verify cache was hit
        if mock_cache.get_call_count != 2 or mock_cache.set_call_count != 1:
            print(f"❌ Cache not hit on second call: get={mock_cache.get_call_count}, set={mock_cache.set_call_count}")
            return False
        
        # Verify results are identical
        if result1.channel_id != result2.channel_id:
            print("❌ Cached result differs from original")
            return False
        
        # Cache should be much faster (though with mock cache, difference may be minimal)
        print(f"   ✅ Cache behavior verified")
        print(f"   First call: {duration1:.2f}s, Second call: {duration2:.2f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ Cache test failed: {e}")
        return False


def test_cache_key_generation():
    """Test cache key generation."""
    print("🔑 Testing cache key generation...")
    
    try:
        youtube_service = YouTubeService("test-key")
        mock_cache = MockCache()
        caching_service = CachingYouTubeService(youtube_service, mock_cache)
        
        # Test key normalization
        key1 = caching_service._make_cache_key('get_channel_by_name', '@MrBeast')
        key2 = caching_service._make_cache_key('get_channel_by_name', 'mrbeast')
        key3 = caching_service._make_cache_key('get_channel_by_name', 'MrBeast')
        
        print(f"   Key for '@MrBeast': {key1}")
        print(f"   Key for 'mrbeast': {key2}")
        print(f"   Key for 'MrBeast': {key3}")
        
        # All should be the same due to normalization
        if key1 == key2 == key3:
            print("   ✅ Cache key normalization working")
            return True
        else:
            print("   ❌ Cache key normalization failed")
            return False
            
    except Exception as e:
        print(f"❌ Cache key test failed: {e}")
        return False


def main():
    """Run caching tests."""
    print("🚀 Running YouTube API caching tests...")
    print("=" * 60)
    
    tests = [
        ("Cache Key Generation", test_cache_key_generation),
        ("Cache Behavior", test_cache_behavior),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 TEST: {test_name}")
        print("-" * 40)
        
        if test_func():
            print(f"✅ {test_name}: PASS")
            passed += 1
        else:
            print(f"❌ {test_name}: FAIL")
    
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All caching tests passed!")
        return True
    else:
        print("❌ Some caching tests failed")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

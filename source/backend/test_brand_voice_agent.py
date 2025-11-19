#!/usr/bin/env python3
"""
Test script for streaming brand voice agent

Tests both local streaming functionality and deployed AgentCore integration.
"""

import os
import sys
import json

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)
import asyncio
import argparse

from typing import Dict, Any, Set

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Test the streaming agent locally
async def test_local_streaming(task_type: str, channel_name: str = "@amazonwebservices",
                              show_content_types: Set[str] = None, quiet_mode: bool = False):
    """Test the streaming agent locally without AgentCore.
    
    Args:
        task_type: Type of analysis to run
        channel_name: YouTube channel to analyze
        show_content_types: Set of content types to display ("analysis", "status_update", or both)
        quiet_mode: Suppress polling progress messages
    """
    if show_content_types is None:
        show_content_types = {"analysis", "status_update"}
    
    print(f"🧪 Testing local streaming agent for {task_type}...")
    print(f"Showing content types: {', '.join(sorted(show_content_types))}")
    
    # Import the streaming agent
    from brand_voice_agent import agent_invocation
    
    # Test start stream
    start_payload = {
        "request_type": "start_stream",
        "prompt": channel_name,
        "task_type": task_type
    }
    
    print(f"📡 Starting {task_type} stream for {channel_name}...")
    start_result = await agent_invocation(start_payload)
    print(f"Start result: {json.dumps(start_result, indent=2)}")
    
    if 'stream_id' not in start_result:
        print("❌ Failed to start stream")
        return False
    
    stream_id = start_result['stream_id']
    print(f"✅ Stream started with ID: {stream_id}")
    
    # Poll for chunks
    print("🔄 Polling for chunks...")
    last_timestamp = "1970-01-01T00:00:00.000000Z"
    full_result = ""
    max_attempts = 30
    
    for attempt in range(max_attempts):
        await asyncio.sleep(2)  # Wait 2 seconds
        
        chunks_payload = {
            "request_type": "get_chunks",
            "stream_id": stream_id,
            "since_timestamp": last_timestamp
        }
        
        chunks_result = await agent_invocation(chunks_payload)
        
        if 'error' in chunks_result:
            print(f"❌ Error getting chunks: {chunks_result['error']}")
            return False
        
        chunks = chunks_result.get('chunks', [])
        is_complete = chunks_result.get('is_complete', False)
        
        # Process new chunks
        new_content = ""
        displayed_chunks = 0
        for chunk in chunks:
            chunk_type = chunk.get('content_type', 'analysis')
            
            # Filter chunks based on content type preferences
            if chunk_type in show_content_types:
                full_result += chunk['content_delta']
                new_content += chunk['content_delta']
                displayed_chunks += 1
            
            last_timestamp = max(last_timestamp, chunk['timestamp'])
        
        if not quiet_mode:
            if chunks:
                filtered_info = f" (showing {displayed_chunks}/{len(chunks)} chunks)" if displayed_chunks != len(chunks) else ""
                print(f"Chunk update ({attempt + 1}/{max_attempts}): Got {len(chunks)} chunks{filtered_info}, total length: {len(full_result)}")
            else:
                print(f"Polling ({attempt + 1}/{max_attempts}): No new chunks, waiting...")
        
        if is_complete:
            print("✅ Stream completed!")
            print(f"📄 Final result length: {len(full_result)}")
            print(f"📄 Final result preview: {full_result[:200]}...")
            return True
    
    print("⏰ Stream timed out")
    return False


def main():
    """Run all tests."""
    parser = argparse.ArgumentParser(description='Test streaming brand voice agent')
    parser.add_argument('--show-analysis', action='store_true', 
                       help='Show analysis content chunks')
    parser.add_argument('--show-status', action='store_true',
                       help='Show status update chunks')
    parser.add_argument('--task-type', choices=['brand_voice', 'channel_assessment'],
                       default='channel_assessment', help='Type of analysis to run')
    parser.add_argument('--channel', default='@davidrostcheck',
                       help='YouTube channel to analyze')
    parser.add_argument('--quiet', action='store_true',
                       help='Suppress polling progress messages')
    
    args = parser.parse_args()
    
    # Determine which content types to show
    show_content_types = set()
    if args.show_analysis:
        show_content_types.add('analysis')
    if args.show_status:
        show_content_types.add('status_update')
    
    # Default to showing both if neither specified
    if not show_content_types:
        show_content_types = {'analysis', 'status_update'}
    
    print("🚀 Starting streaming agent tests...")
    
    results = {}
    
    # Test specified task type
    task_name = args.task_type.upper().replace('_', ' ')
    print("\n" + "="*60)
    print(f"📊 TEST {task_name}")
    print("="*60)
    try:
        # Enable quiet mode if only showing analysis content
        quiet_mode = args.quiet or (show_content_types == {'analysis'})
        
        results[args.task_type] = asyncio.run(test_local_streaming(
            args.task_type, args.channel, show_content_types, quiet_mode
        ))
    except Exception as e:
        print(f"❌ {task_name} test failed: {e}")
        results[args.task_type] = False

    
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
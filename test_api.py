#!/usr/bin/env python3
"""
Test the streaming brand voice agent through the API Gateway endpoint.
"""

import requests
import json
import os
import time
import boto3
import argparse


def get_api_config(region):
    """Get API Gateway URL and API key dynamically."""
    print(f'Using region: {region}')
    apigateway = boto3.client('apigateway', region_name=region)
    
    # Find the video engagement API
    apis = apigateway.get_rest_apis()
    api_id = None
    
    for api in apis.get('items', []):
        if 'video-engagement-optimizer' in api.get('name', ''):
            api_id = api['id']
            break
    
    if not api_id:
        return None, None, region
    
    api_url = f"https://{api_id}.execute-api.{region}.amazonaws.com/prod/analyze"
    
    # Find the API key by checking which one is actually associated with a usage plan
    api_keys = apigateway.get_api_keys()
    api_key = None
    
    print(f'Found {len(api_keys.get("items", []))} API keys')
    
    # Get all usage plans to find which API key is actually in use
    usage_plans = apigateway.get_usage_plans()
    
    for plan in usage_plans.get('items', []):
        # Check if this usage plan is associated with our API
        api_stages = plan.get('apiStages', [])
        if any(stage.get('apiId') == api_id for stage in api_stages):
            print(f'Found usage plan: {plan.get("name")} associated with our API')
            
            # Get the API keys for this usage plan
            plan_keys = apigateway.get_usage_plan_keys(usagePlanId=plan['id'])
            
            for key_info in plan_keys.get('items', []):
                if 'video-engagement-optimizer' in key_info.get('name', ''):
                    api_key = key_info.get('value')
                    print(f'  ✓ Using API key from usage plan: {key_info.get("name")} - {api_key}')
                    break
            
            if api_key:
                break
    
    return api_url, api_key, region


def test_brand_voice_api(channel_name="MrBeast", region="us-east-1"):
    """Test the streaming brand voice agent via API Gateway."""
    url, api_key, region = get_api_config(region)
    
    if not url or not api_key:
        print('❌ Could not find API Gateway configuration')
        print(f'   Searched in region: {region}')
        print('   Make sure the video-engagement-optimizer stack is deployed')
        return False
    
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': api_key
    }
    
    print(f'Using API URL: {url}')
    print(f'Region: {region}')
    
    # Step 1: Start streaming analysis
    start_payload = {
        'request_type': 'start_stream',
        'prompt': f'Analyze the brand voice of {channel_name}'
    }

    print(f'📡 Starting streaming analysis for {channel_name}...')

    try:
        response = requests.post(url, headers=headers, json=start_payload, timeout=30)
        response.raise_for_status()  # Raise exception for HTTP errors
        print(f'Status Code: {response.status_code}')
        
        if response.status_code != 200:
            print('Error response:', response.text)
            return False
        
        start_result = response.json()
        print(f'Start result: {json.dumps(start_result, indent=2)}')
        
        if 'stream_id' not in start_result:
            print('❌ Failed to start stream')
            return False
        
        stream_id = start_result['stream_id']
        print(f'✅ Stream started with ID: {stream_id}')
        
        # Step 2: Poll for chunks
        return poll_for_chunks(url, headers, stream_id)
        
    except Exception as e:
        print(f'Error: {e}')
        return False


def poll_for_chunks(url, headers, stream_id):
    """Poll for streaming chunks until completion."""
    print('🔄 Polling for chunks...')
    last_timestamp = '1970-01-01T00:00:00.000000Z'
    full_result = ""
    max_attempts = 60  # 2 minutes total
    
    for attempt in range(max_attempts):
        time.sleep(2)  # nosemgrep: arbitrary-sleep
        
        chunks_payload = {
            'request_type': 'get_chunks',
            'stream_id': stream_id,
            'since_timestamp': last_timestamp
        }
        
        try:
            response = requests.post(url, headers=headers, json=chunks_payload, timeout=30)
            
            if response.status_code != 200:
                print(f'❌ Error getting chunks: {response.text}')
                return False
            
            chunks_result = response.json()
            
            if 'error' in chunks_result:
                print(f'❌ Error getting chunks: {chunks_result["error"]}')
                return False
            
            chunks = chunks_result.get('chunks', [])
            is_complete = chunks_result.get('is_complete', False)
            
            # Process new chunks
            for chunk in chunks:
                content_type = chunk.get('content_type', 'analysis')
                if content_type == 'analysis':  # Only include analysis content
                    full_result += chunk['content_delta']
                last_timestamp = max(last_timestamp, chunk['timestamp'])
            
            if chunks:
                print(f'Chunk update ({attempt + 1}/{max_attempts}): Got {len(chunks)} chunks, total length: {len(full_result)}')
            else:
                print(f'Polling ({attempt + 1}/{max_attempts}): No new chunks, waiting...')
            
            if is_complete:
                print('✅ Stream completed!')
                print(f'📄 Final result length: {len(full_result)}')
                print(f'📄 Final result preview: {full_result[:200]}...')
                return True
                
        except Exception as e:
            print(f'❌ Error polling chunks: {e}')
            return False
    
    print('⏰ Stream timed out')
    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Test the video engagement optimizer API')
    parser.add_argument('channel_name', help='YouTube channel name to analyze (e.g., @amazonwebservices)')
    parser.add_argument('--region', required=True, help='AWS region (e.g., us-east-1, us-west-2)')
    
    args = parser.parse_args()
    
    success = test_brand_voice_api(args.channel_name, args.region)
    exit(0 if success else 1)

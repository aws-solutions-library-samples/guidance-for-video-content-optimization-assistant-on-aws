#!/usr/bin/env python3
"""
AgentCore CloudWatch Logs Checker

Tool to check CloudWatch logs for the deployed AgentCore runtime
to debug issues with the brand voice agent.
"""

import boto3
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any


def get_latest_runtime_log_group() -> str:
    """Get the log group name for the latest AgentCore runtime."""
    try:
        client = boto3.client('bedrock-agentcore-control')
        response = client.list_agent_runtimes()
        
        # Find the videoEngagement runtime
        for runtime in response.get('agentRuntimes', []):
            if 'videoEngagement' in runtime.get('agentRuntimeName', ''):
                runtime_arn = runtime.get('agentRuntimeArn', '')
                runtime_id = runtime_arn.split('/')[-1]
                log_group = f'/aws/bedrock-agentcore/runtimes/{runtime_id}-DEFAULT'
                print(f"Found runtime: {runtime.get('agentRuntimeName')}")
                print(f"Log group: {log_group}")
                return log_group
        
        raise Exception("No videoEngagement runtime found")
        
    except Exception as e:
        print(f"Error finding runtime: {e}")
        sys.exit(1)


def get_recent_logs(log_group: str, hours: int = 1, max_events: int = 50) -> List[Dict[str, Any]]:
    """Get recent log events from CloudWatch."""
    logs = boto3.client('logs')
    
    try:
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        response = logs.filter_log_events(
            logGroupName=log_group,
            startTime=int(start_time.timestamp() * 1000),
            endTime=int(end_time.timestamp() * 1000)
        )
        
        events = response.get('events', [])
        return events[-max_events:] if events else []
        
    except Exception as e:
        print(f"Error reading logs: {e}")
        return []


def format_log_event(event: Dict[str, Any]) -> str:
    """Format a log event for display."""
    timestamp = datetime.fromtimestamp(event['timestamp'] / 1000)
    message = event['message'].strip()
    
    # Color code different types of messages
    if 'ERROR' in message.upper() or 'error' in message:
        prefix = "❌ ERROR"
    elif 'WARNING' in message.upper() or 'warning' in message:
        prefix = "⚠️  WARN"
    elif 'Successfully' in message or 'success' in message.lower():
        prefix = "✅ SUCCESS"
    elif 'Starting' in message or 'Handler called' in message:
        prefix = "🚀 START"
    elif 'Using YouTube API key' in message:
        prefix = "🔑 API KEY"
    elif 'Tool #' in message:
        prefix = "🔧 TOOL"
    else:
        prefix = "ℹ️  INFO"
    
    return f"{timestamp.strftime('%H:%M:%S')} {prefix}: {message}"


def main():
    """Main function to check AgentCore logs."""
    print("=" * 60)
    print("🔍 AGENTCORE CLOUDWATCH LOGS CHECKER")
    print("=" * 60)
    
    # Get the log group for the current runtime
    log_group = get_latest_runtime_log_group()
    
    # Get recent logs
    print(f"\n📋 Fetching recent logs (last 1 hour)...")
    events = get_recent_logs(log_group, hours=1, max_events=50)
    
    if not events:
        print("❌ No recent log events found")
        print("\nPossible reasons:")
        print("- Runtime hasn't been invoked recently")
        print("- Runtime is not logging properly")
        print("- Log group permissions issue")
        return
    
    print(f"✅ Found {len(events)} recent log events:")
    print("-" * 60)
    
    # Display events
    for event in events:
        print(format_log_event(event))
    
    print("-" * 60)
    
    # Look for specific issues
    error_events = [e for e in events if 'error' in e['message'].lower()]
    api_key_events = [e for e in events if 'youtube api key' in e['message'].lower()]
    
    print(f"\n📊 Summary:")
    print(f"Total events: {len(events)}")
    print(f"Error events: {len(error_events)}")
    print(f"API key events: {len(api_key_events)}")
    
    if error_events:
        print(f"\n❌ Recent errors:")
        for event in error_events[-3:]:  # Show last 3 errors
            print(f"  - {event['message'].strip()}")
    
    if api_key_events:
        print(f"\n🔑 API key status:")
        for event in api_key_events[-1:]:  # Show latest API key event
            print(f"  - {event['message'].strip()}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Log check interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
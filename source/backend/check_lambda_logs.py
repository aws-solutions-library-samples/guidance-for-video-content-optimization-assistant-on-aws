#!/usr/bin/env python3
"""
Lambda CloudWatch Logs Checker

Tool to check CloudWatch logs for the Lambda function that invokes AgentCore.
"""

import boto3
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any


def get_recent_lambda_logs(function_name: str, hours: int = 1, max_events: int = 50) -> List[Dict[str, Any]]:
    """Get recent log events from Lambda CloudWatch logs."""
    logs = boto3.client('logs')
    log_group = f'/aws/lambda/{function_name}'
    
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
        print(f"Error reading Lambda logs: {e}")
        return []


def format_lambda_log_event(event: Dict[str, Any]) -> str:
    """Format a Lambda log event for display."""
    timestamp = datetime.fromtimestamp(event['timestamp'] / 1000)
    message = event['message'].strip()
    
    # Color code different types of messages
    if 'ERROR' in message or 'error' in message.lower():
        prefix = "❌ ERROR"
    elif 'WARNING' in message or 'warning' in message.lower():
        prefix = "⚠️  WARN"
    elif 'START RequestId' in message:
        prefix = "🚀 START"
    elif 'END RequestId' in message:
        prefix = "🏁 END"
    elif 'REPORT RequestId' in message:
        prefix = "📊 REPORT"
    elif 'Using runtime ARN' in message:
        prefix = "🔗 RUNTIME"
    elif 'Received event' in message:
        prefix = "📥 EVENT"
    else:
        prefix = "ℹ️  INFO"
    
    return f"{timestamp.strftime('%H:%M:%S')} {prefix}: {message}"


def main():
    """Main function to check Lambda logs."""
    print("=" * 60)
    print("🔍 LAMBDA CLOUDWATCH LOGS CHECKER")
    print("=" * 60)
    
    function_name = 'video-engagement-optimizer-agentcore-lambda'
    print(f"Checking logs for: {function_name}")
    
    # Get recent logs
    print(f"\n📋 Fetching recent logs (last 1 hour)...")
    events = get_recent_lambda_logs(function_name, hours=1, max_events=100)
    
    if not events:
        print("❌ No recent log events found")
        print("\nPossible reasons:")
        print("- Lambda hasn't been invoked recently")
        print("- API Gateway is not routing requests properly")
        print("- Frontend is not making requests")
        return
    
    print(f"✅ Found {len(events)} recent log events:")
    print("-" * 60)
    
    # Display events
    for event in events:
        print(format_lambda_log_event(event))
    
    print("-" * 60)
    
    # Look for specific issues
    error_events = [e for e in events if 'error' in e['message'].lower()]
    start_events = [e for e in events if 'START RequestId' in e['message']]
    runtime_events = [e for e in events if 'runtime' in e['message'].lower()]
    
    print(f"\n📊 Summary:")
    print(f"Total events: {len(events)}")
    print(f"Function invocations: {len(start_events)}")
    print(f"Error events: {len(error_events)}")
    print(f"Runtime events: {len(runtime_events)}")
    
    if error_events:
        print(f"\n❌ Recent errors:")
        for event in error_events[-5:]:  # Show last 5 errors
            print(f"  - {event['message'].strip()}")
    
    if runtime_events:
        print(f"\n🔗 Runtime events:")
        for event in runtime_events[-3:]:  # Show last 3 runtime events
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
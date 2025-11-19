"""
Brand Voice Agent for AgentCore Deployment

Single, clean implementation that:
1. Gets YouTube API key from AWS Parameter Store (for cloud) or env (for local)
2. Uses Strands Agents to analyze YouTube channels
3. Returns structured responses matching our TDD test expectations
4. Handles errors gracefully
"""

import os
import sys
import json
import uuid
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
import boto3

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from strands import Agent, tool
from services.youtube_service import YouTubeService, YouTubeAPIError
from services.caching_youtube_service import CachingYouTubeService

# Import AgentCore SDK
try:
    from bedrock_agentcore.runtime import BedrockAgentCoreApp
    app = BedrockAgentCoreApp()
    print("AgentCore SDK loaded successfully")
except ImportError:
    print("AgentCore SDK not available, using fallback for local testing")
    app = None

# DynamoDB for streaming results - initialized lazily
streaming_table = None

def get_streaming_table():
    """Get DynamoDB streaming table, initializing if needed."""
    global streaming_table
    if streaming_table is None:
        try:
            print(f"Initializing DynamoDB connection...")
            dynamodb = boto3.resource('dynamodb')
            streaming_table = dynamodb.Table('streaming-results')
            
            # Ensure table exists
            try:
                streaming_table.load()
                print("DynamoDB streaming connection established")
            except Exception as table_error:
                print(f"DynamoDB table load failed: {table_error}")
                streaming_table = None
        except Exception as e:
            print(f"DynamoDB connection failed: {e}")
            print(f"Error type: {type(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            streaming_table = None
    
    return streaming_table


_logging_enabled = None

def is_logging_enabled() -> bool:
    """Check if agent logging is enabled via Parameter Store (cached)."""
    global _logging_enabled
    if _logging_enabled is None:
        try:
            ssm = boto3.client('ssm')
            response = ssm.get_parameter(Name='/video-engagement-optimizer/dev/enable-logging')
            _logging_enabled = response['Parameter']['Value'].lower() == 'true'
        except:
            _logging_enabled = False  # Default to quiet mode
    return _logging_enabled

def log_print(*args, **kwargs):
    """Print only if logging is enabled."""
    if is_logging_enabled():
        print(*args, **kwargs)


def add_content_chunk(stream_id: str, content_delta: str, content_type: str = "analysis", is_complete: bool = False):
    """Add a content chunk to the streaming results table.
    
    Args:
        stream_id: Unique identifier for the stream
        content_delta: Content to add
        content_type: Type of content - "analysis" or "status_update"
        is_complete: Whether this is the final chunk
    """
    # Use special timestamp for completion marker
    if is_complete:
        timestamp = "9999-12-31T23:59:59.999999Z"
    else:
        timestamp = datetime.utcnow().isoformat() + 'Z'
    
    streaming_table = get_streaming_table()
    if not streaming_table:
        log_print(f"\nDynamoDB not available - would add chunk {stream_id}:{timestamp} ({content_type})")
        return
    
    try:
        streaming_table.put_item(
            Item={
                'stream_id': stream_id,
                'timestamp': timestamp,
                'content_delta': content_delta,
                'content_type': content_type,
                'is_complete': is_complete,
                'ttl': int(datetime.utcnow().timestamp()) + 3600  # 1 hour TTL
            }
        )
        log_print(f"\nAdded chunk {stream_id}:{timestamp} ({content_type}, {'complete' if is_complete else 'partial'})")
        
    except Exception as e:
        log_print(f"\nFailed to add content chunk: {e}")


def add_status_update(stream_id: str, status_message: str):
    """Add a status update message to the streaming results.
    
    Args:
        stream_id: Unique identifier for the stream
        status_message: Status message to add
    """
    add_content_chunk(stream_id, status_message, content_type="status_update")


def get_youtube_api_key() -> Optional[str]:
    """
    Get YouTube API key from AWS Parameter Store (cloud) or environment (local).
    
    Returns:
        Optional[str]: API key or None if not found
    """
    # First try environment variable (for local testing)
    api_key = os.getenv('YOUTUBE_API_KEY')
    if api_key:
        print("Using YouTube API key from environment variable")
        return api_key
    
    # Try AWS Parameter Store (for cloud deployment)
    try:
        ssm = boto3.client('ssm')
        
        parameter_name = '/video-engagement-optimizer/dev/youtube-api-key'
        response = ssm.get_parameter(Name=parameter_name, WithDecryption=True)
        api_key = response['Parameter']['Value']
        
        print("Using YouTube API key from AWS Parameter Store")
        return api_key
        
    except Exception as e:
        print(f"Failed to get API key from Parameter Store: {e}")
        return None


@tool
def get_youtube_channel_info(channel_name: str) -> Dict[str, Any]:
    """
    Get YouTube channel information and recent videos for brand voice analysis.
    
    Args:
        channel_name (str): The YouTube channel name (e.g., @MrBeast, MrBeast)
        
    Returns:
        Dict[str, Any]: Channel information and recent videos data
    """
    try:
        # Get API key
        api_key = get_youtube_api_key()
        if not api_key:
            return {"error": "YouTube API key not configured"}
        
        # Initialize YouTube service with caching
        youtube_service = CachingYouTubeService(YouTubeService(api_key))
        
        # Clean channel name (remove @ if present)
        clean_channel_name = channel_name.lstrip('@')
        
        # Get channel information
        channel_info = youtube_service.get_channel_by_name(clean_channel_name)
        
        if not channel_info:
            return {"error": f"Channel '{channel_name}' not found"}
        
        # Get recent videos (limit to 15 for comprehensive analysis)
        recent_videos = youtube_service.get_recent_videos(
            channel_info.channel_id, 
            max_results=15
        )
        
        # Format the data for AI analysis
        result = {
            "channel_info": {
                "name": channel_info.channel_name,
                "description": channel_info.description or "",
                "subscriber_count": channel_info.subscriber_count,
                "video_count": channel_info.video_count,
                "view_count": channel_info.view_count
            },
            "recent_videos": []
        }
        
        for video in recent_videos:
            result["recent_videos"].append({
                "title": video.title,
                "description": video.description or "",
                "view_count": video.view_count,
                "like_count": video.like_count,
                "comment_count": video.comment_count,
                "published_at": video.published_at.isoformat() if video.published_at else None
            })
        
        print(f"Successfully retrieved data for channel: {channel_info.channel_name}")
        return result
        
    except YouTubeAPIError as e:
        error_msg = f"YouTube API Error: {str(e)}"
        print(error_msg)
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(error_msg)
        return {"error": error_msg}


@tool
def get_channel_performance_data(channel_name: str) -> Dict[str, Any]:
    """
    Get YouTube channel performance data including top and bottom performing videos.
    
    Args:
        channel_name (str): The YouTube channel name (e.g., @MrBeast, MrBeast)
        
    Returns:
        Dict[str, Any]: Channel information and performance analysis data
    """
    try:
        # Get API key
        api_key = get_youtube_api_key()
        if not api_key:
            return {"error": "YouTube API key not configured"}
        
        # Initialize YouTube service with caching
        youtube_service = CachingYouTubeService(YouTubeService(api_key))
        
        # Clean channel name (remove @ if present)
        clean_channel_name = channel_name.lstrip('@')
        
        # Get channel information
        channel_info = youtube_service.get_channel_by_name(clean_channel_name)
        
        if not channel_info:
            return {"error": f"Channel '{channel_name}' not found"}
        
        
        # Get top and bottom performers
        top_performers, bottom_performers = youtube_service.get_top_bottom_performers(channel_info.channel_id)
        
        # Format the data for AI analysis
        result = {
            "channel_info": {
                "name": channel_info.channel_name,
                "description": channel_info.description or "",
                "subscriber_count": channel_info.subscriber_count,
                "video_count": channel_info.video_count,
                "view_count": channel_info.view_count
            },
            "top_performers": [],
            "bottom_performers": []
        }
        
        for video in top_performers:
            result["top_performers"].append({
                "title": video.title,
                "description": video.description or "",
                "view_count": video.view_count,
                "like_count": video.like_count,
                "comment_count": video.comment_count,
                "engagement_rate": video.engagement_rate,
                "published_at": video.published_at.isoformat() if video.published_at else None
            })
        
        for video in bottom_performers:
            result["bottom_performers"].append({
                "title": video.title,
                "description": video.description or "",
                "view_count": video.view_count,
                "like_count": video.like_count,
                "comment_count": video.comment_count,
                "engagement_rate": video.engagement_rate,
                "published_at": video.published_at.isoformat() if video.published_at else None
            })
        
        print(f"Successfully retrieved performance data for channel: {channel_info.channel_name}")
        return result
        
    except YouTubeAPIError as e:
        error_msg = f"YouTube API Error: {str(e)}"
        print(error_msg)
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(error_msg)
        return {"error": error_msg}


# Create the Strands agent with YouTube tools
agent = Agent(tools=[get_youtube_channel_info, get_channel_performance_data])
app = BedrockAgentCoreApp()


@app.entrypoint
async def agent_invocation(payload):
    """
    AgentCore streaming entrypoint for brand voice analysis.
    
    Handles two types of requests:
    1. start_stream - Begin new streaming analysis
    2. get_chunks - Get content chunks since last sequence
    """
    try:
        # Only print non-chunk requests to reduce noise
        if payload.get('request_type') != 'get_chunks':
            print(f"\nAgent invoked with payload: {payload}")
        
        request_type = payload.get('request_type', 'start_stream')
        
        if request_type == 'start_stream':
            return await start_stream(payload)
        elif request_type == 'get_chunks':
            return get_chunks(payload)
        else:
            return {"error": f"Unknown request_type: {request_type}"}
            
    except Exception as e:
        error_msg = f"Error in agent invocation: {str(e)}"
        print(error_msg)
        return {"error": error_msg}


async def start_stream(payload):
    """Start a new streaming analysis."""
    try:
        prompt = payload.get('prompt', '')
        task_type = payload.get('task_type', 'brand_voice')
        channel_name = extract_channel_name(prompt)
        
        if not channel_name:
            return {"error": "No channel name provided in prompt"}
        
        # Generate stream ID
        stream_id = str(uuid.uuid4())
        
        # Create task-specific analysis prompt
        if task_type == 'brand_voice':
            analysis_prompt = create_brand_voice_prompt(channel_name)
        elif task_type == 'channel_assessment':
            analysis_prompt = create_channel_assessment_prompt(channel_name)
        else:
            return {"error": f"Unknown task_type: {task_type}"}
        
        # Start async streaming analysis (don't await - let it run in background)

        asyncio.create_task(run_streaming_analysis(stream_id, analysis_prompt))
        
        return {
            "stream_id": stream_id,
            "channel_name": channel_name,
            "task_type": task_type,
            "message": f"Streaming {task_type} analysis started for {channel_name}"
        }
        
    except Exception as e:
        error_msg = f"Error starting stream: {str(e)}"
        print(error_msg)
        return {"error": error_msg}


def create_brand_voice_prompt(channel_name: str) -> str:
    """Create brand voice analysis prompt."""
    return f"""
Please analyze the brand voice of the YouTube channel "{channel_name}".

First, use the get_youtube_channel_info tool to retrieve information about this channel and their recent videos.

Then, based on the channel information and video content, provide a comprehensive brand voice analysis covering:

1. **Tone & Personality**: What's the overall tone? (e.g., casual, professional, energetic, calm)
2. **Language Style**: How do they communicate? (e.g., conversational, technical, storytelling)
3. **Content Themes**: What topics do they focus on?
4. **Audience Connection**: How do they engage with their audience?
5. **Unique Voice Elements**: What makes their communication style distinctive?

Please provide specific examples from their video titles and descriptions to support your analysis.

Format your response as a clear analysis with specific insights.
"""


def create_channel_assessment_prompt(channel_name: str) -> str:
    """Create channel assessment analysis prompt."""
    return f"""
Please assess the performance of the YouTube channel "{channel_name}" and provide improvement recommendations.

First, use the get_channel_performance_data tool to retrieve the channel's top and bottom performing videos.

Then, based on the performance data, provide a comprehensive channel assessment covering:

1. **Performance Patterns**: What patterns do you see in the highest vs lowest performing content?
2. **Content Success Factors**: What elements make their top videos successful?
3. **Improvement Opportunities**: What can be learned from underperforming content?
4. **Actionable Recommendations**: Specific steps to improve future content performance
5. **Engagement Insights**: How can they better connect with their audience?

Analyze titles, descriptions, engagement rates, and timing patterns to support your recommendations.

Format your response as a clear assessment with specific, actionable insights.
"""


async def run_streaming_analysis(stream_id: str, analysis_prompt: str):
    """Run the actual streaming analysis in the background."""
    try:
        # Send immediate start message as status update
        add_status_update(stream_id, "🚀 Starting analysis...")
        
        # Stream the analysis and store chunks
        accumulated_content = ""
        last_chunk_time = datetime.utcnow()
        
        stream = agent.stream_async(analysis_prompt)
        async for event in stream:
            # Only process events with actual content deltas
            new_content = ""
            if hasattr(event, 'data') and event.data:
                new_content = event.data
            elif hasattr(event, 'delta') and hasattr(event.delta, 'text'):
                new_content = event.delta.text
            elif isinstance(event, dict) and 'data' in event:
                new_content = event['data']
            
            # Store content chunks as they arrive
            if new_content:
                accumulated_content += new_content
                current_time = datetime.utcnow()
                time_since_last_chunk = (current_time - last_chunk_time).total_seconds()
                
                # Store chunk if we hit size threshold OR time threshold
                if len(accumulated_content) >= 500 or time_since_last_chunk >= 3:
                    add_content_chunk(stream_id, accumulated_content, content_type="analysis", is_complete=False)
                    accumulated_content = ""
                    last_chunk_time = current_time
        
        # Send completion status update
        add_status_update(stream_id, "✅ Analysis completed")
        
        # Store final chunk if any remaining content
        if accumulated_content:
            add_content_chunk(stream_id, accumulated_content, content_type="analysis", is_complete=True)
        else:
            # If no remaining content, mark completion
            add_content_chunk(stream_id, "", content_type="analysis", is_complete=True)
        
        log_print(f"\n✅ Streaming analysis completed for {stream_id}")
        
    except Exception as e:
        error_msg = f"Error during streaming analysis: {str(e)}"
        log_print(f"\n❌ {error_msg}")
        # Store error as final chunk
        add_content_chunk(stream_id, f"Error: {error_msg}", content_type="analysis", is_complete=True)


def get_chunks(payload):
    """Get content chunks since the specified timestamp."""
    stream_id = payload.get('stream_id')
    since_timestamp = payload.get('since_timestamp', '1970-01-01T00:00:00.000000Z')
    
    if not stream_id:
        return {"error": "stream_id required"}
    
    streaming_table = get_streaming_table()
    if not streaming_table:
        return {"error": "Streaming not available"}
    
    try:
        # Query for chunks after the specified timestamp
        response = streaming_table.query(
            KeyConditionExpression='stream_id = :stream_id AND #ts > :since_ts',
            ExpressionAttributeNames={
                '#ts': 'timestamp'
            },
            ExpressionAttributeValues={
                ':stream_id': stream_id,
                ':since_ts': since_timestamp
            },
            ScanIndexForward=True  # Sort by timestamp ascending
        )
        
        chunks = []
        is_complete = False
        
        for item in response.get('Items', []):
            chunks.append({
                "timestamp": item['timestamp'],
                "content_delta": item['content_delta'],
                "content_type": item.get('content_type', 'analysis'),
                "is_complete": item['is_complete']
            })
            
            # Check if any chunk marks completion
            if item['is_complete']:
                is_complete = True
        
        return {
            "stream_id": stream_id,
            "chunks": chunks,
            "is_complete": is_complete
        }
        
    except Exception as e:
        error_msg = f"Error getting chunks: {str(e)}"
        print(error_msg)
        return {"error": error_msg}





def extract_channel_name(prompt: str) -> str:
    """
    Extract channel name from various prompt formats.
    
    Args:
        prompt (str): Input prompt
        
    Returns:
        str: Extracted channel name
    """
    if not prompt:
        return ""
    
    prompt_lower = prompt.lower().strip()
    
    # Pattern 1: "Analyze the brand voice of [channel_name]"
    if 'brand voice of' in prompt_lower:
        parts = prompt_lower.split('brand voice of')
        if len(parts) > 1:
            channel_name = parts[1].strip().strip('"\'')
            return channel_name
    
    # Pattern 2: "Analyze [channel_name]"
    if prompt_lower.startswith('analyze'):
        parts = prompt.split(' ', 1)
        if len(parts) > 1:
            channel_name = parts[1].strip().strip('"\'')
            return channel_name
    
    # Pattern 3: Just the channel name
    return prompt.strip().strip('"\'')


# AgentCore deployment mode
if __name__ == "__main__":
    if app:
        print("Starting AgentCore web server on port 8080...")
        print("Agent will be available at http://localhost:8080/invocations")
        app.run()
    else:
        print("AgentCore SDK not available - cannot start web server")
        print("Use test_brand_voice_agent.py for local testing")

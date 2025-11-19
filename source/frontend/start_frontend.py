#!/usr/bin/env python3
"""
Secure frontend launcher for Video Engagement Optimizer.

Fetches API Gateway configuration via AWS credentials and starts the frontend
with proper environment variables. No hardcoded secrets.
"""

import argparse
import boto3
import os
import subprocess  # nosec B404 - subprocess usage is for development server startup
import sys


def get_api_gateway_config(region=None):
    """Get API Gateway URL and API key using AWS credentials."""
    try:
        # Use specified region or default
        if region:
            apigateway = boto3.client('apigateway', region_name=region)
        else:
            apigateway = boto3.client('apigateway')
        
        print(f"🔍 Looking for API Gateway in region {apigateway.meta.region_name}...")
        
        # Find the video engagement API
        apis = apigateway.get_rest_apis()
        api_id = None
        
        for api in apis.get('items', []):
            if 'video-engagement-optimizer' in api.get('name', ''):
                api_id = api['id']
                break
        
        if not api_id:
            print("❌ Video Engagement Optimizer API Gateway not found")
            print("   Make sure you've deployed the backend infrastructure first:")
            print("   cd infrastructure && python deploy_agent.py")
            return None, None
        
        # Get the API URL from the API Gateway response
        api_url = f"https://{api_id}.execute-api.{apigateway.meta.region_name}.amazonaws.com/prod/analyze"
        
        # Find the API key by checking which one is actually associated with a usage plan
        api_keys = apigateway.get_api_keys()
        api_key = None
        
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
                        break
                
                if api_key:
                    break
        
        if not api_key:
            print("❌ API key not found")
            return api_url, None
        
        print(f"✅ Found API Gateway: {api_url}")
        print(f"✅ Found API Key...")
        
        return api_url, api_key
        
    except Exception as e:
        print(f"❌ Error accessing AWS API Gateway: {e}")
        print("   Make sure your AWS credentials are configured:")
        print("   aws configure")
        return None, None


def start_frontend_server(api_url, api_key):
    """Start the frontend server with secure environment variables."""
    try:
        # Set up environment for the frontend process
        env = os.environ.copy()
        env['NEXT_PUBLIC_AGENTCORE_ENDPOINT'] = api_url
        env['NEXT_PUBLIC_API_KEY'] = api_key
        
        print("🚀 Starting frontend server...")
        print(f"   API Endpoint: {api_url}")
        print("\n📱 Frontend will be available at: http://localhost:3000")
        print("   Press Ctrl+C to stop the server\n")
        
        # Start the Next.js development server
        result = subprocess.run(['npm', 'run', 'dev'], env=env, cwd=os.getcwd())  # nosec B603,B607
        return result.returncode == 0
        
    except KeyboardInterrupt:
        print("\n👋 Frontend server stopped")
        return True
    except Exception as e:
        print(f"❌ Error starting frontend server: {e}")
        print("   Make sure you've installed dependencies:")
        print("   npm install")
        return False


def main():
    """Main function to securely start the frontend."""
    parser = argparse.ArgumentParser(description='Secure frontend launcher for Video Engagement Optimizer')
    parser.add_argument('--region', 
                       help='AWS region (default: from AWS_REGION env var or AWS config)')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🔐 SECURE FRONTEND LAUNCHER")
    print("=" * 60)
    
    # Check if we're in the frontend directory
    if not os.path.exists('package.json'):
        print("❌ Please run this script from the frontend directory:")
        print("   cd frontend")
        print("   python start-frontend.py")
        return False
    
    # Check if node_modules exists
    if not os.path.exists('node_modules'):
        print("📦 Installing frontend dependencies...")
        try:
            subprocess.run(['npm', 'install'], check=True)  # nosec B603,B607
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies")
            return False
    
    # Get API Gateway configuration securely
    print("🔍 Fetching API Gateway configuration...")
    api_url, api_key = get_api_gateway_config(region=args.region)
    
    if not api_url or not api_key:
        print("\n❌ Failed to get API Gateway configuration")
        print("   Ensure the backend is deployed and AWS credentials are configured")
        return False
    
    # Start the frontend server
    return start_frontend_server(api_url, api_key)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

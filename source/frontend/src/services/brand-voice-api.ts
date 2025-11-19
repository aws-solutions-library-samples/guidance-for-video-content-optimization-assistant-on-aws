import { AnalysisRequest, AnalysisResponse, BrandVoiceProfile } from '@/types/brand-voice'

// Configuration for AgentCore endpoint
interface AgentCoreConfig {
  endpoint: string
}

// Get AgentCore configuration from environment
const getAgentCoreConfig = (): AgentCoreConfig => {
  const endpoint = process.env.NEXT_PUBLIC_AGENTCORE_ENDPOINT || ''
  
  return { endpoint }
}

// Generate unique session ID
const generateSessionId = (): string => {
  return `frontend-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
}



export class BrandVoiceAPI {
  private static config = getAgentCoreConfig()

  /**
   * Analyze brand voice using streaming AgentCore runtime
   */
  static async analyzeBrandVoice(
    request: AnalysisRequest, 
    onProgress?: (chunk: string) => void,
    taskType: 'brand_voice' | 'channel_assessment' = 'brand_voice'
  ): Promise<AnalysisResponse> {
    const config = this.config

    console.log('🤖 Connecting to AgentCore:', config)

    // Check if AgentCore endpoint is configured
    if (!config.endpoint) {
      return {
        success: false,
        error: 'AgentCore endpoint not configured. Please set NEXT_PUBLIC_AGENTCORE_ENDPOINT environment variable.'
      }
    }

    return await this.callStreamingAgentCore(request, config, onProgress, taskType)
  }

  /**
   * Call streaming AgentCore runtime via API Gateway
   */
  private static async callStreamingAgentCore(
    request: AnalysisRequest, 
    config: AgentCoreConfig,
    onProgress?: (chunk: string) => void,
    taskType: 'brand_voice' | 'channel_assessment' = 'brand_voice'
  ): Promise<AnalysisResponse> {
    const apiKey = process.env.NEXT_PUBLIC_API_KEY
    if (!apiKey) {
      throw new Error('API key not configured. Set NEXT_PUBLIC_API_KEY environment variable.')
    }

    // Step 1: Start streaming analysis
    const startPayload = {
      request_type: 'start_stream',
      prompt: taskType === 'brand_voice' 
        ? `Analyze the brand voice of ${request.channelName}`
        : `Assess the performance of ${request.channelName}`,
      task_type: taskType
    }

    console.log('📡 Starting streaming analysis:', startPayload)

    const startResponse = await fetch(config.endpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-API-Key': apiKey,
      },
      body: JSON.stringify(startPayload)
    })

    if (!startResponse.ok) {
      throw new Error(`Failed to start stream: ${startResponse.status} ${startResponse.statusText}`)
    }

    const startResult = await startResponse.json()
    console.log('✅ Stream started:', startResult)

    if (!startResult.stream_id) {
      throw new Error('Failed to get stream ID from start response')
    }

    // Step 2: Poll for chunks
    return await this.pollForChunks(config, apiKey, startResult.stream_id, request.channelName, onProgress, taskType)
  }

  /**
   * Poll for streaming chunks until completion
   */
  private static async pollForChunks(
    config: AgentCoreConfig,
    apiKey: string,
    streamId: string,
    channelName: string,
    onProgress?: (chunk: string) => void,
    taskType: 'brand_voice' | 'channel_assessment' = 'brand_voice'
  ): Promise<AnalysisResponse> {
    let lastTimestamp = '1970-01-01T00:00:00.000000Z'
    let fullResult = ''
    let consecutiveErrors = 0
    const maxAttempts = 60
    const baseDelay = 3000 // Start with 3 seconds

    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      // Exponential backoff: increase delay after errors
      const delay = consecutiveErrors > 0 
        ? Math.min(baseDelay * Math.pow(2, consecutiveErrors), 30000) // Max 30 seconds
        : baseDelay
      
      await new Promise(resolve => setTimeout(resolve, delay))

      const chunksPayload = {
        request_type: 'get_chunks',
        stream_id: streamId,
        since_timestamp: lastTimestamp
      }

      try {
        const response = await fetch(config.endpoint, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-API-Key': apiKey,
          },
          body: JSON.stringify(chunksPayload)
        })

        if (!response.ok) {
          consecutiveErrors++
          if (response.status === 429) { // Throttling
            console.warn(`Throttling detected, backing off for ${delay}ms`);
            await new Promise(resolve => setTimeout(resolve, delay * 2))
          } else {
            console.warn(`Chunk request failed: ${response.status}`);
          }
          continue
        }
        
        // Reset error count on successful request
        consecutiveErrors = 0

        const chunksResult = await response.json()

        if (chunksResult.error) {
          throw new Error(`Chunk error: ${chunksResult.error}`)
        }

        const chunks = chunksResult.chunks || []
        const isComplete = chunksResult.is_complete || false

        // Process new chunks
        for (const chunk of chunks) {
          const contentType = chunk.content_type || 'analysis'
          
          // Only include analysis content in the final result
          if (contentType === 'analysis') {
            fullResult += chunk.content_delta
          }
          
          lastTimestamp = chunk.timestamp > lastTimestamp ? chunk.timestamp : lastTimestamp
          
          // Call progress callback for all content types
          if (onProgress) {
            // Prefix status updates for UI differentiation
            const displayContent = contentType === 'status_update' 
              ? `[STATUS] ${chunk.content_delta}` 
              : chunk.content_delta
            onProgress(displayContent)
          }
        }

        if (isComplete) {
          console.log('✅ Streaming completed, total length:', fullResult.length)
          
          const response: AnalysisResponse = {
            success: true,
            data: {
              channelName: channelName,
              channelId: 'agentcore-analyzed',
              toneAnalysis: taskType === 'brand_voice' ? fullResult : 'Channel analysis completed',
              vocabularyPatterns: '',
              styleCharacteristics: '',
              audienceConnection: '',
              confidenceScore: 0.85,
              analyzedVideos: 15,
              analyzedAt: new Date().toISOString()
            }
          }
          
          // Add performance data for channel assessment
          if (taskType === 'channel_assessment') {
            response.performance_data = {
              summary: fullResult,
              top_performers: [],
              bottom_performers: [],
              insights: [],
              recommendations: []
            }
          }
          
          return response
        }
      } catch (error) {
        consecutiveErrors++
        console.error('Error polling chunks:', error)
        
        // Handle throttling errors specifically
        if (error instanceof Error && error.message.includes('throttling')) {
          const backoffDelay = Math.min(baseDelay * Math.pow(2, consecutiveErrors), 60000)
          console.warn(`Throttling error, backing off for ${backoffDelay}ms`)
          await new Promise(resolve => setTimeout(resolve, backoffDelay))
        }
        
        // Continue polling unless it's a critical error
        if (error instanceof Error && error.message.includes('Chunk error:')) {
          throw error
        }
      }
    }

    throw new Error('Streaming analysis timed out after 2 minutes')
  }



  /**
   * Test API Gateway connectivity
   */
  static async testConnection(): Promise<{ success: boolean; message: string; endpoint?: string }> {
    const config = this.config

    if (!config.endpoint) {
      return {
        success: false,
        message: 'API endpoint not configured. Set NEXT_PUBLIC_AGENTCORE_ENDPOINT environment variable.',
        endpoint: 'Not configured'
      }
    }

    const apiKey = process.env.NEXT_PUBLIC_API_KEY
    if (!apiKey) {
      return {
        success: false,
        message: 'API key not configured. Set NEXT_PUBLIC_API_KEY environment variable.',
        endpoint: config.endpoint
      }
    }

    const startTime = Date.now()
    
    try {
      // First try OPTIONS request to test CORS
      const optionsResponse = await fetch(config.endpoint, {
        method: 'OPTIONS',
        headers: {
          'Origin': window.location.origin,
          'Access-Control-Request-Method': 'POST',
          'Access-Control-Request-Headers': 'Content-Type,X-API-Key'
        }
      })

      // If OPTIONS fails, it might be a CORS issue
      if (!optionsResponse.ok) {
        console.warn('OPTIONS request failed, trying POST anyway')
      }

      // Test with a simple request
      const response = await fetch(config.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          'X-API-Key': apiKey,
        },
        body: JSON.stringify({
          request_type: 'start_stream',
          prompt: 'Analyze the brand voice of MrBeast'
        })
      })

      if (response.ok) {
        // Read and log the actual response
        const responseText = await response.text()
        console.log('🔍 Test connection response:', responseText)
        
        // Try to parse as JSON to check for errors
        try {
          const responseData = JSON.parse(responseText)
          if (responseData.error) {
            return {
              success: false,
              message: `API returned error: ${responseData.error}`,
              endpoint: config.endpoint
            }
          }
        } catch {
          // Not JSON, that's fine
        }
        
        return {
          success: true,
          message: `API Gateway connection successful. Response: ${responseText.substring(0, 100)}...`,
          endpoint: config.endpoint
        }
      }

      // Handle specific error cases
      let errorMessage = `HTTP ${response.status}: ${response.statusText}`
      try {
        const errorData = await response.json()
        errorMessage = errorData.error || errorData.message || errorMessage
      } catch {
        // If we can't parse the error response, use the status text
      }

      throw new Error(errorMessage)
    } catch (error) {
      const duration = Date.now() - startTime
      
      // Handle timeout errors specifically
      if (error instanceof Error && error.message.includes('CORS') && duration > 28000) {
        return {
          success: false,
          message: 'Connection test timed out after 30 seconds. The API may be slow to respond.',
          endpoint: config.endpoint
        }
      } else if (error instanceof Error && error.message.includes('CORS')) {
        return {
          success: false,
          message: 'CORS error - check if the endpoint is accessible and properly configured',
          endpoint: config.endpoint
        }
      } else if (error instanceof TypeError && error.message.includes('fetch')) {
        return {
          success: false,
          message: 'Network error - check if the endpoint is accessible',
          endpoint: config.endpoint
        }
      }

      return {
        success: false,
        message: `API connection failed: ${error instanceof Error ? error.message : String(error)}`,
        endpoint: config.endpoint
      }
    }
  }

  /**
   * Get current configuration
   */
  static getConfig(): AgentCoreConfig {
    return { ...this.config }
  }

  /**
   * Update AgentCore endpoint (for testing)
   */
  static setEndpoint(endpoint: string): void {
    this.config = { ...this.config, endpoint }
    console.log('🔧 AgentCore endpoint updated:', endpoint)
  }
}

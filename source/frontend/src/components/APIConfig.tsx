'use client'

import { useState } from 'react'
import { BrandVoiceAPI } from '@/services/brand-voice-api'

interface APIConfigProps {
  className?: string
}

export default function APIConfig({ className = '' }: APIConfigProps) {
  const [config, setConfig] = useState(BrandVoiceAPI.getConfig())
  const [connectionStatus, setConnectionStatus] = useState<{
    success: boolean
    message: string
    endpoint?: string
  } | null>(null)
  const [isTestingConnection, setIsTestingConnection] = useState(false)
  const [customEndpoint, setCustomEndpoint] = useState(config.endpoint || '')

  const handleEndpointChange = (endpoint: string) => {
    setCustomEndpoint(endpoint)
    BrandVoiceAPI.setEndpoint(endpoint)
    setConfig(BrandVoiceAPI.getConfig())
    setConnectionStatus(null) // Clear previous status
  }

  const testConnection = async () => {
    setIsTestingConnection(true)
    try {
      const result = await BrandVoiceAPI.testConnection()
      setConnectionStatus(result)
    } catch (error) {
      setConnectionStatus({
        success: false,
        message: `Test failed: ${error instanceof Error ? error.message : String(error)}`
      })
    } finally {
      setIsTestingConnection(false)
    }
  }

  return (
    <div className={`bg-white rounded-lg shadow-sm border border-gray-200 p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-gray-900 mb-4">AgentCore Configuration</h3>
      
      <div className="space-y-4">
        {/* AgentCore Endpoint Configuration */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            AgentCore Runtime Endpoint
          </label>
          <input
            type="url"
            value={customEndpoint}
            onChange={(e) => handleEndpointChange(e.target.value)}
            placeholder="https://your-agentcore-endpoint.amazonaws.com"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
          <p className="text-xs text-gray-500 mt-1">
            URL of your deployed AgentCore runtime endpoint (leave empty to use mock data)
          </p>
        </div>

        {/* Connection Test */}
        <div>
          <button
            onClick={testConnection}
            disabled={isTestingConnection}
            className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isTestingConnection ? (
              <>
                <svg className="animate-spin -ml-1 mr-3 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Testing...
              </>
            ) : (
              'Test Connection'
            )}
          </button>
        </div>

        {/* Connection Status */}
        {connectionStatus && (
          <div className={`rounded-md p-3 ${
            connectionStatus.success 
              ? 'bg-green-50 border border-green-200' 
              : 'bg-red-50 border border-red-200'
          }`}>
            <div className="flex">
              <div className="flex-shrink-0">
                {connectionStatus.success ? (
                  <svg className="h-5 w-5 text-green-400" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                ) : (
                  <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                  </svg>
                )}
              </div>
              <div className="ml-3">
                <h3 className={`text-sm font-medium ${
                  connectionStatus.success ? 'text-green-800' : 'text-red-800'
                }`}>
                  {connectionStatus.success ? 'Connection Successful' : 'Connection Failed'}
                </h3>
                <div className={`mt-2 text-sm ${
                  connectionStatus.success ? 'text-green-700' : 'text-red-700'
                }`}>
                  {connectionStatus.endpoint && (
                    <p><strong>Endpoint:</strong> {connectionStatus.endpoint}</p>
                  )}
                  <p>{connectionStatus.message}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Current Configuration Summary */}
        <div className="bg-gray-50 rounded-md p-3">
          <h4 className="text-sm font-medium text-gray-900 mb-2">Current Configuration</h4>
          <div className="text-xs text-gray-600 space-y-1">
            <p><strong>Mode:</strong> {config.endpoint ? 'AgentCore Runtime' : 'Mock Data'}</p>
            <p><strong>Endpoint:</strong> {config.endpoint || 'Not configured (using mock data)'}</p>
          </div>
        </div>

        {/* Instructions */}
        <div className="bg-blue-50 border border-blue-200 rounded-md p-3">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-blue-400" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-blue-800">
                How to get your AgentCore endpoint
              </h3>
              <div className="mt-2 text-sm text-blue-700">
                <ol className="list-decimal list-inside space-y-1">
                  <li>Deploy the infrastructure: <code className="bg-blue-100 px-1 rounded">cd infrastructure && python deploy_agent.py</code></li>
                  <li>The deployment will output your AgentCore runtime endpoint URL</li>
                  <li>Copy the endpoint URL and paste it above</li>
                  <li>Test the connection to verify it&apos;s working</li>
                </ol>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

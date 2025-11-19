'use client'

import { useState } from 'react'
import { BrandVoiceForm } from '@/components/brand-voice-form'
import { BrandVoiceResults } from '@/components/brand-voice-results'
import APIConfig from '@/components/APIConfig'
import { BrandVoiceAPI } from '@/services/brand-voice-api'
import { AnalysisState } from '@/types/brand-voice'

export function BrandVoiceDiscovery() {
  const [analysisState, setAnalysisState] = useState<AnalysisState>({
    isLoading: false,
    result: null,
    performanceData: null,
    error: null
  })
  const [streamingContent, setStreamingContent] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [showConfig, setShowConfig] = useState(false)
  const [currentTaskType, setCurrentTaskType] = useState<'brand_voice' | 'channel_assessment'>('brand_voice')
  const [cachedResults, setCachedResults] = useState<{
    brand_voice?: { result: BrandVoiceProfile; performanceData?: PerformanceInsights | null }
    channel_assessment?: { result: BrandVoiceProfile; performanceData?: PerformanceInsights | null }
  }>({})

  const handleAnalyze = async (channelName: string, taskType: 'brand_voice' | 'channel_assessment' = 'brand_voice') => {
    setCurrentTaskType(taskType)
    // Immediately transition to results screen with placeholder data
    const placeholderResult = {
      channelName: channelName,
      channelId: 'analyzing',
      toneAnalysis: '',
      vocabularyPatterns: '',
      styleCharacteristics: '',
      audienceConnection: '',
      confidenceScore: 0,
      analyzedVideos: 0,
      analyzedAt: new Date().toISOString()
    }

    setAnalysisState({
      isLoading: true,
      result: placeholderResult,
      performanceData: null,
      error: null
    })
    setStreamingContent('')

    try {
      const response = await BrandVoiceAPI.analyzeBrandVoice(
        { channelName },
        (chunk: string) => {
          // Separate status messages from analysis content
          if (chunk.startsWith('[STATUS]')) {
            setStatusMessage(chunk.replace('[STATUS] ', ''))
          } else {
            setStreamingContent(prev => prev + chunk)
          }
        },
        taskType
      )
      
      if (response.success && response.data) {
        const newState = {
          isLoading: false,
          result: response.data,
          performanceData: response.performance_data || null,
          error: null
        }
        setAnalysisState(newState)
        
        // Cache the results
        setCachedResults(prev => ({
          ...prev,
          [taskType]: {
            result: response.data,
            performanceData: response.performance_data || null
          }
        }))
      } else {
        setAnalysisState({
          isLoading: false,
          result: null,
          performanceData: null,
          error: response.error || 'Analysis failed. Please try again.'
        })
      }
    } catch (err) {
      console.error('Analysis error:', err)
      setAnalysisState({
        isLoading: false,
        result: null,
        performanceData: null,
        error: 'Network error. Please check your connection and try again.'
      })
    } finally {
      setStreamingContent('')
      setStatusMessage('')
    }
  }

  const handleReset = () => {
    setAnalysisState({
      isLoading: false,
      result: null,
      performanceData: null,
      error: null
    })
    setStreamingContent('')
    setStatusMessage('')
    setCachedResults({})
    setCurrentTaskType('brand_voice')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* API Configuration Toggle */}
      <div className="fixed top-4 right-4 z-50">
        <button
          onClick={() => setShowConfig(!showConfig)}
          className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          title="API Configuration"
        >
          <svg className="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          Config
        </button>
      </div>

      {/* API Configuration Panel */}
      {showConfig && (
        <div className="fixed inset-0 bg-black bg-opacity-50 z-40 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center p-4 border-b">
              <h2 className="text-xl font-semibold text-gray-900">API Configuration</h2>
              <button
                onClick={() => setShowConfig(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="p-4">
              <APIConfig />
            </div>
          </div>
        </div>
      )}

      <div className="container mx-auto px-4 py-12">
        {!analysisState.result ? (
          <div className="flex items-center justify-center min-h-[60vh]">
            <BrandVoiceForm
              onAnalyze={handleAnalyze}
              isLoading={false}
              error={analysisState.error}
            />
          </div>
        ) : (
          <BrandVoiceResults
            analysis={analysisState.result}
            performanceData={analysisState.performanceData}
            onReset={handleReset}
            isLoading={analysisState.isLoading}
            streamingContent={streamingContent}
            currentTaskType={currentTaskType}
            onTaskTypeChange={(newTaskType) => {
              if (newTaskType !== currentTaskType && analysisState.result) {
                // Check if we have cached results for this task type
                const cached = cachedResults[newTaskType]
                if (cached) {
                  setCurrentTaskType(newTaskType)
                  setAnalysisState({
                    isLoading: false,
                    result: cached.result,
                    performanceData: cached.performanceData || null,
                    error: null
                  })
                  setStatusMessage('')
                } else {
                  // Clear cached result for this task type and re-run
                  setCachedResults(prev => {
                    const updated = { ...prev }
                    delete updated[newTaskType]
                    return updated
                  })
                  handleAnalyze(analysisState.result.channelName, newTaskType)
                }
              }
            }}
            statusMessage={statusMessage}
            onRetry={(taskType) => {
              // Clear cached result for this task type and re-run
              setCachedResults(prev => {
                const updated = { ...prev }
                delete updated[taskType]
                return updated
              })
              handleAnalyze(analysisState.result.channelName, taskType)
            }}
          />
        )}
      </div>
    </div>
  )
}

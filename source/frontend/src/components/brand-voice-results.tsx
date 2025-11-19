'use client'

import React from 'react'
import { ArrowLeft, Calendar, CheckCircle, FileText, MessageCircle, Palette, Users, TrendingUp, RotateCcw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { BrandVoiceProfile, PerformanceInsights as PerformanceInsightsType } from '@/types/brand-voice'
import { PerformanceInsights } from '@/components/performance-insights'
import { useState, useEffect } from 'react'

interface BrandVoiceResultsProps {
  analysis: BrandVoiceProfile
  performanceData?: PerformanceInsightsType | null
  onReset: () => void
  isLoading?: boolean
  streamingContent?: string
  currentTaskType?: 'brand_voice' | 'channel_assessment'
  onTaskTypeChange?: (taskType: 'brand_voice' | 'channel_assessment') => void
  statusMessage?: string
  onRetry?: (taskType: 'brand_voice' | 'channel_assessment') => void
}

interface AnalysisSectionProps {
  title: string
  content: string
  icon: React.ReactNode
}

function AnalysisSection({ title, content, icon, onRetry }: AnalysisSectionProps & { onRetry?: () => void }) {
  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="text-lg font-semibold text-gray-900 flex items-center justify-between">
          <div className="flex items-center">
            <div className="bg-red-50 p-2 rounded-lg mr-3">
              {icon}
            </div>
            {title}
          </div>
          {onRetry && (
            <Button 
              variant="outline" 
              size="sm"
              onClick={onRetry}
              className="flex items-center"
            >
              <RotateCcw className="h-3 w-3 mr-1" />
              Retry
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="prose prose-sm max-w-none">
          <div 
            className="text-gray-700 whitespace-pre-line leading-relaxed"
          >
            {/* Safely render markdown-style bold text without dangerouslySetInnerHTML */}
            {content.split(/(\*\*.*?\*\*)/).map((part, index) => {
              if (part.startsWith('**') && part.endsWith('**')) {
                return <strong key={index} className="font-semibold text-gray-900">{part.slice(2, -2)}</strong>;
              }
              return part;
            })}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function ConfidenceIndicator({ score }: { score: number }) {
  const percentage = Math.round(score * 100)
  const getColor = (score: number) => {
    if (score >= 0.8) return 'bg-green-500'
    if (score >= 0.6) return 'bg-yellow-500'
    return 'bg-red-500'
  }

  return (
    <div className="flex items-center space-x-2">
      <div className="flex-1 bg-gray-200 rounded-full h-2">
        <div 
          className={`h-2 rounded-full transition-all duration-500 ${getColor(score)}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className="text-sm font-medium text-gray-700">{percentage}%</span>
    </div>
  )
}

export function BrandVoiceResults({ analysis, performanceData, onReset, isLoading, streamingContent, currentTaskType, onTaskTypeChange, statusMessage, onRetry }: BrandVoiceResultsProps) {
  const [activeTab, setActiveTab] = useState<'brand-voice' | 'performance'>('brand-voice')
  
  // Sync tab with currentTaskType prop changes
  useEffect(() => {
    setActiveTab(currentTaskType === 'channel_assessment' ? 'performance' : 'brand-voice')
  }, [currentTaskType])
  
  // Sync active tab with current task type
  React.useEffect(() => {
    setActiveTab(currentTaskType === 'channel_assessment' ? 'performance' : 'brand-voice')
  }, [currentTaskType])
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="w-full max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <CardTitle className="text-2xl font-bold text-gray-900 flex items-center">
                <CheckCircle className="h-6 w-6 text-green-500 mr-2" />
                {analysis.channelName}
              </CardTitle>
              <p className="text-gray-600">Brand voice analysis complete</p>
            </div>
            <Button 
              variant="outline" 
              onClick={onReset}
              className="flex items-center"
            >
              <ArrowLeft className="h-4 w-4 mr-2" />
              Analyze Another Channel
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <div className="flex items-center text-sm text-gray-600">
                <FileText className="h-4 w-4 mr-2" />
                Videos Analyzed
              </div>
              <p className="text-2xl font-bold text-gray-900">{analysis.analyzedVideos}</p>
            </div>
            
            <div className="space-y-2">
              <div className="flex items-center text-sm text-gray-600">
                <CheckCircle className="h-4 w-4 mr-2" />
                Confidence Score
              </div>
              <ConfidenceIndicator score={analysis.confidenceScore} />
            </div>
            
            <div className="space-y-2">
              <div className="flex items-center text-sm text-gray-600">
                <Calendar className="h-4 w-4 mr-2" />
                Analyzed
              </div>
              <p className="text-sm text-gray-900">{formatDate(analysis.analyzedAt)}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Tab Navigation */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg">
            <button
              onClick={() => {
                setActiveTab('brand-voice')
                if (currentTaskType !== 'brand_voice' && onTaskTypeChange) {
                  onTaskTypeChange('brand_voice')
                }
              }}
              className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
                activeTab === 'brand-voice'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <MessageCircle className="h-4 w-4 inline mr-2" />
              Brand Voice
            </button>
            <button
              onClick={() => {
                setActiveTab('performance')
                if (currentTaskType !== 'channel_assessment' && onTaskTypeChange) {
                  onTaskTypeChange('channel_assessment')
                }
              }}
              className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
                activeTab === 'performance'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <TrendingUp className="h-4 w-4 inline mr-2" />
              Channel Analysis
            </button>
          </div>
        </CardContent>
      </Card>

      {/* Analysis Results */}
      {isLoading ? (
        // Show streaming progress
        <Card>
          <CardHeader>
            <CardTitle className="text-xl font-semibold text-gray-900 flex items-center">
              <div className="bg-blue-50 p-2 rounded-lg mr-3">
                <MessageCircle className="h-5 w-5 text-blue-600" />
              </div>
              Brand Voice Analysis
              <div className="ml-3 flex items-center">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                <span className="ml-2 text-sm text-blue-600">Analyzing...</span>
              </div>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {streamingContent ? (
              <div className="bg-gray-50 rounded-lg p-4 min-h-[200px] max-h-[400px] overflow-y-auto">
                <div className="text-gray-700 whitespace-pre-wrap leading-relaxed">
                  {streamingContent}
                  <span className="inline-block w-2 h-4 bg-blue-500 ml-1 animate-pulse"></span>
                </div>
              </div>
            ) : (
              <div className="bg-gray-50 rounded-lg p-4 min-h-[200px] flex items-center justify-center">
                <div className="text-center">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                  <p className="text-gray-600">Starting analysis...</p>
                  <p className="text-sm text-gray-500 mt-1">Fetching channel data and analyzing content</p>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      ) : activeTab === 'brand-voice' ? (
        analysis.vocabularyPatterns || analysis.styleCharacteristics || analysis.audienceConnection ? (
          // Show structured analysis in grid
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <AnalysisSection
              title="Tone & Voice"
              content={analysis.toneAnalysis}
              icon={<MessageCircle className="h-5 w-5 text-red-600" />}
            />
            
            <AnalysisSection
              title="Vocabulary & Language"
              content={analysis.vocabularyPatterns}
              icon={<FileText className="h-5 w-5 text-red-600" />}
            />
            
            <AnalysisSection
              title="Style & Format"
              content={analysis.styleCharacteristics}
              icon={<Palette className="h-5 w-5 text-red-600" />}
            />
            
            <AnalysisSection
              title="Audience Connection"
              content={analysis.audienceConnection}
              icon={<Users className="h-5 w-5 text-red-600" />}
            />
          </div>
        ) : (
          // Show single comprehensive analysis
          <div className="grid grid-cols-1 gap-6">
            <AnalysisSection
              title="Brand Voice Analysis"
              content={analysis.toneAnalysis}
              icon={<MessageCircle className="h-5 w-5 text-red-600" />}
              onRetry={() => onRetry?.('brand_voice')}
            />
          </div>
        )
      ) : (
        // Performance Analysis Tab
        performanceData ? (
          <div className="space-y-6">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg font-semibold text-gray-900 flex items-center justify-between">
                  <div className="flex items-center">
                    <div className="bg-blue-50 p-2 rounded-lg mr-3">
                      <TrendingUp className="h-5 w-5 text-blue-600" />
                    </div>
                    Channel Analysis
                  </div>
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => onRetry?.('channel_assessment')}
                    className="flex items-center"
                  >
                    <RotateCcw className="h-3 w-3 mr-1" />
                    Retry
                  </Button>
                </CardTitle>
              </CardHeader>
            </Card>
            <PerformanceInsights data={performanceData} />
          </div>
        ) : (
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-lg font-semibold text-gray-900 flex items-center justify-between">
                <div className="flex items-center">
                  <div className="bg-gray-50 p-2 rounded-lg mr-3">
                    <TrendingUp className="h-5 w-5 text-gray-400" />
                  </div>
                  Channel Analysis
                </div>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => onRetry?.('channel_assessment')}
                  className="flex items-center"
                >
                  <RotateCcw className="h-3 w-3 mr-1" />
                  Retry
                </Button>
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="text-center py-8">
                <TrendingUp className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-900 mb-2">Channel Analysis Unavailable</h3>
                <p className="text-gray-600">Channel analysis data is not available for this analysis.</p>
              </div>
            </CardContent>
          </Card>
        )
      )}

      {/* Status Message Area */}
      {(isLoading || statusMessage) && (
        <Card className="border-blue-200 bg-blue-50">
          <CardContent className="pt-4">
            <div className="flex items-center justify-center space-x-2">
              {isLoading && (
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
              )}
              <span className="text-blue-800 text-sm font-medium">
                {statusMessage || 'Processing...'}
              </span>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Action Buttons */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Button variant="outline" className="flex items-center">
              <FileText className="h-4 w-4 mr-2" />
              Export Analysis
            </Button>
            <Button variant="outline" className="flex items-center">
              <Users className="h-4 w-4 mr-2" />
              Compare with Similar Channels
            </Button>
            <Button className="flex items-center">
              <Palette className="h-4 w-4 mr-2" />
              Optimize My Content
            </Button>
          </div>
          <p className="text-center text-sm text-gray-500 mt-4">
            Ready to optimize your content? These features are coming soon!
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

'use client'

import { useState } from 'react'
import { Search, Youtube } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { LoadingSpinner } from '@/components/ui/loading-spinner'

interface BrandVoiceFormProps {
  onAnalyze: (channelName: string, taskType: 'brand_voice' | 'channel_assessment') => void
  isLoading: boolean
  error: string | null
}

export function BrandVoiceForm({ onAnalyze, isLoading, error }: BrandVoiceFormProps) {
  const [channelName, setChannelName] = useState('')
  const [taskType, setTaskType] = useState<'brand_voice' | 'channel_assessment'>('brand_voice')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (channelName.trim() && !isLoading) {
      onAnalyze(channelName.trim(), taskType)
    }
  }

  const handleExampleClick = (example: string) => {
    setChannelName(example)
  }

  return (
    <Card className="w-full max-w-2xl mx-auto">
      <CardHeader className="text-center">
        <div className="flex items-center justify-center mb-4">
          <div className="bg-red-100 p-3 rounded-full">
            <Youtube className="h-8 w-8 text-red-600" />
          </div>
        </div>
        <CardTitle className="text-3xl font-bold text-gray-900">
          YouTube Channel Analysis
        </CardTitle>
        <CardDescription className="text-lg text-gray-600">
          Analyze YouTube channels for brand voice insights or channel performance
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-4">
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Analysis Type
              </label>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  type="button"
                  variant={taskType === 'brand_voice' ? 'default' : 'outline'}
                  onClick={() => setTaskType('brand_voice')}
                  disabled={isLoading}
                  className="text-sm"
                >
                  Brand Voice
                </Button>
                <Button
                  type="button"
                  variant={taskType === 'channel_assessment' ? 'default' : 'outline'}
                  onClick={() => setTaskType('channel_assessment')}
                  disabled={isLoading}
                  className="text-sm"
                >
                  Channel Analysis
                </Button>
              </div>
            </div>
            
            <div className="space-y-2">
              <label htmlFor="channel-name" className="block text-sm font-medium text-gray-700">
                YouTube Channel Name or URL
              </label>
              <div className="relative">
                <Input
                  id="channel-name"
                  type="text"
                  value={channelName}
                  onChange={(e) => setChannelName(e.target.value)}
                  placeholder="e.g., MrBeast, @channelname, or full URL"
                  className="pl-10"
                  disabled={isLoading}
                />
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              </div>
            </div>
          </div>
          
          <Button 
            type="submit" 
            className="w-full h-12 text-base font-semibold"
            disabled={isLoading || !channelName.trim()}
          >
            {isLoading ? (
              <>
                <LoadingSpinner size="sm" className="mr-2" />
                {taskType === 'brand_voice' ? 'Analyzing Brand Voice...' : 'Analyzing Channel...'}
              </>
            ) : (
              <>
                <Search className="mr-2 h-4 w-4" />
                {taskType === 'brand_voice' ? 'Discover Brand Voice' : 'Analyze Channel'}
              </>
            )}
          </Button>
        </form>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-red-800 text-sm">{error}</p>
          </div>
        )}

        {!isLoading && (
          <div className="space-y-3">
            <p className="text-sm font-medium text-gray-700">Try these examples:</p>
            <div className="flex flex-wrap gap-2">
              {['MrBeast', 'MKBHD', 'Veritasium', 'Kurzgesagt'].map((example) => (
                <Button
                  key={example}
                  variant="outline"
                  size="sm"
                  onClick={() => handleExampleClick(example)}
                  className="text-xs"
                >
                  {example}
                </Button>
              ))}
            </div>
          </div>
        )}


      </CardContent>
    </Card>
  )
}

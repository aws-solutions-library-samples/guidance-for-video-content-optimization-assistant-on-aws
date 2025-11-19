export interface BrandVoiceProfile {
  channelName: string
  channelId: string
  toneAnalysis: string
  vocabularyPatterns: string
  styleCharacteristics: string
  audienceConnection: string
  confidenceScore: number
  analyzedVideos: number
  analyzedAt: string
}

export interface AnalysisRequest {
  channelName: string
}

export interface AnalysisResponse {
  success: boolean
  data?: BrandVoiceProfile
  performance_data?: PerformanceInsights
  error?: string
}

export interface VideoPerformance {
  title: string
  engagement_rate: number
  view_count: number
  thumbnail_url: string
}

export interface PerformanceInsights {
  summary?: string
  avg_engagement_rate?: number
  topPerformers?: VideoPerformance[]
  bottomPerformers?: VideoPerformance[]
  top_performers?: VideoPerformance[]
  bottom_performers?: VideoPerformance[]
  insights?: string[]
  recommendations?: string[]
}

export interface AnalysisState {
  isLoading: boolean
  result: BrandVoiceProfile | null
  performanceData: PerformanceInsights | null
  error: string | null
}

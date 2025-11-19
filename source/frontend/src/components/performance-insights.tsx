'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { PerformanceInsights, VideoPerformance } from '@/types/brand-voice'

interface PerformanceInsightsProps {
  data: PerformanceInsights
}

function VideoCard({ video, type }: { video: VideoPerformance; type: 'top' | 'bottom' }) {
  return (
    <div className="border rounded-lg p-3 space-y-2">
      {video.thumbnail_url && (
        <img 
          src={video.thumbnail_url} 
          alt={video.title}
          className="w-full h-24 object-cover rounded"
        />
      )}
      <h4 className="text-sm font-medium line-clamp-2">{video.title}</h4>
      <div className="text-xs text-gray-600 space-y-1">
        <div>Engagement: {video.engagement_rate.toFixed(2)}%</div>
        <div>Views: {video.view_count.toLocaleString()}</div>
      </div>
    </div>
  )
}

export function PerformanceInsights({ data }: PerformanceInsightsProps) {
  return (
    <div className="space-y-6">
      {data.summary && (
        <Card>
          <CardHeader>
            <CardTitle>Channel Analysis</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="prose prose-sm max-w-none">
              <div 
                className="text-gray-700 whitespace-pre-line leading-relaxed"
              >
                {/* Safely render markdown-style bold text without dangerouslySetInnerHTML */}
                {data.summary.split(/(\*\*.*?\*\*)/).map((part, index) => {
                  if (part.startsWith('**') && part.endsWith('**')) {
                    return <strong key={index} className="font-semibold text-gray-900">{part.slice(2, -2)}</strong>;
                  }
                  return part;
                })}
              </div>
            </div>
          </CardContent>
        </Card>
      )}
      
      {data.avg_engagement_rate && (
        <Card>
          <CardHeader>
            <CardTitle>Performance Overview</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-lg font-semibold">
              Average Engagement Rate: {data.avg_engagement_rate.toFixed(2)}%
            </div>
          </CardContent>
        </Card>
      )}

      {(data.top_performers?.length || data.bottom_performers?.length) && (
        <div className="grid md:grid-cols-2 gap-6">
          {data.top_performers?.length && (
            <Card>
              <CardHeader>
                <CardTitle className="text-green-600">Top Performers</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid gap-3">
                  {data.top_performers.map((video, index) => (
                    <VideoCard key={index} video={video} type="top" />
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {data.bottom_performers?.length && (
            <Card>
              <CardHeader>
                <CardTitle className="text-red-600">Bottom Performers</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid gap-3">
                  {data.bottom_performers.map((video, index) => (
                    <VideoCard key={index} video={video} type="bottom" />
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {data.recommendations?.length && (
        <Card>
          <CardHeader>
            <CardTitle>Recommendations</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              {data.recommendations.map((rec, index) => (
                <li key={index} className="flex items-start space-x-2">
                  <span className="text-blue-500 mt-1">•</span>
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
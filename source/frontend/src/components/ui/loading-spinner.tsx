import { cn } from "@/lib/utils"

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

export function LoadingSpinner({ size = 'md', className }: LoadingSpinnerProps) {
  return (
    <div
      className={cn(
        "animate-spin rounded-full border-2 border-gray-300 border-t-red-600",
        {
          "h-4 w-4": size === 'sm',
          "h-8 w-8": size === 'md',
          "h-12 w-12": size === 'lg'
        },
        className
      )}
    />
  )
}

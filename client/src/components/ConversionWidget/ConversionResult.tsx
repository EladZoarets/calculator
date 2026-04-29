import type { ConvertResponse } from '../../types'

interface ConversionResultProps {
  result: ConvertResponse | null
  isLoading: boolean
}

export default function ConversionResult({ result, isLoading }: ConversionResultProps) {
  if (isLoading) return <div className="text-sm text-gray-400 animate-pulse">Converting…</div>
  if (!result) return <div className="text-sm text-gray-500">—</div>
  return (
    <div className="space-y-1">
      <div className="text-xl font-mono font-semibold text-white tabular-nums">
        {new Intl.NumberFormat(undefined, { maximumFractionDigits: 8 }).format(result.result)}
      </div>
      <div className="text-xs text-gray-500">
        factor: {result.factor}
      </div>
    </div>
  )
}

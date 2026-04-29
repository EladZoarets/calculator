import type { EvaluateResponse } from '../../types'

interface ResultDisplayProps {
  result: EvaluateResponse | null
}

function formatNumber(n: number): string {
  if (!isFinite(n)) return String(n)
  if (Math.abs(n) >= 1e15 || (Math.abs(n) < 1e-6 && n !== 0)) {
    return n.toExponential(6)
  }
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 8 }).format(n)
}

export default function ResultDisplay({ result }: ResultDisplayProps) {
  if (!result) {
    return (
      <div className="card text-center text-gray-500 py-8 text-sm">
        Enter an expression above and press Evaluate
      </div>
    )
  }

  return (
    <div className="card space-y-2">
      <div className="text-xs text-gray-500 font-mono truncate">» {result.parsed}</div>
      {result.error ? (
        <div className="flex items-start gap-2 p-3 bg-loss-50/10 border border-loss-500/30 rounded-md">
          <span className="text-loss-500 text-xs font-semibold uppercase tracking-wide shrink-0">Error</span>
          <span className="text-loss-500 text-sm font-mono">{result.error}</span>
        </div>
      ) : (
        <div className="text-2xl font-mono font-semibold text-gain-500 tabular-nums">
          {result.result !== null ? formatNumber(result.result) : '—'}
        </div>
      )}
    </div>
  )
}

import type { HistoryEntry as HistoryEntryType } from '../../types'

interface HistoryEntryProps {
  entry: HistoryEntryType
  onRerun: (expression: string) => void
}

export default function HistoryEntry({ entry, onRerun }: HistoryEntryProps) {
  const time = entry.timestamp.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  return (
    <div className="flex items-start justify-between gap-3 py-2 border-b border-gray-800 last:border-0">
      <div className="flex-1 min-w-0 space-y-0.5">
        <div className="font-mono text-sm text-gray-200 truncate">{entry.expression}</div>
        <div className="flex items-center gap-2">
          {entry.error ? (
            <span className="text-xs text-loss-500 font-mono">{entry.error}</span>
          ) : (
            <span className="text-xs text-gain-500 font-mono tabular-nums">
              = {entry.result !== null ? entry.result.toLocaleString() : '—'}
            </span>
          )}
          <span className="text-xs text-gray-600">{time}</span>
        </div>
      </div>
      <button
        onClick={() => onRerun(entry.expression)}
        className="btn-secondary shrink-0"
        aria-label={`Re-run: ${entry.expression}`}
      >
        Re-run
      </button>
    </div>
  )
}

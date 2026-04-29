import { useCallback } from 'react'
import { useHistory } from '../../hooks/useHistory'
import HistoryList from './HistoryList'

interface HistoryPanelProps {
  onRerun?: (expression: string) => void
}

export default function HistoryPanel({ onRerun }: HistoryPanelProps) {
  const { entries, clearHistory } = useHistory()

  const handleRerun = useCallback((expression: string) => {
    onRerun?.(expression)
  }, [onRerun])

  return (
    <div className="card h-full flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-medium text-gray-300">
          History
          <span className="ml-2 text-xs text-gray-500">({entries.length})</span>
        </h2>
        {entries.length > 0 && (
          <button onClick={clearHistory} className="btn-secondary text-xs">
            Clear
          </button>
        )}
      </div>
      {entries.length === 0 ? (
        <div className="flex-1 flex items-center justify-center text-gray-600 text-sm">
          No calculations yet
        </div>
      ) : (
        <HistoryList entries={entries} onRerun={handleRerun} />
      )}
    </div>
  )
}

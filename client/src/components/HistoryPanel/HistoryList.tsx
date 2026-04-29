import type { HistoryEntry as HistoryEntryType } from '../../types'
import HistoryEntryComponent from './HistoryEntry'

interface HistoryListProps {
  entries: HistoryEntryType[]
  onRerun: (expression: string) => void
}

export default function HistoryList({ entries, onRerun }: HistoryListProps) {
  return (
    <div className="overflow-y-auto max-h-[60vh] divide-y divide-gray-800">
      {entries.map(entry => (
        <HistoryEntryComponent key={entry.id} entry={entry} onRerun={onRerun} />
      ))}
    </div>
  )
}

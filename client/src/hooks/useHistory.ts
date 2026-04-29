import { createContext, useContext, useState, useCallback } from 'react'
import { HistoryEntry } from '../types'

interface HistoryContextValue {
  entries: HistoryEntry[]
  addEntry: (entry: Omit<HistoryEntry, 'id' | 'timestamp'>) => void
  clearHistory: () => void
}

export const HistoryContext = createContext<HistoryContextValue | null>(null)

export function useHistoryState(): HistoryContextValue {
  const [entries, setEntries] = useState<HistoryEntry[]>([])

  const addEntry = useCallback((entry: Omit<HistoryEntry, 'id' | 'timestamp'>) => {
    const newEntry: HistoryEntry = {
      ...entry,
      id: crypto.randomUUID(),
      timestamp: new Date(),
    }
    setEntries(prev => [newEntry, ...prev])
  }, [])

  const clearHistory = useCallback(() => setEntries([]), [])

  return { entries, addEntry, clearHistory }
}

export function useHistory(): HistoryContextValue {
  const ctx = useContext(HistoryContext)
  if (!ctx) throw new Error('useHistory must be used within HistoryContext.Provider')
  return ctx
}

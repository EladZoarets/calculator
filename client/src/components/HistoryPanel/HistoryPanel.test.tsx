import { render, screen, fireEvent } from '@testing-library/react'
import { vi, describe, it, expect } from 'vitest'
import HistoryPanel from './HistoryPanel'
import { HistoryContext } from '../../hooks/useHistory'
import type { HistoryEntry } from '../../types'

const makeEntry = (overrides: Partial<HistoryEntry> = {}): HistoryEntry => ({
  id: crypto.randomUUID(),
  expression: '1+1',
  result: 2,
  error: null,
  timestamp: new Date(),
  ...overrides,
})

function renderWithHistory(entries: HistoryEntry[], onRerun = vi.fn()) {
  return render(
    <HistoryContext.Provider value={{ entries, addEntry: vi.fn(), clearHistory: vi.fn() }}>
      <HistoryPanel onRerun={onRerun} />
    </HistoryContext.Provider>
  )
}

describe('HistoryPanel', () => {
  it('shows empty state when no entries', () => {
    renderWithHistory([])
    expect(screen.getByText(/no calculations yet/i)).toBeInTheDocument()
  })

  it('renders entries', () => {
    renderWithHistory([makeEntry({ expression: 'PV(0.05,10,-1000)' })])
    expect(screen.getByText('PV(0.05,10,-1000)')).toBeInTheDocument()
  })

  it('calls onRerun with expression when Re-run clicked', () => {
    const onRerun = vi.fn()
    renderWithHistory([makeEntry({ expression: 'ROI(500, 1000)' })], onRerun)
    fireEvent.click(screen.getByRole('button', { name: /re-run/i }))
    expect(onRerun).toHaveBeenCalledWith('ROI(500, 1000)')
  })

  it('shows clear button when entries exist', () => {
    renderWithHistory([makeEntry()])
    expect(screen.getByRole('button', { name: /clear/i })).toBeInTheDocument()
  })

  it('does not show clear button when empty', () => {
    renderWithHistory([])
    expect(screen.queryByRole('button', { name: /clear/i })).not.toBeInTheDocument()
  })

  it('shows error entries correctly', () => {
    renderWithHistory([makeEntry({ result: null, error: 'Division by zero' })])
    expect(screen.getByText('Division by zero')).toBeInTheDocument()
  })
})

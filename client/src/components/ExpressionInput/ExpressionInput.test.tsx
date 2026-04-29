import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import ExpressionInput from './ExpressionInput'
import { HistoryContext } from '../../hooks/useHistory'
import type { HistoryEntry } from '../../types'

// Mock useEvaluate
const mockEvaluate = vi.fn()
vi.mock('../../hooks/useEvaluate', () => ({
  useEvaluate: () => ({ evaluate: mockEvaluate, result: null, isLoading: false }),
}))

const mockHistoryContext = {
  entries: [] as HistoryEntry[],
  addEntry: vi.fn(),
  clearHistory: vi.fn(),
}

function renderWithContext(ui: React.ReactElement) {
  return render(
    <HistoryContext.Provider value={mockHistoryContext}>
      {ui}
    </HistoryContext.Provider>
  )
}

describe('ExpressionInput', () => {
  beforeEach(() => { mockEvaluate.mockReset() })

  it('renders textarea and evaluate button', () => {
    renderWithContext(<ExpressionInput />)
    expect(screen.getByRole('textbox')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /evaluate/i })).toBeInTheDocument()
  })

  it('button is disabled when input is empty', () => {
    renderWithContext(<ExpressionInput />)
    expect(screen.getByRole('button', { name: /evaluate/i })).toBeDisabled()
  })

  it('calls evaluate and clears input on submit', async () => {
    mockEvaluate.mockResolvedValue(undefined)
    renderWithContext(<ExpressionInput />)
    await userEvent.type(screen.getByRole('textbox'), 'PV(0.05, 10, -1000)')
    fireEvent.click(screen.getByRole('button', { name: /evaluate/i }))
    await waitFor(() => {
      expect(mockEvaluate).toHaveBeenCalledWith('PV(0.05, 10, -1000)')
      expect(screen.getByRole('textbox')).toHaveValue('')
    })
  })

  it('submits on Ctrl+Enter', async () => {
    mockEvaluate.mockResolvedValue(undefined)
    renderWithContext(<ExpressionInput />)
    const input = screen.getByRole('textbox')
    await userEvent.type(input, '1+1')
    fireEvent.keyDown(input, { key: 'Enter', ctrlKey: true })
    await waitFor(() => expect(mockEvaluate).toHaveBeenCalledWith('1+1'))
  })

  it('shows character count', async () => {
    renderWithContext(<ExpressionInput />)
    await userEvent.type(screen.getByRole('textbox'), 'abc')
    expect(screen.getByText('3/1000')).toBeInTheDocument()
  })
})

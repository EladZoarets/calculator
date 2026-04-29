import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import ConversionWidget from './ConversionWidget'

const mockConvert = vi.fn()
vi.mock('../../hooks/useConvert', () => ({
  useConvert: () => ({ convert: mockConvert, result: null, isLoading: false }),
}))

describe('ConversionWidget', () => {
  beforeEach(() => { mockConvert.mockReset() })

  it('renders category selector and convert button', () => {
    render(<ConversionWidget />)
    expect(screen.getByLabelText(/conversion category/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /convert/i })).toBeInTheDocument()
  })

  it('calls convert with correct payload', async () => {
    mockConvert.mockResolvedValue(undefined)
    render(<ConversionWidget />)
    await userEvent.type(screen.getByLabelText(/value to convert/i), '500')
    fireEvent.click(screen.getByRole('button', { name: /convert/i }))
    await waitFor(() => {
      expect(mockConvert).toHaveBeenCalledWith(
        expect.objectContaining({ value: 500, category: 'rate' })
      )
    })
  })

  it('resets units when category changes', async () => {
    render(<ConversionWidget />)
    const categorySelect = screen.getByLabelText(/conversion category/i)
    await userEvent.selectOptions(categorySelect, 'time')
    expect(screen.getByLabelText(/^from$/i)).toHaveValue('days')
  })

  it('convert button is disabled when input is empty', () => {
    render(<ConversionWidget />)
    expect(screen.getByRole('button', { name: /convert/i })).toBeDisabled()
  })
})

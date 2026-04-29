import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import ResultDisplay from './ResultDisplay'

describe('ResultDisplay', () => {
  it('shows placeholder when result is null', () => {
    render(<ResultDisplay result={null} />)
    expect(screen.getByText(/enter an expression/i)).toBeInTheDocument()
  })

  it('displays numeric result', () => {
    render(<ResultDisplay result={{ result: 772.17, error: null, parsed: 'PV(0.05,10,-100)' }} />)
    expect(screen.getByText('772.17')).toBeInTheDocument()
  })

  it('displays error badge', () => {
    render(<ResultDisplay result={{ result: null, error: 'Division by zero', parsed: '1/0' }} />)
    expect(screen.getByText('Division by zero')).toBeInTheDocument()
    expect(screen.getByText(/error/i)).toBeInTheDocument()
  })

  it('shows parsed expression', () => {
    render(<ResultDisplay result={{ result: 2, error: null, parsed: '1+1' }} />)
    expect(screen.getByText(/» 1\+1/)).toBeInTheDocument()
  })
})

import { useState, useCallback, KeyboardEvent } from 'react'
import { useEvaluate } from '../../hooks/useEvaluate'

interface ExpressionInputProps {
  onExpressionSet?: (expression: string) => void
  initialExpression?: string
}

export default function ExpressionInput({ onExpressionSet, initialExpression = '' }: ExpressionInputProps) {
  const [expression, setExpression] = useState(initialExpression)
  const { evaluate, isLoading } = useEvaluate()

  // Allow parent (HistoryPanel re-run) to set the expression
  const handleSetExpression = useCallback((expr: string) => {
    setExpression(expr)
    onExpressionSet?.(expr)
  }, [onExpressionSet])

  const handleSubmit = useCallback(async () => {
    const trimmed = expression.trim()
    if (!trimmed || isLoading) return
    await evaluate(trimmed)
    setExpression('')
  }, [expression, evaluate, isLoading])

  const handleKeyDown = useCallback((e: KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault()
      handleSubmit()
    }
  }, [handleSubmit])

  return (
    <div className="card space-y-3">
      <label className="block text-sm font-medium text-gray-300">
        Expression
        <span className="ml-2 text-xs text-gray-500">(Ctrl+Enter to evaluate)</span>
      </label>
      <textarea
        value={expression}
        onChange={e => setExpression(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="e.g. PV(0.05, 10, -1000) or 1000 * (1 + 0.05)^10"
        rows={3}
        maxLength={1000}
        className="input-field resize-none"
        aria-label="Financial expression input"
      />
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-500">{expression.length}/1000</span>
        <button
          onClick={handleSubmit}
          disabled={isLoading || !expression.trim()}
          className="btn-primary"
          aria-label="Evaluate expression"
        >
          {isLoading ? 'Evaluating…' : 'Evaluate'}
        </button>
      </div>
    </div>
  )
}

import { useState } from 'react'
import { Toaster } from 'react-hot-toast'
import { HistoryContext, useHistoryState, useHistory } from './hooks/useHistory'
import ExpressionInput from './components/ExpressionInput/ExpressionInput'
import ResultDisplay from './components/ResultDisplay/ResultDisplay'
import ConversionWidget from './components/ConversionWidget/ConversionWidget'
import HistoryPanel from './components/HistoryPanel/HistoryPanel'
import type { EvaluateResponse } from './types'

function AppContent() {
  const [pendingExpression, setPendingExpression] = useState('')
  const { entries } = useHistory()

  const lastEntry = entries[0] ?? null
  const lastResult: EvaluateResponse | null = lastEntry
    ? {
        result: lastEntry.result,
        error: lastEntry.error,
        parsed: lastEntry.expression,
      }
    : null

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <header className="border-b border-gray-800 px-6 py-4">
        <h1 className="text-xl font-semibold text-white">Financial Calculator</h1>
        <p className="text-sm text-gray-400 mt-0.5">
          Server-side expression evaluation · Unit conversion · Session history
        </p>
      </header>
      <main className="max-w-7xl mx-auto px-6 py-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <ExpressionInput
            key={pendingExpression}
            initialExpression={pendingExpression}
          />
          <ResultDisplay result={lastResult} />
          <ConversionWidget />
        </div>
        <div className="lg:col-span-1">
          <HistoryPanel onRerun={setPendingExpression} />
        </div>
      </main>
      <Toaster
        position="bottom-right"
        toastOptions={{
          style: {
            background: '#1f2937',
            color: '#f3f4f6',
            border: '1px solid #374151',
          },
        }}
      />
    </div>
  )
}

export default function App() {
  const historyState = useHistoryState()
  return (
    <HistoryContext.Provider value={historyState}>
      <AppContent />
    </HistoryContext.Provider>
  )
}

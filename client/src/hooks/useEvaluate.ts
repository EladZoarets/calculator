import { useState, useCallback } from 'react'
import toast from 'react-hot-toast'
import { evaluate as apiEvaluate, isAxiosError } from '../api/client'
import { useHistory } from './useHistory'
import type { EvaluateResponse } from '../types'

interface UseEvaluateReturn {
  evaluate: (expression: string, variables?: Record<string, number>) => Promise<void>
  result: EvaluateResponse | null
  isLoading: boolean
}

export function useEvaluate(): UseEvaluateReturn {
  const [result, setResult] = useState<EvaluateResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const { addEntry } = useHistory()

  const evaluate = useCallback(async (expression: string, variables?: Record<string, number>) => {
    setIsLoading(true)
    try {
      const response = await apiEvaluate(expression, variables)
      setResult(response)

      if (response.error) {
        // Domain error from evaluator (math error, unknown function, etc.)
        toast.error(response.error)
      }

      // Always add to history (even errors — so user can see what failed)
      addEntry({
        expression,
        result: response.result,
        error: response.error,
      })
    } catch (err) {
      if (isAxiosError(err)) {
        const status = err.response?.status
        if (status && status >= 500) {
          toast.error('Server error — please try again')
        } else if (err.response?.data?.detail) {
          toast.error(String(err.response.data.detail))
        } else if (!err.response) {
          toast.error('Could not reach server')
        } else {
          toast.error(err.message)
        }
      } else {
        toast.error('An unexpected error occurred')
      }
      setResult(null)
    } finally {
      setIsLoading(false)
    }
  }, [addEntry])

  return { evaluate, result, isLoading }
}

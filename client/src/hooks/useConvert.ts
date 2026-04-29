import { useState, useCallback } from 'react'
import toast from 'react-hot-toast'
import { convert as apiConvert, isAxiosError } from '../api/client'
import type { ConvertRequest, ConvertResponse } from '../types'

interface UseConvertReturn {
  convert: (req: ConvertRequest) => Promise<void>
  result: ConvertResponse | null
  isLoading: boolean
}

export function useConvert(): UseConvertReturn {
  const [result, setResult] = useState<ConvertResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const convert = useCallback(async (req: ConvertRequest) => {
    setIsLoading(true)
    try {
      const response = await apiConvert(req)
      setResult(response)
    } catch (err) {
      setResult(null)
      if (isAxiosError(err)) {
        const detail = err.response?.data?.detail
        if (detail) {
          toast.error(typeof detail === 'string' ? detail : JSON.stringify(detail))
        } else if (!err.response) {
          toast.error('Could not reach server')
        } else {
          toast.error('Conversion failed — please try again')
        }
      } else {
        toast.error('An unexpected error occurred')
      }
    } finally {
      setIsLoading(false)
    }
  }, [])

  return { convert, result, isLoading }
}

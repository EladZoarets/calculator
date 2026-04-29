import axios from 'axios';
export { isAxiosError } from 'axios';

import type { ConvertRequest, ConvertResponse, EvaluateResponse } from '../types';

const apiClient = axios.create({
  baseURL: '/api',
});

export async function evaluate(
  expression: string,
  variables?: Record<string, number>,
): Promise<EvaluateResponse> {
  const response = await apiClient.post<EvaluateResponse>('/evaluate', {
    expression,
    variables: variables ?? {},
  });
  return response.data;
}

export async function convert(req: ConvertRequest): Promise<ConvertResponse> {
  const response = await apiClient.post<ConvertResponse>('/convert', req);
  return response.data;
}

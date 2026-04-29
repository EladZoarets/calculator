export interface EvaluateRequest {
  expression: string;
  variables?: Record<string, number>;
}

export interface EvaluateResponse {
  result: number | null;
  error: string | null;
  parsed: string | null;
}

export interface ConvertRequest {
  value: number;
  from_unit: string;
  to_unit: string;
  category: 'rate' | 'time' | 'currency';
}

export interface ConvertResponse {
  result: number;
  factor: number;
}

export interface HistoryEntry {
  id: string;
  expression: string;
  result: number | null;
  error: string | null;
  timestamp: Date;
}

export interface UnitGroup {
  label: string;
  units: { label: string; value: string }[];
}

import type { UnitGroup } from '../types';

export const UNIT_GROUPS: Record<string, UnitGroup> = {
  rate: {
    label: 'Rate',
    units: [
      { label: 'Percent (%)', value: 'percent' },
      { label: 'Decimal', value: 'decimal' },
      { label: 'Basis Points (bps)', value: 'bps' },
    ],
  },
  time: {
    label: 'Time',
    units: [
      { label: 'Days', value: 'days' },
      { label: 'Months', value: 'months' },
      { label: 'Quarters', value: 'quarters' },
      { label: 'Years', value: 'years' },
    ],
  },
  currency: {
    label: 'Currency',
    units: [
      { label: 'USD ($)', value: 'USD' },
      { label: 'EUR (€)', value: 'EUR' },
      { label: 'ILS (₪)', value: 'ILS' },
      { label: 'GBP (£)', value: 'GBP' },
    ],
  },
};

export const CATEGORIES = Object.keys(UNIT_GROUPS) as Array<'rate' | 'time' | 'currency'>;

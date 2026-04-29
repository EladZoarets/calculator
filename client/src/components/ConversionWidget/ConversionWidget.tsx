import { useState, useEffect } from 'react'
import { useConvert } from '../../hooks/useConvert'
import { UNIT_GROUPS, CATEGORIES } from '../../constants/units'
import UnitSelector from './UnitSelector'
import ConversionResult from './ConversionResult'

export default function ConversionWidget() {
  const { convert, result, isLoading } = useConvert()
  const [inputValue, setInputValue] = useState('')
  const [category, setCategory] = useState<'rate' | 'time' | 'currency'>('rate')
  const [fromUnit, setFromUnit] = useState(UNIT_GROUPS.rate.units[0].value)
  const [toUnit, setToUnit] = useState(UNIT_GROUPS.rate.units[1].value)

  // Reset units when category changes
  useEffect(() => {
    const units = UNIT_GROUPS[category].units
    setFromUnit(units[0].value)
    setToUnit(units[1].value)
  }, [category])

  const handleConvert = async () => {
    const num = parseFloat(inputValue)
    if (isNaN(num)) return
    await convert({ value: num, from_unit: fromUnit, to_unit: toUnit, category })
  }

  const currentUnits = UNIT_GROUPS[category].units

  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-medium text-gray-300">Unit Conversion</h2>
        <select
          value={category}
          onChange={e => setCategory(e.target.value as typeof category)}
          className="text-xs bg-gray-800 border border-gray-600 rounded px-2 py-1 text-gray-300"
          aria-label="Conversion category"
        >
          {CATEGORIES.map(c => (
            <option key={c} value={c}>{UNIT_GROUPS[c].label}</option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-[1fr_auto_1fr] items-end gap-2">
        <UnitSelector id="from-unit" label="From" value={fromUnit} units={currentUnits} onChange={setFromUnit} />
        <span className="text-gray-500 pb-1.5">→</span>
        <UnitSelector id="to-unit" label="To" value={toUnit} units={currentUnits} onChange={setToUnit} />
      </div>

      <div className="flex gap-2">
        <input
          type="number"
          value={inputValue}
          onChange={e => setInputValue(e.target.value)}
          placeholder="Enter value"
          className="input-field flex-1 text-sm py-1.5"
          aria-label="Value to convert"
          onKeyDown={e => e.key === 'Enter' && handleConvert()}
        />
        <button onClick={handleConvert} disabled={isLoading || !inputValue} className="btn-primary text-sm">
          Convert
        </button>
      </div>

      <ConversionResult result={result} isLoading={isLoading} />
    </div>
  )
}

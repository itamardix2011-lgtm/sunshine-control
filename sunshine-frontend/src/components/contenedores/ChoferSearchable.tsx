/**
 * Buscador de choferes con autocompletado y creación inline
 */

import { useState, useRef, useMemo, useEffect } from 'react'
import { Search, UserPlus, ChevronDown, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'

interface Chofer {
  id_chofer: number
  brevete: string
  nombre_completo: string
  activo: boolean
}

interface ChoferSearchableProps {
  value: string
  onChange: (id: string) => void
  onCreate: () => void
  disabled?: boolean
  drivers: Chofer[]
  placeholder?: string
}

export function ChoferSearchable({
  value,
  onChange,
  onCreate,
  disabled,
  drivers,
  placeholder = 'Buscar chofer por nombre o brevete...',
}: ChoferSearchableProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [highlightedIndex, setHighlightedIndex] = useState(-1)
  const inputRef = useRef<HTMLInputElement>(null)
  const listRef = useRef<HTMLDivElement>(null)

  const filtered = useMemo(() =>
    drivers
      .filter((d) => d.activo)
      .filter((d) =>
        d.nombre_completo.toLowerCase().includes(search.toLowerCase()) ||
        d.brevete.toLowerCase().includes(search.toLowerCase())
      ),
    [drivers, search]
  )

  const selected = drivers.find((d) => d.id_chofer.toString() === value)

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!isOpen) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setHighlightedIndex((i) => Math.min(i + 1, filtered.length))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlightedIndex((i) => Math.max(i - 1, -1))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (highlightedIndex === filtered.length) {
        onCreate()
      } else if (highlightedIndex >= 0) {
        onChange(filtered[highlightedIndex].id_chofer.toString())
        setIsOpen(false)
        setSearch('')
        setHighlightedIndex(-1)
      }
    } else if (e.key === 'Escape') {
      setIsOpen(false)
      setSearch('')
      setHighlightedIndex(-1)
    }
  }

  const handleBlur = () => {
    setTimeout(() => setIsOpen(false), 200)
  }

  useEffect(() => {
    if (value && selected) {
      setSearch(`${selected.nombre_completo} · ${selected.brevete}`)
    }
  }, [value, selected])

  return (
    <div className="relative" onKeyDown={handleKeyDown}>
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          ref={inputRef}
          type="text"
          value={search || (selected ? `${selected.nombre_completo} · ${selected.brevete}` : '')}
          onChange={(e) => { setSearch(e.target.value); setIsOpen(true); setHighlightedIndex(-1) }}
          onFocus={() => { setIsOpen(true); setHighlightedIndex(-1) }}
          onBlur={handleBlur}
          disabled={disabled}
          placeholder={placeholder}
          className={`h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100 pl-10 pr-10 ${isOpen ? 'border-sunshine-500' : ''} ${disabled ? 'bg-gray-50' : ''}`}
        />
        <button
          type="button"
          onClick={() => { if (!disabled) onCreate() }}
          disabled={disabled}
          className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-gray-400 hover:text-sunshine-600 disabled:opacity-50"
          aria-label="Registrar nuevo chofer"
        >
          <UserPlus className="h-5 w-5" />
        </button>
        <ChevronDown className={`absolute right-8 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
      </div>

      {isOpen && (
        <div
          ref={listRef}
          className="absolute z-20 mt-1 w-full max-h-60 overflow-auto rounded-lg border border-gray-200 bg-white shadow-lg"
          role="listbox"
        >
          {filtered.map((driver, index) => (
            <button
              key={driver.id_chofer}
              type="button"
              role="option"
              aria-selected={index === highlightedIndex}
              onClick={() => { onChange(driver.id_chofer.toString()); setIsOpen(false); setSearch(''); setHighlightedIndex(-1) }}
              onMouseEnter={() => setHighlightedIndex(index)}
              className={`w-full px-3 py-2 text-left text-sm ${index === highlightedIndex ? 'bg-sunshine-50 text-sunshine-900' : 'hover:bg-gray-50'}`}
            >
              <div className="font-medium">{driver.nombre_completo}</div>
              <div className="text-xs text-gray-500">{driver.brevete}</div>
            </button>
          ))}
          <button
            type="button"
            role="option"
            aria-selected={highlightedIndex === filtered.length}
            onClick={onCreate}
            onMouseEnter={() => setHighlightedIndex(filtered.length)}
            className={`w-full px-3 py-2 text-left text-sm border-t border-gray-100 ${highlightedIndex === filtered.length ? 'bg-sunshine-50 text-sunshine-900' : 'hover:bg-gray-50 text-sunshine-700'}`}
          >
            <div className="flex items-center gap-2">
              <UserPlus className="h-4 w-4" />
              <span className="font-medium">Registrar nuevo chofer</span>
            </div>
          </button>
          {filtered.length === 0 && (
            <div className="px-3 py-2 text-sm text-gray-500 text-center">
              No se encontraron choferes. {" "}
              <button type="button" onClick={onCreate} className="text-sunshine-600 underline">Registrar nuevo</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

'use client'

import { motion } from 'framer-motion'
import { X } from 'lucide-react'
import { STATUS_COLORS, STATUS_LABELS } from '@/lib/data'
import type { Rack } from '@/lib/types'

export function RackPanel({ rack, onClose }: { rack: Rack; onClose: () => void }) {
  const color = STATUS_COLORS[rack.status]
  const rows: [string, string][] = [
    ['SKU', rack.sku],
    ['Available qty', `${rack.quantity} / ${rack.capacity} units`],
    ['Batch', rack.batch],
    ['Inventory cover', `${rack.coverDays} days`],
    ['Expiry', rack.expiry],
  ]
  return (
    <motion.aside
      key={rack.id}
      initial={{ opacity: 0, y: 12, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 12 }}
      transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
      className="glass flex w-full flex-col gap-4 rounded-lg p-5 shadow-2xl"
      aria-live="polite"
      aria-label={`Rack ${rack.id} details`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-col gap-1">
          <span className="font-heading text-[10px] uppercase tracking-[0.2em] text-muted-foreground">Rack {rack.id} · {rack.category}</span>
          <h3 className="text-lg font-semibold leading-snug text-foreground">{rack.product}</h3>
        </div>
        <button type="button" onClick={onClose} className="rounded-md p-1 text-muted-foreground hover:bg-muted hover:text-foreground" aria-label="Close rack details">
          <X className="size-4" />
        </button>
      </div>
      <span
        className="inline-flex items-center gap-2 self-start rounded-sm px-2 py-1 font-heading text-[11px] font-medium uppercase tracking-[0.14em]"
        style={{ color, backgroundColor: `${color}1f`, border: `1px solid ${color}55` }}
      >
        <span className="size-1.5 rounded-full" style={{ backgroundColor: color }} aria-hidden="true" />
        {STATUS_LABELS[rack.status]}
      </span>
      <div className="h-1.5 overflow-hidden rounded-full bg-muted" aria-hidden="true">
        <div className="h-full rounded-full" style={{ width: `${(rack.quantity / rack.capacity) * 100}%`, backgroundColor: color }} />
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
        {rows.map(([k, v]) => (
          <div key={k} className="flex flex-col gap-0.5">
            <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">{k}</dt>
            <dd className="font-heading text-sm text-foreground tabular">{v}</dd>
          </div>
        ))}
      </dl>
      <div className="rounded-md border border-teal/25 bg-teal/5 p-3">
        <p className="text-[11px] uppercase tracking-wider text-teal">Recommended action</p>
        <p className="mt-1 text-sm leading-relaxed text-foreground/90">{rack.action}</p>
      </div>
    </motion.aside>
  )
}

'use client'

import dynamic from 'next/dynamic'
import { useEffect, useMemo, useRef, useState } from 'react'
import { AnimatePresence, useReducedMotion } from 'framer-motion'
import { Box, Grid2x2, Minus, MousePointerClick, Plus, RotateCcw, RotateCw, Undo2 } from 'lucide-react'
import { SceneFrame } from '@/components/shared/scene-frame'
import { IllustrativeBadge, SectionHeading } from '@/components/shared/section'
import { RackPanel } from '@/components/site/rack-panel'
import { inventoryApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { CATEGORIES, RACKS, STATUS_COLORS, STATUS_LABELS } from '@/lib/data'
import type { Category, InventoryStatus, Rack } from '@/lib/types'
import type { WarehouseHandle } from '@/components/three/warehouse-scene'
import { cn } from '@/lib/utils'

const WarehouseScene = dynamic(() => import('@/components/three/warehouse-scene'), { ssr: false })

function FloorPlan({ racks, filter, selectedId, onSelect }: { racks: Rack[]; filter: Category | 'All'; selectedId: string | null; onSelect: (r: Rack) => void }) {
  const aisles = [0, 1, 2, 3]
  return (
    <div className="grid-bg flex size-full flex-col justify-center gap-5 overflow-auto p-6 md:p-10">
      {aisles.map((a) => (
        <div key={a} className="flex items-center gap-3">
          <span className="w-16 shrink-0 font-heading text-[10px] uppercase tracking-[0.18em] text-muted-foreground">Aisle {String.fromCharCode(65 + a)}</span>
          <div className="grid flex-1 grid-cols-6 gap-2">
            {racks.filter((r) => r.aisle === a).map((r) => {
              const dim = filter !== 'All' && r.category !== filter
              const color = STATUS_COLORS[r.status]
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => onSelect(r)}
                  aria-pressed={selectedId === r.id}
                  aria-label={`${r.id} ${r.product}, ${STATUS_LABELS[r.status]}`}
                  className={cn(
                    'flex h-16 flex-col justify-between rounded-sm border bg-card/80 p-2 text-left transition-all hover:-translate-y-0.5',
                    dim && 'opacity-25',
                    selectedId === r.id ? 'ring-2 ring-cyan' : '',
                  )}
                  style={{ borderColor: `${color}66` }}
                >
                  <span className="font-heading text-[10px] text-muted-foreground">{r.id}</span>
                  <span className="h-1 w-full rounded-full bg-muted">
                    <span className="block h-full rounded-full" style={{ width: `${(r.quantity / r.capacity) * 100}%`, backgroundColor: color }} />
                  </span>
                </button>
              )
            })}
          </div>
        </div>
      ))}
      <div className="mt-2 rounded-sm border border-dashed border-teal/40 py-3 text-center font-heading text-[10px] uppercase tracking-[0.3em] text-teal">Loading zone</div>
    </div>
  )
}

const CONTROL_BTN = 'flex size-9 items-center justify-center rounded-md text-foreground/80 transition-colors hover:bg-muted hover:text-foreground disabled:opacity-40'

export function WarehouseSection() {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const scene = useRef<WarehouseHandle>(null)
  const [filter, setFilter] = useState<Category | 'All'>('All')
  const [view, setView] = useState<'3d' | '2d'>('3d')
  const [selected, setSelected] = useState<Rack | null>(null)
  const [liveRacks, setLiveRacks] = useState<Rack[] | null>(null)

  useEffect(() => {
    if (!user) {
      setLiveRacks(null)
      return
    }
    let cancelled = false
    inventoryApi
      .list()
      .then((items) => {
        if (cancelled || items.length === 0) return
        const mapped: Rack[] = items.slice(0, 24).map((it, idx) => ({
          id: it.rack_code || `R-${String.fromCharCode(65 + Math.floor(idx / 6))}${String((idx % 6) + 1).padStart(2, '0')}`,
          aisle: Math.floor(idx / 6),
          slot: idx % 6,
          product: it.product_name,
          sku: it.sku,
          category: (CATEGORIES.includes(it.category as Category) ? it.category : 'Beverages') as Category,
          quantity: it.available_quantity,
          capacity: Math.max(it.max_stock_level, it.available_quantity, 100),
          batch: it.batch_number,
          coverDays: it.cover_days,
          expiry: it.expiry_date || 'N/A',
          status: it.status,
          action: it.recommended_action,
        }))
        setLiveRacks(mapped)
      })
      .catch(() => {
        if (!cancelled) setLiveRacks(null)
      })
    return () => {
      cancelled = true
    }
  }, [user])

  const activeRacks = useMemo(() => liveRacks ?? RACKS, [liveRacks])

  const counts = activeRacks.reduce(
    (acc, r) => ({ ...acc, [r.status]: acc[r.status] + 1 }),
    { healthy: 0, excess: 0, stockout: 0, expiry: 0 } as Record<InventoryStatus, number>,
  )

  return (
    <section id="warehouse" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-5 md:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="Interactive 3D warehouse"
            title="A living digital twin of every rack."
            description="Click any rack to inspect stock, batch, cover and expiry — colour-coded by risk so problems are visible at a glance."
          />
          <IllustrativeBadge>{liveRacks ? 'Live warehouse inventory' : 'Illustrative warehouse · Naroda DC'}</IllustrativeBadge>
        </div>

        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div role="group" aria-label="Filter by category" className="flex flex-wrap gap-1.5">
              {(['All', ...CATEGORIES] as const).map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setFilter(c)}
                  aria-pressed={filter === c}
                  className={cn(
                    'rounded-md border px-3 py-1.5 text-sm transition-colors',
                    filter === c ? 'border-teal/60 bg-teal/15 text-foreground' : 'border-border text-muted-foreground hover:text-foreground',
                  )}
                >
                  {c}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-1 rounded-lg border border-border bg-card/70 p-1">
              <button type="button" onClick={() => setView('3d')} aria-pressed={view === '3d'} className={cn(CONTROL_BTN, 'w-auto gap-1.5 px-3 text-sm', view === '3d' && 'bg-muted text-foreground')}>
                <Box className="size-4" aria-hidden="true" /> 3D
              </button>
              <button type="button" onClick={() => setView('2d')} aria-pressed={view === '2d'} className={cn(CONTROL_BTN, 'w-auto gap-1.5 px-3 text-sm', view === '2d' && 'bg-muted text-foreground')}>
                <Grid2x2 className="size-4" aria-hidden="true" /> 2D
              </button>
            </div>
          </div>

          <div className="relative h-[560px] overflow-hidden rounded-lg border border-border bg-background md:h-[640px]">
            {view === '3d' ? (
              <SceneFrame label="Interactive 3D warehouse with clickable racks" className="size-full" fallback={<FloorPlan racks={activeRacks} filter={filter} selectedId={selected?.id ?? null} onSelect={setSelected} />}>
                {(active) => <WarehouseScene ref={scene} active={active} reduced={reduce} filter={filter} racks={activeRacks} selectedId={selected?.id ?? null} onSelect={setSelected} />}
              </SceneFrame>
            ) : (
              <FloorPlan racks={activeRacks} filter={filter} selectedId={selected?.id ?? null} onSelect={setSelected} />
            )}

            {view === '3d' && (
              <div className="glass absolute bottom-4 left-4 flex flex-col gap-1 rounded-lg p-1" role="toolbar" aria-label="Camera controls">
                <button type="button" className={CONTROL_BTN} onClick={() => scene.current?.zoom(1)} aria-label="Zoom in"><Plus className="size-4" /></button>
                <button type="button" className={CONTROL_BTN} onClick={() => scene.current?.zoom(-1)} aria-label="Zoom out"><Minus className="size-4" /></button>
                <button type="button" className={CONTROL_BTN} onClick={() => scene.current?.rotate(-1)} aria-label="Rotate left"><RotateCcw className="size-4" /></button>
                <button type="button" className={CONTROL_BTN} onClick={() => scene.current?.rotate(1)} aria-label="Rotate right"><RotateCw className="size-4" /></button>
                <button type="button" className={CONTROL_BTN} onClick={() => scene.current?.reset()} aria-label="Reset camera"><Undo2 className="size-4" /></button>
              </div>
            )}

            <ul className="glass absolute top-4 left-4 hidden flex-col gap-2 rounded-lg p-3 sm:flex">
              {(Object.keys(STATUS_LABELS) as InventoryStatus[]).map((s) => (
                <li key={s} className="flex items-center gap-2 text-xs text-foreground/85">
                  <span className="size-2 rounded-full" style={{ backgroundColor: STATUS_COLORS[s] }} aria-hidden="true" />
                  {STATUS_LABELS[s]}
                  <span className="ml-auto pl-3 font-heading text-muted-foreground tabular">{counts[s]}</span>
                </li>
              ))}
            </ul>

            <div className="absolute inset-x-4 bottom-4 sm:inset-x-auto sm:right-4 sm:top-4 sm:bottom-auto sm:w-80">
              <AnimatePresence mode="wait">
                {selected ? (
                  <RackPanel key={selected.id} rack={selected} onClose={() => setSelected(null)} />
                ) : (
                  <div className="glass ml-auto hidden w-fit items-center gap-2 rounded-md px-3 py-2 text-xs text-muted-foreground sm:flex">
                    <MousePointerClick className="size-4 text-cyan" aria-hidden="true" />
                    Click a rack to inspect it
                  </div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

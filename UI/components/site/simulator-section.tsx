'use client'

import dynamic from 'next/dynamic'
import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Loader2, Play, RotateCcw } from 'lucide-react'
import { toast } from 'sonner'
import { SceneFrame } from '@/components/shared/scene-frame'
import { IllustrativeBadge, SectionHeading, StaticSceneFallback } from '@/components/shared/section'
import { productsApi, warehousesApi, simulationsApi, type ApiProduct, type ApiSimulation, type ApiWarehouse } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatINR, SCENARIOS } from '@/lib/data'
import type { Scenario } from '@/lib/types'
import { cn } from '@/lib/utils'

const TwinScene = dynamic(() => import('@/components/three/twin-scene'), { ssr: false })

type Phase = 'idle' | 'running' | 'done'

export function SimulatorPanel({ compact = false }: { compact?: boolean }) {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const [scenario, setScenario] = useState<Scenario>(SCENARIOS[0])
  const [phase, setPhase] = useState<Phase>('idle')
  const [products, setProducts] = useState<ApiProduct[]>([])
  const [productId, setProductId] = useState<number | null>(null)
  const [warehouses, setWarehouses] = useState<ApiWarehouse[]>([])
  const [warehouseId, setWarehouseId] = useState<number | null>(null)
  const [transferUnits, setTransferUnits] = useState(100)
  const [demandPct, setDemandPct] = useState(40)
  const [reorderUnits, setReorderUnits] = useState(250)
  const [liveSim, setLiveSim] = useState<ApiSimulation | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    if (!user) {
      setProducts([])
      setProductId(null)
      setLiveSim(null)
      return
    }
    productsApi
      .list()
      .then((list) => {
        setProducts(list)
        if (list.length > 0) setProductId((prev) => prev ?? list[0].id)
      })
      .catch(() => {})
    warehousesApi
      .list()
      .then((list) => {
        setWarehouses(list)
        if (list.length > 0) {
          setWarehouseId((prev) => prev ?? list[0].id)
        }
      })
      .catch(() => {})
  }, [user])

  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current)
  }, [])

  const run = async () => {
    if (timer.current) clearTimeout(timer.current)
    setPhase('running')
    if (user && productId) {
      try {
        const scenarioMap: Record<string, 'demand_surge' | 'supplier_delay' | 'reorder' | 'transfer' | 'stockout_transfer'> = {
        'demand-40': 'demand_surge',
        'delay-5': 'supplier_delay',
        'critical-out': 'stockout_transfer',
        transfer: 'transfer',
        reorder: 'reorder',
      }
        const res = await simulationsApi.run({
          product_id: productId,
          warehouse_id: warehouseId ?? undefined,
          scenario_type: scenarioMap[scenario.id] ?? 'transfer',
          transfer_units: transferUnits,
          demand_change_pct: demandPct,
          reorder_units: reorderUnits,
          horizon_days: 14,
        })
        setLiveSim(res)
        setPhase('done')
        return
      } catch (err) {
        toast.error(err instanceof Error ? err.message : 'Simulation failed')
      }
    }
    timer.current = setTimeout(() => setPhase('done'), reduce ? 200 : 1200)
  }
  

const select = (s: Scenario) => {
  setScenario(s)

  // Reset demand percentage for each scenario
  setDemandPct(s.id === 'demand-40' ? 40 : 0)

  if (s.id === 'critical-out' || s.id === 'reorder') {
    const toorDal = products.find(
      (p) => p.name.toLowerCase().includes('toor dal')
    )

    if (toorDal) {
      setProductId(toorDal.id)
    }

    if (s.id === 'critical-out') {
      setTransferUnits(100)
    }

    if (s.id === 'reorder') {
      setReorderUnits(250)
    }
  }

  setPhase('idle')
  setLiveSim(null)
}



  return (
    <div className={cn('grid gap-5', compact ? 'xl:grid-cols-[1fr_360px]' : 'lg:grid-cols-[320px_1fr]')}>
      <div className={cn('flex flex-col gap-2', compact && 'order-2')} role="radiogroup" aria-label="Simulation scenario">
        {!compact &&
          SCENARIOS.map((s, i) => (
            <button
              key={s.id}
              type="button"
              role="radio"
              aria-checked={scenario.id === s.id}
              onClick={() => select(s)}
              className={cn(
                'flex flex-col gap-1 rounded-lg border p-4 text-left transition-all',
                scenario.id === s.id ? 'border-teal/60 bg-teal/10' : 'border-border bg-card/60 hover:border-teal/30',
              )}
            >
              <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-muted-foreground">Scenario {i + 1}</span>
              <span className="text-sm font-medium leading-snug text-foreground">What if {s.title.charAt(0).toLowerCase() + s.title.slice(1)}?</span>
            </button>
          ))}
        {compact && (
          <div className="flex flex-wrap gap-1.5">
            {SCENARIOS.map((s) => (
              <button
                key={s.id}
                type="button"
                role="radio"
                aria-checked={scenario.id === s.id}
                onClick={() => select(s)}
                className={cn('rounded-md border px-3 py-1.5 text-xs', scenario.id === s.id ? 'border-teal/60 bg-teal/10 text-foreground' : 'border-border text-muted-foreground hover:text-foreground')}
              >
                {s.short}
              </button>
            ))}
          </div>
        )}
        {user && products.length > 0 && (
          <div className="flex flex-col gap-2 rounded-lg border border-border bg-card/60 p-3 text-xs">
            <label className="flex flex-col gap-1">
              <span className="text-muted-foreground">Target SKU</span>
              <select
                value={productId ?? products[0].id}
                onChange={(e) => setProductId(Number(e.target.value))}
                className="rounded border border-border bg-background/80 px-2 py-1.5 text-foreground"
              >
                {products.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </label>
            {warehouses.length > 0 && (
              <label className="flex flex-col gap-1">
                <span className="text-muted-foreground">Target Warehouse</span>
                <select
                  value={warehouseId ?? warehouses[0].id}
                  onChange={(e) => setWarehouseId(Number(e.target.value))}
                  className="rounded border border-border bg-background/80 px-2 py-1.5 text-foreground"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>{w.name} ({w.locality})</option>
                  ))}
                </select>
              </label>
            )}
            <div className="grid grid-cols-3 gap-2">
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-muted-foreground">Transfer u</span>
                <input type="number" min={0} value={transferUnits} onChange={(e) => setTransferUnits(Math.max(0, Number(e.target.value)))} className="rounded border border-border bg-background/80 px-2 py-1 text-foreground" />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-muted-foreground">Demand %</span>
                <input type="number" min={-80} max={200} value={demandPct} onChange={(e) => setDemandPct(Number(e.target.value))} className="rounded border border-border bg-background/80 px-2 py-1 text-foreground" />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-muted-foreground">Reorder u</span>
                <input type="number" min={0} value={reorderUnits} onChange={(e) => setReorderUnits(Math.max(0, Number(e.target.value)))} className="rounded border border-border bg-background/80 px-2 py-1 text-foreground" />
              </label>
            </div>
          </div>
        )}
        <div className="mt-2 flex gap-2">
          <button
            type="button"
            onClick={() => void run()}
            disabled={phase === 'running'}
            className="inline-flex flex-1 items-center justify-center gap-2 rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-cyan disabled:opacity-60"
          >
            {phase === 'running' ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <Play className="size-4" aria-hidden="true" />}
            {phase === 'running' ? 'Simulating…' : 'Run simulation'}
          </button>
          <button type="button" onClick={() => { setPhase('idle'); setLiveSim(null) }} className="rounded-md border border-border px-3 text-muted-foreground hover:text-foreground" aria-label="Reset to baseline">
            <RotateCcw className="size-4" />
          </button>
        </div>
        {compact && <ResultsTable scenario={scenario} phase={phase} liveSim={liveSim} />}
      </div>

      <div className="flex flex-col gap-4">
        <div className={cn('relative overflow-hidden rounded-lg border border-border bg-surface/40', compact ? 'h-[320px]' : 'h-[420px] md:h-[480px]')}>
          <div className="grid-bg absolute inset-0 opacity-40" aria-hidden="true" />
          <SceneFrame label="Supply chain digital twin simulation" className="size-full" fallback={<StaticSceneFallback title="The digital twin" />}>
            {(active) => <TwinScene active={active} reduced={reduce} scenario={scenario} phase={phase} />}
          </SceneFrame>
          <span className="absolute top-4 left-4 font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">
            {phase === 'idle' ? 'Baseline' : phase === 'running' ? 'Simulating…' : 'Simulated'} · {scenario.short}
          </span>
        </div>
        {!compact && <ResultsTable scenario={scenario} phase={phase} liveSim={liveSim} />}
      </div>
    </div>
  )
}

function ResultsTable({ scenario, phase, liveSim }: { scenario: Scenario; phase: Phase; liveSim?: ApiSimulation | null }) {
  const rows = liveSim ? liveSim.metrics : scenario.metrics
  const narrative = liveSim ? `${liveSim.narrative} ${liveSim.recommended_decision}` : scenario.narrative
  return (
    <div className="flex flex-col gap-3 rounded-lg border border-border bg-card/60 p-4" aria-live="polite">
      <AnimatePresence mode="wait">
        <motion.p
          key={`${scenario.id}-${phase}-${liveSim ? 'live' : 'demo'}`}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          className="text-sm leading-relaxed text-foreground/85"
        >
          {phase === 'done' ? narrative : phase === 'running' ? 'Propagating demand and supply changes through the network…' : 'Select a scenario and run the simulation to compare against the baseline.'}
        </motion.p>
      </AnimatePresence>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-[11px] uppercase tracking-wider text-muted-foreground">
            <th className="py-1.5 font-normal">Metric</th>
            <th className="py-1.5 text-right font-normal">Baseline</th>
            <th className="py-1.5 text-right font-normal">Simulated</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((m) => (
            <tr key={m.label} className="border-t border-border">
              <td className="py-2 text-muted-foreground">{m.label}</td>
              <td className="py-2 text-right font-heading tabular">
                {m.baseline || '—'}
              </td>
              <td
                className={cn(
                  'py-2 text-right font-heading tabular transition-colors',
                  phase !== 'done' ? 'text-muted-foreground/50' : m.tone === 'good' ? 'text-teal' : m.tone === 'bad' ? 'text-coral' : 'text-foreground',
                )}
              >
                {phase === 'done' ? (m.simulated || '—') : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {liveSim && phase === 'done' && (
        <div className="grid grid-cols-3 gap-2 rounded-md border border-border bg-background/50 p-2.5 text-xs tabular">
          <div>
            <span className="block text-[10px] uppercase text-muted-foreground">Projected stock</span>
            <span className="font-heading text-foreground">{liveSim.projected_stock} u</span>
          </div>
          <div>
            <span className="block text-[10px] uppercase text-muted-foreground">Excess stock</span>
            <span className="font-heading text-amber">{liveSim.expected_excess} u</span>
          </div>
          <div>
            <span className="block text-[10px] uppercase text-muted-foreground">Financial exposure</span>
            <span className="font-heading text-coral">{formatINR(liveSim.estimated_financial_impact)}</span>
          </div>
        </div>
      )}
      <p className="text-[11px] leading-relaxed text-muted-foreground">
        {liveSim ? 'Simulated against live tenant inventory & demand without modifying database stock.' : 'Results are illustrative until connected to live forecasting and optimization services.'}
      </p>
    </div>
  )
}

export function SimulatorSection() {
  return (
    <section id="simulator" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-5 md:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="Digital twin · what-if simulator"
            title="Rehearse disruptions before they happen."
            description="Stress-test your network against demand surges, supplier delays and stockouts — and see how rebalancing changes the outcome."
          />
          <IllustrativeBadge>Illustrative simulation</IllustrativeBadge>
        </div>
        <SimulatorPanel />
      </div>
    </section>
  )
}

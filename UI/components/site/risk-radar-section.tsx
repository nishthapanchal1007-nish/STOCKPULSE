'use client'

import dynamic from 'next/dynamic'
import { useEffect, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Radar, RefreshCw, X } from 'lucide-react'
import { toast } from 'sonner'
import { SceneFrame } from '@/components/shared/scene-frame'
import { IllustrativeBadge, SectionHeading, StaticSceneFallback } from '@/components/shared/section'
import { risksApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { FINANCIAL_CARDS, RISK_META, RISK_SIGNALS, formatINR } from '@/lib/data'
import type { RiskCategory, RiskSignal } from '@/lib/types'
import { cn } from '@/lib/utils'

const RadarScene = dynamic(() => import('@/components/three/radar-scene'), { ssr: false })

const TONE: Record<string, string> = {
  amber: 'text-amber',
  coral: 'text-coral',
  ice: 'text-ice',
  teal: 'text-teal',
  neutral: 'text-foreground',
}

export function RiskSignalPanel({ signal, onClose }: { signal: RiskSignal; onClose: () => void }) {
  const meta = RISK_META[signal.category]
  return (
    <motion.div
      key={signal.id}
      initial={{ opacity: 0, x: 12 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 12 }}
      transition={{ duration: 0.25 }}
      className="glass flex flex-col gap-4 rounded-lg p-5"
      aria-live="polite"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex flex-col gap-1">
          <span className="font-heading text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: meta.color }}>
            {meta.label}
          </span>
          <h3 className="text-lg font-semibold leading-snug text-foreground">{signal.product}</h3>
          <span className="font-heading text-xs text-muted-foreground">
            {signal.sku} · {signal.location}
          </span>
        </div>
        <button type="button" onClick={onClose} className="rounded p-1 text-muted-foreground hover:text-foreground" aria-label="Close risk details">
          <X className="size-4" />
        </button>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <div className="rounded-md bg-muted/60 p-3">
          <span className="block text-[10px] uppercase tracking-wider text-muted-foreground">Confidence</span>
          <span className="font-heading text-lg text-foreground tabular">{Math.round(signal.confidence * 100)}%</span>
        </div>
        <div className="rounded-md bg-muted/60 p-3">
          <span className="block text-[10px] uppercase tracking-wider text-muted-foreground">Financial impact</span>
          <span className="font-heading text-lg tabular" style={{ color: meta.color }}>
            {formatINR(signal.impact)}
          </span>
        </div>
      </div>
      <div className="flex flex-col gap-2">
        <span className="text-[11px] uppercase tracking-wider text-muted-foreground">Evidence</span>
        <ul className="flex flex-col gap-1.5">
          {signal.evidence.map((e) => (
            <li key={e} className="flex gap-2 text-sm leading-relaxed text-foreground/85">
              <span className="mt-2 size-1 shrink-0 rounded-full" style={{ backgroundColor: meta.color }} aria-hidden="true" />
              {e}
            </li>
          ))}
        </ul>
      </div>
      <div className="rounded-md border border-teal/25 bg-teal/5 p-3">
        <p className="text-[11px] uppercase tracking-wider text-teal">Recommended action</p>
        <p className="mt-1 text-sm leading-relaxed text-foreground/90">{signal.action}</p>
      </div>
    </motion.div>
  )
}

export function RiskRadarSection({ onDataChanged }: { onDataChanged?: () => void }) {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const [filter, setFilter] = useState<RiskCategory | 'all'>('all')
  const [liveSignals, setLiveSignals] = useState<RiskSignal[] | null>(null)
  const [scanning, setScanning] = useState(false)
  const [selected, setSelected] = useState<RiskSignal | null>(RISK_SIGNALS[0])

  const mapRiskRows = (rows: Awaited<ReturnType<typeof risksApi.list>>): RiskSignal[] =>
    rows.map((r, i) => ({
      id: `api-rk-${r.id}`,
      sku: r.sku,
      product: r.product_name,
      location: `${r.warehouse_name} · ${r.locality}`,
      category: (r.risk_category === 'dead_stock' ? 'overstock' : r.risk_category) as RiskCategory,
      evidence: r.evidence,
      confidence: r.confidence,
      impact: r.estimated_financial_impact,
      action: r.recommended_action,
      angle: ((i * 1.15) % 6.1) + 0.2,
      radius: r.risk_level === 'critical' ? 0.35 : r.risk_level === 'high' ? 0.58 : 0.78,
    }))

  useEffect(() => {
    if (!user) {
      setLiveSignals(null)
      return
    }
    let cancelled = false
    risksApi
      .list()
      .then((rows) => {
        if (cancelled) return
        const mapped = mapRiskRows(rows)
        setLiveSignals(mapped)
        if (mapped.length > 0) setSelected(mapped[0])
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [user])

  const handleScan = async () => {
    setScanning(true)
    try {
      const rows = await risksApi.scan()
      const mapped = mapRiskRows(rows)
      setLiveSignals(mapped)
      setSelected(mapped[0] ?? null)
      toast.success(`Scanned inventory: ${mapped.length} risks detected`)
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Risk scan failed')
    } finally {
      setScanning(false)
    }
  }

  const signals = liveSignals ?? RISK_SIGNALS

  return (
    <section id="risk-radar" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-5 md:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="Inventory risk radar"
            title="Every risk, scanned continuously — with the evidence behind it."
            description="Select a marker to see the affected SKU, the evidence, model confidence and the financial impact of acting — or not."
          />
          <div className="flex items-center gap-2">
            {user && (
              <button
                type="button"
                onClick={handleScan}
                disabled={scanning}
                className="inline-flex items-center gap-1.5 rounded-md border border-teal/40 bg-teal/10 px-3 py-1.5 text-xs font-medium text-cyan hover:bg-teal/20 disabled:opacity-50"
              >
                <RefreshCw className={cn('size-3.5', scanning && 'animate-spin')} aria-hidden="true" />
                {scanning ? 'Scanning…' : 'Run Risk Scan'}
              </button>
            )}
            <IllustrativeBadge>{liveSignals ? 'Live risk radar' : 'Illustrative signals & values'}</IllustrativeBadge>
          </div>
        </div>

        <div className="grid gap-5 lg:grid-cols-[1fr_380px]">
          <div className="flex flex-col gap-4">
            <div className="grid gap-2 sm:grid-cols-3" role="group" aria-label="Risk category filter">
              {(Object.keys(RISK_META) as RiskCategory[]).map((k) => {
                const m = RISK_META[k]
                const count = signals.filter((s) => s.category === k).length
                const on = filter === k
                return (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setFilter(on ? 'all' : k)}
                    aria-pressed={on}
                    className={cn('flex flex-col gap-1 rounded-lg border bg-card/60 p-4 text-left transition-all hover:-translate-y-0.5', on ? '' : 'border-border')}
                    style={on ? { borderColor: m.color, backgroundColor: `${m.color}12` } : undefined}
                  >
                    <span className="flex items-center justify-between">
                      <span className="font-heading text-xs font-semibold uppercase tracking-[0.16em]" style={{ color: m.color }}>
                        {m.label}
                      </span>
                      <span className="font-heading text-sm text-foreground tabular">{count}</span>
                    </span>
                    <span className="text-xs leading-relaxed text-muted-foreground">{m.description}</span>
                  </button>
                )
              })}
            </div>
            <div className="relative h-[440px] overflow-hidden rounded-lg border border-border bg-surface/40 md:h-[520px]">
              <div className="grid-bg absolute inset-0 opacity-40" aria-hidden="true" />
              <SceneFrame label="Rotating inventory risk radar with selectable markers" className="size-full" fallback={<StaticSceneFallback title="The risk radar" />}>
                {(active) => <RadarScene active={active} reduced={reduce} filter={filter} signals={signals} selectedId={selected?.id ?? null} onSelect={setSelected} />}
              </SceneFrame>
              <span className="absolute top-4 left-4 flex items-center gap-2 font-heading text-xs uppercase tracking-[0.18em] text-cyan">
                <Radar className="size-4" aria-hidden="true" /> Scanning {signals.length} signals
              </span>
            </div>
            {/* Accessible list alternative to the 3D markers */}
            <ul className="flex flex-wrap gap-2" aria-label="Risk signals">
              {signals.filter((s) => filter === 'all' || s.category === filter).map((s) => (
                <li key={s.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(s)}
                    aria-pressed={selected?.id === s.id}
                    className={cn('flex items-center gap-2 rounded-md border px-2.5 py-1.5 text-xs transition-colors', selected?.id === s.id ? 'border-cyan text-foreground' : 'border-border text-muted-foreground hover:text-foreground')}
                  >
                    <span className="size-1.5 rounded-full" style={{ backgroundColor: RISK_META[s.category].color }} aria-hidden="true" />
                    {s.product}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <div className="flex flex-col gap-5">
            <AnimatePresence mode="wait">
              {selected ? (
                <RiskSignalPanel key={selected.id} signal={selected} onClose={() => setSelected(null)} />
              ) : (
                <div className="glass rounded-lg p-5 text-sm text-muted-foreground">Select a risk marker on the radar to inspect it.</div>
              )}
            </AnimatePresence>
          </div>
        </div>

        <div className="flex flex-col gap-4">
          <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">Financial intelligence · sample values</h3>
          <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-border bg-border md:grid-cols-3 lg:grid-cols-6">
            {FINANCIAL_CARDS.map((c) => (
              <div key={c.label} className="flex flex-col gap-1.5 bg-background p-4">
                <dt className="text-xs leading-snug text-muted-foreground">{c.label}</dt>
                <dd className={cn('font-heading text-2xl font-semibold tabular', TONE[c.tone])}>{c.value}</dd>
                <span className="text-[11px] text-muted-foreground">{c.delta}</span>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  )
}

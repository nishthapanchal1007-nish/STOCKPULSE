'use client'

import dynamic from 'next/dynamic'
import { useState } from 'react'
import { useReducedMotion } from 'framer-motion'
import { ArrowUpRight, Check } from 'lucide-react'
import { SceneFrame } from '@/components/shared/scene-frame'
import { Reveal, SectionHeading, StaticSceneFallback } from '@/components/shared/section'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import type { PillarVariant } from '@/components/three/pillar-scenes'

const PillarScene = dynamic(() => import('@/components/three/pillar-scenes'), { ssr: false })

const PILLARS: {
  id: PillarVariant
  step: string
  title: string
  lead: string
  points: string[]
  detail: string
  href: string
}[] = [
  {
    id: 'predict',
    step: 'Predict',
    title: 'Forecast demand at product, distributor and locality level.',
    lead: 'Hyperlocal demand curves blend sell-through history with weather, festivals and local events.',
    points: ['SKU × locality forecasts at 7, 14 and 30 days', 'Confidence intervals, not single numbers', 'External signals: weather, festivals, seasonality'],
    detail:
      'Forecasts are produced per SKU, distributor and locality, then reconciled upward to cluster and regional totals. Each forecast carries a confidence band so planners know when to trust it and when to hedge.',
    href: '#forecasting',
  },
  {
    id: 'prevent',
    step: 'Prevent',
    title: 'Identify stockout, overstock, expiry and supply risks.',
    lead: 'Continuous scanning compares projected demand with stock cover, lead times and shelf life.',
    points: ['Stockout risk before replenishment arrives', 'Working capital blocked in excess stock', 'FEFO-aware expiry and slow-mover detection'],
    detail:
      'Every rack and every SKU is scored for stockout, overstock and expiry risk. Signals come with evidence and an estimated financial impact so teams can prioritise what matters.',
    href: '#risk-radar',
  },
  {
    id: 'rebalance',
    step: 'Rebalance',
    title: 'Find excess stock in the network before buying more.',
    lead: 'Before recommending a purchase order, StockPulse checks if participating distributors already hold the stock.',
    points: ['Distributor-to-distributor transfer matching', 'Reserve-stock validation at the source', 'Human approval before any commercial action'],
    detail:
      'The network exchange matches shortages with nearby excess, validates that the source keeps its reserve policy, and compares transfer cost with fresh procurement. Nothing moves without explicit approval.',
    href: '#network',
  },
]

function PillarCard({ pillar, index, onLearn }: { pillar: (typeof PILLARS)[number]; index: number; onLearn: () => void }) {
  const [hovered, setHovered] = useState(false)
  const reduce = useReducedMotion() ?? false
  return (
    <Reveal delay={index * 0.1} className="h-full">
      <article
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        onFocus={() => setHovered(true)}
        onBlur={() => setHovered(false)}
        className="group glow-border relative flex h-full flex-col overflow-hidden rounded-lg border border-border bg-card/70 transition-all duration-500 hover:-translate-y-1 hover:border-teal/40"
      >
        <div className="relative h-56 border-b border-border bg-surface/50">
          <div className="grid-bg absolute inset-0 opacity-60" aria-hidden="true" />
          <SceneFrame label={`${pillar.step} visualization`} className="size-full" fallback={<StaticSceneFallback title={pillar.step} />}>
            {(active) => <PillarScene variant={pillar.id} hovered={hovered} active={active} reduced={reduce} />}
          </SceneFrame>
          <span className="absolute top-4 left-4 font-heading text-xs font-semibold uppercase tracking-[0.22em] text-cyan">{pillar.step}</span>
        </div>
        <div className="flex flex-1 flex-col gap-4 p-6">
          <h3 className="text-balance text-xl font-semibold leading-snug text-foreground">{pillar.title}</h3>
          <p className="text-sm leading-relaxed text-muted-foreground">{pillar.lead}</p>
          <ul className="flex flex-col gap-2">
            {pillar.points.map((p) => (
              <li key={p} className="flex items-start gap-2 text-sm leading-relaxed text-foreground/85">
                <Check className="mt-0.5 size-4 shrink-0 text-teal" aria-hidden="true" />
                {p}
              </li>
            ))}
          </ul>
          <button
            type="button"
            onClick={onLearn}
            className="mt-auto inline-flex items-center gap-1.5 self-start pt-2 text-sm font-medium text-cyan transition-colors hover:text-foreground"
          >
            Learn more
            <ArrowUpRight className="size-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" aria-hidden="true" />
          </button>
        </div>
      </article>
    </Reveal>
  )
}

export function Pillars() {
  const [open, setOpen] = useState<(typeof PILLARS)[number] | null>(null)
  return (
    <section id="intelligence" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-14 px-5 md:px-8">
        <SectionHeading
          eyebrow="Predict · Prevent · Rebalance"
          title={
            <>
              Predict demand. Prevent losses. <span className="text-cyan">Rebalance inventory.</span>
            </>
          }
          description="Most inventory software tells you what to buy. StockPulse first checks whether the stock already exists somewhere in your distribution network."
        />
        <div className="grid gap-5 md:grid-cols-3">
          {PILLARS.map((p, i) => (
            <PillarCard key={p.id} pillar={p} index={i} onLearn={() => setOpen(p)} />
          ))}
        </div>
      </div>
      <Dialog open={open !== null} onOpenChange={(o) => !o && setOpen(null)}>
        <DialogContent className="glass border-border sm:max-w-lg">
          {open && (
            <>
              <DialogHeader>
                <span className="eyebrow">{open.step}</span>
                <DialogTitle className="text-balance text-xl leading-snug">{open.title}</DialogTitle>
                <DialogDescription className="leading-relaxed">{open.detail}</DialogDescription>
              </DialogHeader>
              <a
                href={open.href}
                onClick={() => setOpen(null)}
                className="inline-flex items-center justify-center gap-2 rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground hover:bg-cyan"
              >
                See it in action
                <ArrowUpRight className="size-4" aria-hidden="true" />
              </a>
            </>
          )}
        </DialogContent>
      </Dialog>
    </section>
  )
}

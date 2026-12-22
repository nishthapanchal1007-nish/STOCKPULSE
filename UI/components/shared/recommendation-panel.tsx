'use client'

import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { CloudSun, Sparkles, TrendingDown, TrendingUp } from 'lucide-react'
import { toast } from 'sonner'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { IllustrativeBadge } from '@/components/shared/section'
import { transfersApi, type ApiTransfer } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatINR, PRIMARY_TRANSFER } from '@/lib/data'
import { cn } from '@/lib/utils'

const OPTIONS = [
  {
    id: 'transfer',
    title: 'Network transfer from Distributor A',
    qty: 200,
    available: 300,
    feasibility: 'High · reserve stays at 9 days',
    cost: PRIMARY_TRANSFER.transportCost,
    eta: '3.5 h',
    confidence: 87,
  },
  {
    id: 'split',
    title: 'Split: 120 via transfer, 80 via fresh PO',
    qty: 200,
    available: 300,
    feasibility: 'High · lower source drawdown',
    cost: 1100 + 80 * 34,
    eta: '3.5 h + 4 days',
    confidence: 81,
  },
] as const

const FRESH_PO = { cost: 6800 + 1450, eta: '4 days' }

export function RecommendationPanel({ className }: { className?: string }) {
  const { user } = useAuth()
  const [idx, setIdx] = useState(0)
  const [decision, setDecision] = useState<'pending' | 'approved' | 'rejected'>('pending')
  const [confirm, setConfirm] = useState<'approve' | 'reject' | null>(null)
  const [liveTransfer, setLiveTransfer] = useState<ApiTransfer | null>(null)

  useEffect(() => {
    if (!user) {
      setLiveTransfer(null)
      return
    }
    transfersApi
      .list()
      .then((list) => {
        const pending = list.find((t) => t.status === 'pending') ?? list[0]
        if (!pending) return
        setLiveTransfer(pending)
        if (pending.status === 'approved' || pending.status === 'completed') setDecision('approved')
        else if (pending.status === 'rejected') setDecision('rejected')
        else setDecision('pending')
      })
      .catch(() => {})
  }, [user])

  const opt =
    liveTransfer && idx === 0
      ? {
          id: liveTransfer.transfer_code,
          title: `Network transfer from ${liveTransfer.source_distributor_name}`,
          qty: liveTransfer.suggested_quantity,
          available: liveTransfer.source_available_excess,
          feasibility: `High · reserve stays at ${liveTransfer.source_reserve_cover_days} days`,
          cost: liveTransfer.estimated_transport_cost,
          eta: `${liveTransfer.eta_hours} h`,
          confidence: 89,
        }
      : OPTIONS[idx]
  const freshPoBaseline = liveTransfer ? liveTransfer.estimated_purchase_avoided + liveTransfer.estimated_transport_cost : FRESH_PO.cost
  const saving = Math.max(0, freshPoBaseline - opt.cost)

  const headlineProduct = liveTransfer ? liveTransfer.product_name : 'Beverage 500 ml'
  const headlineDest = liveTransfer ? liveTransfer.destination_warehouse_name : 'Ahmedabad West'
  const evidenceItems = liveTransfer
    ? [
        { icon: TrendingUp, text: `Source excess: ${liveTransfer.source_available_excess} u`, cls: 'text-amber' },
        { icon: TrendingDown, text: `Destination shortfall: ${liveTransfer.destination_shortage} u`, cls: 'text-coral' },
        { icon: CloudSun, text: `Distance: ${liveTransfer.distance_km} km · ETA ${liveTransfer.eta_hours} h`, cls: 'text-cyan' },
      ]
    : [
        { icon: TrendingUp, text: 'Increasing local demand · +23% WoW', cls: 'text-amber' },
        { icon: CloudSun, text: 'Heatwave forecast · 43°C', cls: 'text-amber' },
        { icon: TrendingDown, text: 'Stock cover falling · 9 → 2 days', cls: 'text-coral' },
      ]

  return (
    <div className={cn('glow-border relative flex flex-col gap-5 rounded-lg border border-border bg-card/70 p-6', className)}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="flex items-center gap-2 font-heading text-xs font-semibold uppercase tracking-[0.2em] text-cyan">
          <Sparkles className="size-4" aria-hidden="true" /> StockPulse recommendation
        </span>
        <IllustrativeBadge>{liveTransfer ? 'Live AI match' : 'Demo output'}</IllustrativeBadge>
      </div>
      <p className="text-pretty text-xl font-semibold leading-snug text-foreground md:text-2xl">
        StockPulse has detected a potential shortage of <span className="text-cyan">{headlineProduct}</span> in {headlineDest}.
      </p>
      <div className="flex flex-col gap-2">
        <span className="text-[11px] uppercase tracking-wider text-muted-foreground">Evidence</span>
        <ul className="flex flex-wrap gap-2">
          {evidenceItems.map((e) => (
            <li key={e.text} className="flex items-center gap-2 rounded-md border border-border bg-muted/50 px-3 py-1.5 text-sm text-foreground/85">
              <e.icon className={cn('size-4', e.cls)} aria-hidden="true" /> {e.text}
            </li>
          ))}
        </ul>
      </div>
      <div className="rounded-md border border-teal/25 bg-teal/5 p-4">
        <p className="text-[11px] uppercase tracking-wider text-teal">Recommendation</p>
        <p className="mt-1 text-sm leading-relaxed text-foreground/90">
          {liveTransfer
            ? liveTransfer.explanation
            : 'Check available stock in nearby participating distributors before placing a new purchase order.'}
        </p>
      </div>

      <AnimatePresence mode="wait">
        <motion.div key={opt.id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.25 }} className="flex flex-col gap-4">
          <p className="text-sm font-medium text-foreground">{opt.title}</p>
          <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-border bg-border sm:grid-cols-3">
            {[
              ['Recommended qty', `${opt.qty} units`],
              ['Available nearby', `${opt.available} units`],
              ['Feasibility', opt.feasibility],
              ['Estimated cost', formatINR(opt.cost)],
              ['Delivery', opt.eta],
              ['Confidence', `${opt.confidence}%`],
            ].map(([k, v]) => (
              <div key={k} className="flex flex-col gap-0.5 bg-background p-3">
                <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">{k}</dt>
                <dd className="font-heading text-sm text-foreground tabular">{v}</dd>
              </div>
            ))}
          </dl>
          <div className="flex flex-col gap-2">
            <span className="text-[11px] uppercase tracking-wider text-muted-foreground">Vs. fresh procurement</span>
            {[
              { label: 'This option', value: opt.cost, color: 'bg-teal' },
              { label: 'Fresh purchase order', value: freshPoBaseline, color: 'bg-ice/70' },
            ].map((b) => (
              <div key={b.label} className="flex items-center gap-3 text-sm">
                <span className="w-36 shrink-0 text-muted-foreground">{b.label}</span>
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-muted">
                  <motion.div className={cn('h-full rounded-full', b.color)} initial={{ width: 0 }} animate={{ width: `${Math.min(100, (b.value / Math.max(1, freshPoBaseline)) * 100)}%` }} transition={{ duration: 0.6 }} />
                </div>
                <span className="w-20 text-right font-heading tabular">{formatINR(b.value)}</span>
              </div>
            ))}
            <p className="text-sm text-teal">Estimated saving: {formatINR(saving)} · avoids working capital lock-up</p>
          </div>
        </motion.div>
      </AnimatePresence>

      {decision === 'pending' ? (
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setConfirm('approve')} className="rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground hover:bg-cyan">
            Approve recommendation
          </button>
          <button type="button" onClick={() => setIdx((i) => (i + 1) % OPTIONS.length)} className="rounded-md border border-border px-4 py-2.5 text-sm text-foreground hover:bg-muted">
            View alternative
          </button>
          <button type="button" onClick={() => setConfirm('reject')} className="rounded-md border border-coral/40 px-4 py-2.5 text-sm text-coral hover:bg-coral/10">
            Reject
          </button>
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-3" role="status">
          <span className={cn('rounded-sm border px-2 py-1 font-heading text-xs uppercase tracking-[0.12em]', decision === 'approved' ? 'border-teal/40 bg-teal/10 text-teal' : 'border-coral/40 bg-coral/10 text-coral')}>
            {decision === 'approved' ? 'Approved by you · awaiting dispatch' : 'Rejected · feedback recorded'}
          </span>
          <button type="button" onClick={() => setDecision('pending')} className="text-xs text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
            Reset demo
          </button>
        </div>
      )}
      <p className="text-xs leading-relaxed text-muted-foreground">All commercial actions require explicit human approval. StockPulse never places orders or moves stock on its own.</p>

      <Dialog open={confirm !== null} onOpenChange={(o) => !o && setConfirm(null)}>
        <DialogContent className="glass border-border sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{confirm === 'approve' ? 'Approve this recommendation?' : 'Reject this recommendation?'}</DialogTitle>
            <DialogDescription>
              {confirm === 'approve'
                ? `${opt.title} — ${opt.qty} units at an estimated ${formatINR(opt.cost)}. Both distributors will be asked to confirm before dispatch.`
                : 'StockPulse will record your feedback and fall back to a fresh purchase order suggestion.'}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2">
            <button type="button" onClick={() => setConfirm(null)} className="rounded-md border border-border px-4 py-2 text-sm hover:bg-muted">
              Cancel
            </button>
            <button
              type="button"
              onClick={async () => {
                const approved = confirm === 'approve'
                if (liveTransfer && idx === 0 && liveTransfer.status === 'pending') {
                  try {
                    const updated = approved
                      ? await transfersApi.approve(liveTransfer.id)
                      : await transfersApi.reject(liveTransfer.id)
                    setLiveTransfer(updated)
                    setDecision(approved ? 'approved' : 'rejected')
                    setConfirm(null)
                    toast[approved ? 'success' : 'message'](
                      approved ? `Transfer ${updated.transfer_code} approved` : `Transfer ${updated.transfer_code} rejected`,
                      { description: 'Recorded in database audit trail.' },
                    )
                    return
                  } catch (err) {
                    toast.error(err instanceof Error ? err.message : 'Action failed')
                    setConfirm(null)
                    return
                  }
                }
                setDecision(approved ? 'approved' : 'rejected')
                setConfirm(null)
                toast[approved ? 'success' : 'message'](approved ? 'Recommendation approved' : 'Recommendation rejected', { description: 'Demo only — no real order or transfer was created.' })
              }}
              className={cn('rounded-md px-4 py-2 text-sm font-medium text-primary-foreground', confirm === 'approve' ? 'bg-teal hover:bg-cyan' : 'bg-coral hover:opacity-90')}
            >
              {confirm === 'approve' ? 'Confirm approval' : 'Confirm rejection'}
            </button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

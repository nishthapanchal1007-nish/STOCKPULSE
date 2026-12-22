'use client'

import { useState } from 'react'
import { ArrowRight, CheckCircle2, ShieldCheck, XCircle } from 'lucide-react'
import { toast } from 'sonner'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import { IllustrativeBadge } from '@/components/shared/section'
import { formatINR } from '@/lib/data'
import type { TransferRecommendation, TransferStatus } from '@/lib/types'
import { cn } from '@/lib/utils'

const STATUS_STYLE: Record<TransferStatus, { label: string; cls: string }> = {
  awaiting: { label: 'Awaiting approval', cls: 'border-amber/40 bg-amber/10 text-amber' },
  approved: { label: 'Approved · pending dispatch', cls: 'border-teal/40 bg-teal/10 text-teal' },
  rejected: { label: 'Rejected', cls: 'border-coral/40 bg-coral/10 text-coral' },
}

export function TransferDetails({ t }: { t: TransferRecommendation }) {
  const rows: [string, string][] = [
    ['Distance between warehouses', `${t.distanceKm} km`],
    ['Transport cost', formatINR(t.transportCost)],
    ['Expected delivery', `${t.etaHours} hours`],
    ['Source reserve after transfer', `${t.reserveAfterTransfer} units · ${t.reserveCoverDays} days`],
    ['Reserve policy', `≥ ${t.reservePolicyDays} days of cover`],
    ['Purchase order avoided', formatINR(t.purchaseAvoided)],
    ['Net saving vs. fresh PO', formatINR(t.purchaseAvoided - t.transportCost)],
  ]
  return (
    <dl className="flex flex-col divide-y divide-border">
      {rows.map(([k, v]) => (
        <div key={k} className="flex items-center justify-between gap-4 py-2.5 text-sm">
          <dt className="text-muted-foreground">{k}</dt>
          <dd className="font-heading text-foreground tabular">{v}</dd>
        </div>
      ))}
    </dl>
  )
}

export function TransferCard({
  transfer,
  status,
  onStatusChange,
  className,
}: {
  transfer: TransferRecommendation
  status: TransferStatus
  onStatusChange: (s: TransferStatus, reason?: string) => void | Promise<void>
  className?: string
}) {
  const [dialog, setDialog] = useState<'details' | 'approve' | 'reject' | null>(null)
  const [reason, setReason] = useState('')
  const reserveOk = transfer.reserveCoverDays >= transfer.reservePolicyDays
  const st = STATUS_STYLE[status]

  return (
    <div className={cn('glass flex flex-col gap-4 rounded-lg p-5 shadow-2xl', className)}>
      <div className="flex items-center justify-between gap-3">
        <span className="font-heading text-xs font-semibold uppercase tracking-[0.2em] text-cyan">Transfer recommendation</span>
        <span className="font-heading text-[10px] text-muted-foreground">{transfer.id}</span>
      </div>
      <div className="flex flex-col gap-1">
        <span className="text-[11px] uppercase tracking-wider text-muted-foreground">Product</span>
        <span className="text-lg font-semibold text-foreground">{transfer.product}</span>
      </div>
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
        <div className="rounded-md border border-amber/30 bg-amber/5 p-2.5">
          <span className="block text-[10px] uppercase tracking-wider text-amber">Source</span>
          <span className="text-sm text-foreground">{transfer.source.split(' · ')[0]}</span>
          <span className="block font-heading text-xs text-muted-foreground tabular">{transfer.availableExcess} excess</span>
        </div>
        <ArrowRight className="size-4 text-cyan" aria-hidden="true" />
        <div className="rounded-md border border-coral/30 bg-coral/5 p-2.5">
          <span className="block text-[10px] uppercase tracking-wider text-coral">Destination</span>
          <span className="text-sm text-foreground">{transfer.destination.split(' · ')[0]}</span>
          <span className="block font-heading text-xs text-muted-foreground tabular">{transfer.required} required</span>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 text-center">
        {[
          ['Transfer', `${transfer.transferQty} u`],
          ['Distance', `${transfer.distanceKm} km`],
          ['ETA', `${transfer.etaHours} h`],
        ].map(([k, v]) => (
          <div key={k} className="rounded-md bg-muted/60 py-2">
            <span className="block text-[10px] uppercase tracking-wider text-muted-foreground">{k}</span>
            <span className="font-heading text-sm text-foreground tabular">{v}</span>
          </div>
        ))}
      </div>
      <div className="flex flex-col gap-1.5 text-sm">
        <div className="flex items-center justify-between">
          <span className="text-muted-foreground">Transport cost</span>
          <span className="font-heading tabular">{formatINR(transfer.transportCost)}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-muted-foreground">Purchase avoided</span>
          <span className="font-heading text-teal tabular">{formatINR(transfer.purchaseAvoided)}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-muted-foreground">Reserve validation</span>
          <span className={cn('inline-flex items-center gap-1 font-heading text-xs', reserveOk ? 'text-teal' : 'text-coral')}>
            <ShieldCheck className="size-3.5" aria-hidden="true" />
            {reserveOk ? `Pass · ${transfer.reserveCoverDays}d ≥ ${transfer.reservePolicyDays}d` : 'Fails policy'}
          </span>
        </div>
      </div>
      <div className="flex items-center justify-between gap-2">
        <span className={cn('rounded-sm border px-2 py-1 font-heading text-[11px] uppercase tracking-[0.12em]', st.cls)} role="status">
          {st.label}
        </span>
        <IllustrativeBadge>Demo</IllustrativeBadge>
      </div>
      <div className="grid grid-cols-3 gap-2">
        <button type="button" onClick={() => setDialog('details')} className="rounded-md border border-border px-3 py-2 text-sm text-foreground hover:bg-muted">
          View details
        </button>
        <button
          type="button"
          disabled={status !== 'awaiting'}
          onClick={() => setDialog('approve')}
          className="rounded-md bg-teal px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-cyan disabled:cursor-not-allowed disabled:opacity-40"
        >
          Approve
        </button>
        <button
          type="button"
          disabled={status !== 'awaiting'}
          onClick={() => setDialog('reject')}
          className="rounded-md border border-coral/40 px-3 py-2 text-sm text-coral hover:bg-coral/10 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Reject
        </button>
      </div>
      {status !== 'awaiting' && (
        <button type="button" onClick={() => onStatusChange('awaiting')} className="self-start text-xs text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
          Reset demo decision
        </button>
      )}

      <Dialog open={dialog !== null} onOpenChange={(o) => !o && setDialog(null)}>
        <DialogContent className="glass border-border sm:max-w-md">
          {dialog === 'details' && (
            <>
              <DialogHeader>
                <DialogTitle>Transfer {transfer.id}</DialogTitle>
                <DialogDescription>
                  {transfer.transferQty} units of {transfer.product} from {transfer.source} to {transfer.destination}.
                </DialogDescription>
              </DialogHeader>
              <TransferDetails t={transfer} />
              <p className="text-xs leading-relaxed text-muted-foreground">
                Values are illustrative. In production, routes and costs come from the optimization service and reserve rules from each distributor&apos;s policy.
              </p>
            </>
          )}
          {dialog === 'approve' && (
            <>
              <DialogHeader>
                <DialogTitle className="flex items-center gap-2">
                  <CheckCircle2 className="size-5 text-teal" aria-hidden="true" /> Approve this transfer?
                </DialogTitle>
                <DialogDescription>
                  This confirms a commercial action between two distributors. StockPulse never executes transfers automatically — your approval is recorded and both parties are notified.
                </DialogDescription>
              </DialogHeader>
              <TransferDetails t={transfer} />
              <DialogFooter className="gap-2">
                <button type="button" onClick={() => setDialog(null)} className="rounded-md border border-border px-4 py-2 text-sm hover:bg-muted">
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    void onStatusChange('approved')
                    setDialog(null)
                    if (transfer.source_type === 'illustrative') {
                      toast.success('Transfer approved', { description: `${transfer.id} queued for dispatch confirmation (demo).` })
                    }
                  }}
                  className="rounded-md bg-teal px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-cyan"
                >
                  Confirm approval
                </button>
              </DialogFooter>
            </>
          )}
          {dialog === 'reject' && (
            <>
              <DialogHeader>
                <DialogTitle className="flex items-center gap-2">
                  <XCircle className="size-5 text-coral" aria-hidden="true" /> Reject this transfer
                </DialogTitle>
                <DialogDescription>Tell the model why, so future recommendations improve.</DialogDescription>
              </DialogHeader>
              <label htmlFor="reject-reason" className="text-sm text-muted-foreground">
                Reason (optional)
              </label>
              <Textarea id="reject-reason" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Source distributor has a committed order" maxLength={300} />
              <DialogFooter className="gap-2">
                <button type="button" onClick={() => setDialog(null)} className="rounded-md border border-border px-4 py-2 text-sm hover:bg-muted">
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const cleanReason = reason.trim() || undefined
                    void onStatusChange('rejected', cleanReason)
                    setDialog(null)
                    setReason('')
                    if (transfer.source_type === 'illustrative') {
                      toast('Transfer rejected', { description: 'Feedback recorded (demo). A fresh PO recommendation will be shown.' })
                    }
                  }}
                  className="rounded-md bg-coral px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
                >
                  Reject transfer
                </button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

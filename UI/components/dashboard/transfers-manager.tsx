'use client'

import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, CheckCircle2, Loader2, Sparkles, Truck, XCircle } from 'lucide-react'
import { toast } from 'sonner'
import { transfersApi, type ApiTransfer } from '@/lib/api'
import { formatINR } from '@/lib/data'
import { cn } from '@/lib/utils'

const BADGE_STYLE: Record<ApiTransfer['status'], string> = {
  pending: 'border-amber/40 bg-amber/10 text-amber',
  approved: 'border-cyan/40 bg-cyan/10 text-cyan',
  rejected: 'border-coral/40 bg-coral/10 text-coral',
  completed: 'border-teal/40 bg-teal/15 text-teal',
}

export function TransfersManager({ onDataChanged }: { onDataChanged?: () => void }) {
  const [transfers, setTransfers] = useState<ApiTransfer[]>([])
  const [loading, setLoading] = useState(true)
  const [optimizing, setOptimizing] = useState(false)
  const [busyId, setBusyId] = useState<number | null>(null)

  const loadTransfers = useCallback(async () => {
    setLoading(true)
    try {
      const list = await transfersApi.list()
      setTransfers(list)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to load transfers')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadTransfers()
  }, [loadTransfers])

  const handleRunOptimizer = async () => {
    setOptimizing(true)
    try {
      const created = await transfersApi.generate()
      toast.success(
        created.length > 0
          ? `OR-Tools generated ${created.length} new redistribution match(es)`
          : 'No new transfer imbalances detected right now.',
      )
      await loadTransfers()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Optimizer run failed')
    } finally {
      setOptimizing(false)
    }
  }

  const handleDecision = async (t: ApiTransfer, action: 'approve' | 'reject' | 'complete') => {
    setBusyId(t.id)
    try {
      const updated =
        action === 'approve'
          ? await transfersApi.approve(t.id)
          : action === 'reject'
            ? await transfersApi.reject(t.id, 'Rejected by distributor manager')
            : await transfersApi.complete(t.id, 'Dispatched and received at destination warehouse')
      toast.success(`Transfer ${updated.transfer_code} marked ${updated.status}`)
      await loadTransfers()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Action failed')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card/60 p-4">
        <div>
          <h2 className="font-heading text-base font-semibold text-foreground">
            Distributor-to-Distributor Redistribution Workflow
          </h2>
          <p className="mt-0.5 text-xs text-muted-foreground">
            AI matches excess stock with shortages using Google OR-Tools. Inventory updates only after human approval and completion.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void handleRunOptimizer()}
          disabled={optimizing}
          className="inline-flex items-center gap-2 rounded-md bg-teal px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan disabled:opacity-60"
        >
          {optimizing ? <Loader2 className="size-3.5 animate-spin" /> : <Sparkles className="size-3.5" />}
          Run OR-Tools Optimizer
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center gap-2 rounded-lg border border-border bg-card/60 p-8 text-xs text-muted-foreground">
          <Loader2 className="size-4 animate-spin text-teal" /> Loading transfer requests…
        </div>
      ) : transfers.length === 0 ? (
        <div className="rounded-lg border border-border bg-card/60 p-8 text-center text-sm text-muted-foreground">
          No transfer requests yet. Click &ldquo;Run OR-Tools Optimizer&rdquo; to scan participating distributors.
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {transfers.map((t) => (
            <div key={t.id} className="glass flex flex-col gap-3 rounded-lg p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-cyan">{t.transfer_code}</span>
                  <h3 className="text-base font-semibold text-foreground">{t.product_name} · {t.suggested_quantity} units</h3>
                </div>
                <span className={cn('rounded border px-2 py-0.5 font-heading text-[10px] uppercase', BADGE_STYLE[t.status])}>
                  {t.status}
                </span>
              </div>

              <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2 text-xs">
                <div className="rounded border border-amber/30 bg-amber/5 p-2.5">
                  <span className="block text-[10px] uppercase text-amber">Source</span>
                  <span className="font-medium text-foreground">{t.source_distributor_name}</span>
                  <span className="block text-muted-foreground">{t.source_warehouse_name} · after: {t.source_stock_after} u</span>
                </div>
                <ArrowRight className="size-4 text-cyan" />
                <div className="rounded border border-coral/30 bg-coral/5 p-2.5">
                  <span className="block text-[10px] uppercase text-coral">Destination</span>
                  <span className="font-medium text-foreground">{t.destination_distributor_name}</span>
                  <span className="block text-muted-foreground">{t.destination_warehouse_name} · after: {t.destination_stock_after} u</span>
                </div>
              </div>

              <p className="text-xs leading-relaxed text-muted-foreground">{t.explanation}</p>

              <div className="grid grid-cols-3 gap-2 rounded-md border border-border bg-background/60 p-2.5 text-center text-xs tabular">
                <div>
                  <span className="block text-[10px] text-muted-foreground">Transport</span>
                  <span className="font-heading text-foreground">{formatINR(t.estimated_transport_cost)}</span>
                </div>
                <div>
                  <span className="block text-[10px] text-muted-foreground">PO Avoided</span>
                  <span className="font-heading text-cyan">{formatINR(t.estimated_purchase_avoided)}</span>
                </div>
                <div>
                  <span className="block text-[10px] text-muted-foreground">Net Saving</span>
                  <span className="font-heading text-teal">{formatINR(t.net_savings)}</span>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <span className="text-[11px] text-muted-foreground">
                  {t.distance_km} km · ETA {t.eta_hours} h · {t.solver_method}
                </span>
                <div className="flex gap-2">
                  {t.status === 'pending' && (
                    <>
                      <button
                        type="button"
                        disabled={busyId === t.id}
                        onClick={() => void handleDecision(t, 'approve')}
                        className="inline-flex items-center gap-1 rounded-md bg-teal px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
                      >
                        <CheckCircle2 className="size-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        disabled={busyId === t.id}
                        onClick={() => void handleDecision(t, 'reject')}
                        className="inline-flex items-center gap-1 rounded-md border border-coral/40 px-3 py-1.5 text-xs text-coral hover:bg-coral/10 disabled:opacity-50"
                      >
                        <XCircle className="size-3.5" /> Reject
                      </button>
                    </>
                  )}
                  {t.status === 'approved' && (
                    <button
                      type="button"
                      disabled={busyId === t.id}
                      onClick={() => void handleDecision(t, 'complete')}
                      className="inline-flex items-center gap-1 rounded-md bg-cyan px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
                    >
                      <Truck className="size-3.5" /> Confirm Completed & Update Inventory
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

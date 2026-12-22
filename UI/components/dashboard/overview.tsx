'use client'

import dynamic from 'next/dynamic'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useReducedMotion } from 'framer-motion'
import { Area, AreaChart, CartesianGrid, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AlertTriangle, ArrowRightLeft, Boxes, CheckCircle2, Clock, PackageX, PiggyBank } from 'lucide-react'
import { toast } from 'sonner'
import { SceneFrame } from '@/components/shared/scene-frame'
import { StaticSceneFallback } from '@/components/shared/section'
import { RecommendationPanel } from '@/components/shared/recommendation-panel'
import {
  dashboardApi,
  distributorsApi,
  forecastApi,
  productsApi,
  risksApi,
  transfersApi,
  warehousesApi,
  type ApiDashboardSummary,
  type ApiForecast,
  type ApiRisk,
  type ApiTransfer,
} from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatINR, STATUS_COLORS, STATUS_LABELS } from '@/lib/data'
import type { InventoryStatus, RiskCategory, RiskSignal } from '@/lib/types'
import { cn } from '@/lib/utils'

const RadarScene = dynamic(() => import('@/components/three/radar-scene'), { ssr: false })

function Card({ title, children, className, action }: { title: string; children: React.ReactNode; className?: string; action?: React.ReactNode }) {
  return (
    <section className={cn('flex flex-col gap-4 rounded-lg border border-border bg-card/60 p-5', className)} aria-label={title}>
      <header className="flex items-center justify-between gap-3">
        <h2 className="font-heading text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">{title}</h2>
        {action}
      </header>
      {children}
    </section>
  )
}

export function DashboardOverview({
  location,
  query,
  onDataChanged,
}: {
  location: string
  query: string
  onDataChanged?: () => void
}) {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const [selected, setSelected] = useState<RiskSignal | null>(null)
  const [chartLocalities, setChartLocalities] = useState<string[]>([])
  const [chartLocality, setChartLocality] = useState<string>('')
  const [summary, setSummary] = useState<ApiDashboardSummary | null>(null)
  const [risks, setRisks] = useState<ApiRisk[]>([])
  const [transfers, setTransfers] = useState<ApiTransfer[]>([])
  const [peers, setPeers] = useState<{ id: number; name: string; locality: string; warehouse_count: number; distance_km: number | null; share_excess_stock: boolean }[]>([])
  const [chartForecast, setChartForecast] = useState<ApiForecast | null>(null)

  const loadDashboard = useCallback(async () => {
    if (!user) return
    try {
      const [sum, riskList, trList, peerList, prods, whList] = await Promise.all([
        dashboardApi.summary(location, query),
        risksApi.list('all', location),
        transfersApi.list(),
        distributorsApi.connected(),
        productsApi.list(),
        warehousesApi.list(),
      ])
      setSummary(sum)
      setRisks(riskList)
      setTransfers(trList.filter((t) => t.status === 'pending' || t.status === 'approved'))
      setPeers(peerList.filter((p) => p.id !== user.distributor_id))

      const locs = Array.from(new Set(whList.map((w) => w.locality))).filter(Boolean)
      setChartLocalities(locs)
      const activeLoc = chartLocality && locs.includes(chartLocality) ? chartLocality : (locs[0] ?? '')
      if (activeLoc && activeLoc !== chartLocality) {
        setChartLocality(activeLoc)
      }

      if (prods.length > 0) {
        const fc = await forecastApi.get(prods[0].id, 14, activeLoc || undefined)
        setChartForecast(fc)
      } else {
        setChartForecast(sum.primary_forecast)
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to refresh dashboard data')
    }
  }, [chartLocality, location, query, user])

  useEffect(() => {
    void loadDashboard()
  }, [loadDashboard])

  const health: Record<InventoryStatus, number> = summary?.inventory_health ?? {
    healthy: 0,
    excess: 0,
    stockout: 0,
    expiry: 0,
  }
  const healthTotal = Object.values(health).reduce((a, b) => a + b, 0) || 1

  const alerts: RiskSignal[] = useMemo(
    () =>
      risks
        .filter((r) => !query || `${r.product_name} ${r.sku}`.toLowerCase().includes(query.toLowerCase()))
        .map((r, i) => ({
          id: `risk-${r.id}`,
          sku: r.sku,
          product: r.product_name,
          location: `${r.warehouse_name} · ${r.locality}`,
          category: (r.risk_category === 'dead_stock' ? 'overstock' : r.risk_category) as RiskCategory,
          evidence: r.evidence,
          confidence: r.confidence,
          impact: r.estimated_financial_impact,
          action: r.recommended_action,
          angle: ((i * 1.15) % 6.1) + 0.2,
          radius: r.risk_level === 'critical' ? 0.35 : 0.65,
        })),
    [query, risks],
  )

  const kpis = summary?.kpis
  const widgets = [
    { label: 'Active SKUs', value: String(kpis?.total_products ?? 0), icon: Boxes, tone: 'text-foreground' },
    { label: 'Healthy inventory', value: `${Math.round((health.healthy / healthTotal) * 100)}%`, icon: CheckCircle2, tone: 'text-teal' },
    { label: 'Stockout alerts', value: String(kpis?.stockout_alerts ?? 0), icon: AlertTriangle, tone: 'text-coral' },
    { label: 'Overstock & dead', value: String((kpis?.overstock_alerts ?? 0) + (kpis?.dead_stock_alerts ?? 0)), icon: PackageX, tone: 'text-amber' },
    { label: 'Expiry risks', value: String(kpis?.expiry_alerts ?? 0), icon: Clock, tone: 'text-ice' },
    { label: 'Transfer savings', value: formatINR(kpis?.transfer_savings_potential ?? 0), icon: PiggyBank, tone: 'text-cyan' },
  ]

  const forecastPoints = chartForecast?.points ?? summary?.primary_forecast?.points ?? []

  const handleTransferAction = async (t: ApiTransfer, action: 'approve' | 'reject' | 'complete') => {
    try {
      const updated =
        action === 'approve'
          ? await transfersApi.approve(t.id)
          : action === 'reject'
            ? await transfersApi.reject(t.id, 'Rejected from dashboard overview')
            : await transfersApi.complete(t.id)
      toast.success(`${updated.transfer_code} ${updated.status}`)
      await loadDashboard()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Transfer update failed')
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <ul className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        {widgets.map((w) => (
          <li key={w.label} className="flex flex-col gap-3 rounded-lg border border-border bg-card/60 p-4">
            <w.icon className={cn('size-4', w.tone)} aria-hidden="true" />
            <span className={cn('font-heading text-2xl font-semibold tabular', w.tone)}>{w.value}</span>
            <span className="text-xs text-muted-foreground">{w.label}</span>
          </li>
        ))}
      </ul>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Inventory health" className="xl:col-span-1">
          <div className="flex h-3 overflow-hidden rounded-full bg-muted" role="img" aria-label="Inventory health distribution">
            {(Object.keys(health) as InventoryStatus[]).map((k) => (
              <div key={k} style={{ width: `${(health[k] / healthTotal) * 100}%`, background: STATUS_COLORS[k] }} />
            ))}
          </div>
          <ul className="grid grid-cols-2 gap-3">
            {(Object.keys(health) as InventoryStatus[]).map((k) => (
              <li key={k} className="flex items-center justify-between rounded-md border border-border bg-background/60 px-3 py-2 text-sm">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <span className="size-2 rounded-full" style={{ background: STATUS_COLORS[k] }} aria-hidden="true" />
                  {STATUS_LABELS[k]}
                </span>
                <span className="font-heading tabular text-foreground">{health[k]}</span>
              </li>
            ))}
          </ul>
          <p className="text-xs leading-relaxed text-muted-foreground">
            Inventory value: <strong className="text-foreground">{formatINR(kpis?.total_inventory_value ?? 0)}</strong> across {kpis?.total_warehouses ?? 0} warehouse(s).
          </p>
        </Card>

        <Card
          title={`Demand forecast · ${chartForecast?.product_name ?? 'Primary SKU'}`}
          className="xl:col-span-2"
          action={
            <div className="flex gap-1" role="group" aria-label="Forecast locality">
              {chartLocalities.map((l) => (
                <button
                  key={l}
                  type="button"
                  aria-pressed={chartLocality === l}
                  onClick={() => setChartLocality(l)}
                  className={cn('rounded-sm px-2 py-1 text-xs', chartLocality === l ? 'bg-teal/15 text-teal' : 'text-muted-foreground hover:text-foreground')}
                >
                  {l}
                </button>
              ))}
            </div>
          }
        >
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={200}>
              <AreaChart data={forecastPoints} margin={{ left: -18, right: 6, top: 6 }}>
                <defs>
                  <linearGradient id="dashFc" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="var(--teal)" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="var(--teal)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={{ fill: 'var(--muted-foreground)', fontSize: 11 }} tickLine={false} axisLine={false} interval="preserveStartEnd" />
                <YAxis tick={{ fill: 'var(--muted-foreground)', fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background: 'var(--popover)', border: '1px solid var(--border)', borderRadius: 6, fontSize: 12 }} />
                <Area type="monotone" dataKey="predicted" name="Predicted" stroke="var(--teal)" strokeWidth={2} fill="url(#dashFc)" />
                <Line type="monotone" dataKey="historical" name="Historical" stroke="var(--ice)" strokeDasharray="4 4" dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Risk radar preview">
          <div className="relative aspect-square w-full overflow-hidden rounded-md border border-border bg-background/60">
            <SceneFrame label="Inventory risk radar preview" className="size-full" fallback={<StaticSceneFallback title="Risk radar" />}>
              {(active) => <RadarScene active={active} reduced={reduce} filter="all" signals={alerts} selectedId={selected?.id ?? null} onSelect={setSelected} />}
            </SceneFrame>
          </div>
          {selected ? (
            <div className="rounded-md border border-border bg-background/60 p-3 text-sm">
              <p className="font-medium text-foreground">{selected.product}</p>
              <p className="text-xs text-muted-foreground">{selected.location} · {Math.round(selected.confidence * 100)}% confidence</p>
              <p className="mt-2 text-xs leading-relaxed text-foreground/85">{selected.action}</p>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">Select a marker or alert below to inspect a signal.</p>
          )}
        </Card>

        <Card title="Connected network distributors">
          <ul className="flex flex-col divide-y divide-border">
            {peers.map((p) => (
              <li key={p.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                <div className="flex min-w-0 flex-col">
                  <span className="truncate text-foreground">{p.name}</span>
                  <span className="truncate text-xs text-muted-foreground">
                    {p.locality} · {p.warehouse_count} DC{p.distance_km ? ` · ${p.distance_km} km` : ''}
                  </span>
                </div>
                <span className="shrink-0 rounded bg-teal/15 px-2 py-0.5 font-heading text-[10px] text-teal">
                  {p.share_excess_stock ? 'Opted in' : 'Private'}
                </span>
              </li>
            ))}
            {peers.length === 0 && <li className="py-3 text-sm text-muted-foreground">No participating peers connected.</li>}
          </ul>
        </Card>

        <Card title={`Active risk alerts · ${alerts.length}`}>
          <ul className="flex max-h-80 flex-col gap-2 overflow-y-auto pr-1">
            {alerts.map((a) => (
              <li key={a.id}>
                <button type="button" onClick={() => setSelected(a)} className="flex w-full items-start gap-3 rounded-md border border-border bg-background/60 p-3 text-left transition-colors hover:border-teal/40">
                  <span className="mt-1.5 size-2 shrink-0 rounded-full" style={{ background: a.category === 'stockout' ? '#EF6868' : a.category === 'overstock' ? '#F5A623' : '#78B6E5' }} aria-hidden="true" />
                  <span className="flex min-w-0 flex-col gap-0.5">
                    <span className="truncate text-sm text-foreground">{a.product}</span>
                    <span className="truncate text-xs text-muted-foreground">{a.category} · {a.location}</span>
                  </span>
                  <span className="ml-auto shrink-0 font-heading text-xs tabular text-muted-foreground">{formatINR(a.impact)}</span>
                </button>
              </li>
            ))}
            {alerts.length === 0 && <li className="text-sm text-muted-foreground">No active risks for this filter.</li>}
          </ul>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1fr_1.2fr]">
        <Card title={`Pending & approved transfers · ${transfers.length}`}>
          <ul className="flex flex-col gap-3">
            {transfers.map((t) => (
              <li key={t.id} className="flex flex-col gap-3 rounded-md border border-border bg-background/60 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 flex-col">
                    <span className="text-sm font-medium text-foreground">{t.product_name} · {t.suggested_quantity} units</span>
                    <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
                      {t.source_distributor_name} <ArrowRightLeft className="size-3" aria-hidden="true" /> {t.destination_distributor_name}
                    </span>
                  </div>
                  <span className="shrink-0 font-heading text-[11px] text-cyan">{t.transfer_code}</span>
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs text-muted-foreground">{formatINR(t.estimated_transport_cost)} · ETA {t.eta_hours} h · {t.status}</span>
                  <div className="flex gap-2">
                    {t.status === 'pending' && (
                      <>
                        <button
                          type="button"
                          onClick={() => void handleTransferAction(t, 'approve')}
                          className="rounded-md bg-teal px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-cyan"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleTransferAction(t, 'reject')}
                          className="rounded-md border border-border px-3 py-1.5 text-xs text-foreground hover:bg-muted"
                        >
                          Reject
                        </button>
                      </>
                    )}
                    {t.status === 'approved' && (
                      <button
                        type="button"
                        onClick={() => void handleTransferAction(t, 'complete')}
                        className="rounded-md bg-cyan px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90"
                      >
                        Mark Completed
                      </button>
                    )}
                  </div>
                </div>
              </li>
            ))}
            {transfers.length === 0 && (
              <li className="text-sm text-muted-foreground">All pending transfer approvals have been reviewed.</li>
            )}
          </ul>
        </Card>
        <RecommendationPanel />
      </div>
    </div>
  )
}

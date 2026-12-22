'use client'

import dynamic from 'next/dynamic'
import { useEffect, useMemo, useState } from 'react'
import { useReducedMotion } from 'framer-motion'
import { CalendarDays, CloudSun, MapPin, PartyPopper, TrendingDown, TrendingUp, Minus, Leaf } from 'lucide-react'
import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { SceneFrame } from '@/components/shared/scene-frame'
import { IllustrativeBadge, SectionHeading, StaticSceneFallback } from '@/components/shared/section'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { forecastApi, productsApi, warehousesApi, type ApiForecast, type ApiProduct } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { LOCALITIES, PRODUCTS } from '@/lib/data'
import { getForecast, getLocalityHeat } from '@/lib/forecast'
import type { ForecastResult } from '@/lib/types'
import { cn } from '@/lib/utils'

const ForecastScene = dynamic(() => import('@/components/three/forecast-scene'), { ssr: false })

const HORIZONS = [7, 14, 30] as const
const DRIVER_ICONS = { Weather: CloudSun, Festivals: PartyPopper, Seasonality: Leaf, 'Local events': CalendarDays } as const

function heatColor(t: number) {
  // ice (low) -> teal -> amber (high)
  const stops = [
    [120, 182, 229],
    [32, 199, 183],
    [245, 166, 35],
  ]
  const s = t < 0.5 ? 0 : 1
  const k = t < 0.5 ? t / 0.5 : (t - 0.5) / 0.5
  const c = stops[s].map((v, i) => Math.round(v + (stops[s + 1][i] - v) * k))
  return `rgb(${c.join(',')})`
}

export function ForecastingSection() {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const [locality, setLocality] = useState<string>('Satellite')
  const [productId, setProductId] = useState<string>('bev-500')
  const [horizon, setHorizon] = useState<(typeof HORIZONS)[number]>(14)
  const [apiProducts, setApiProducts] = useState<ApiProduct[]>([])
  const [apiLocalities, setApiLocalities] = useState<string[]>([])
  const [selectedApiProductId, setSelectedApiProductId] = useState<number | null>(null)
  const [liveForecast, setLiveForecast] = useState<ForecastResult | null>(null)
  const [modelMeta, setModelMeta] = useState<{ model: string; notes: string | null; evalMetrics?: ApiForecast['eval_metrics'] } | null>(null)

  useEffect(() => {
    if (!user) {
      setApiProducts([])
      setApiLocalities([])
      setSelectedApiProductId(null)
      setLiveForecast(null)
      setModelMeta(null)
      return
    }
    let cancelled = false
    Promise.all([productsApi.list(), warehousesApi.list()])
      .then(([prods, whs]) => {
        if (cancelled) return
        if (prods.length > 0) {
          setApiProducts(prods)
          setSelectedApiProductId((prev) => prev ?? prods[0].id)
        }
        const locs = Array.from(new Set(whs.map((w) => w.locality))).filter(Boolean)
        if (locs.length > 0) {
          setApiLocalities(locs)
          setLocality((prev) => (locs.includes(prev) ? prev : locs[0]))
        }
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [user])

  useEffect(() => {
    if (!user || !selectedApiProductId) return
    let cancelled = false
    forecastApi
      .get(selectedApiProductId, horizon, locality)
      .then((res) => {
        if (cancelled) return
        setLiveForecast({
          source: res.source,
          locality: res.locality,
          product: res.product_name,
          horizon: res.horizon_days,
          points: res.points,
          expectedDemand: res.predicted_demand,
          trendPct: res.trend_pct,
          confidence: Math.round(res.confidence_score * 100),
          stockoutDate: res.stockout_date,
          inventoryRequirement: res.recommended_reorder_qty,
          currentStock: res.current_stock,
          drivers: res.drivers,
        })
        setModelMeta({ model: res.model_used, notes: res.notes, evalMetrics: res.eval_metrics })
      })
      .catch(() => {
        if (!cancelled) {
          setLiveForecast(null)
          setModelMeta(null)
        }
      })
    return () => {
      cancelled = true
    }
  }, [user, selectedApiProductId, horizon, locality])

  const fallbackForecast = useMemo(() => getForecast(locality, productId, horizon), [locality, productId, horizon])
  const forecast = liveForecast ?? fallbackForecast
  const heat = useMemo(() => getLocalityHeat(productId, horizon, LOCALITIES), [productId, horizon])
  const [minH, maxH] = [Math.min(...heat.map((h) => h.demand)), Math.max(...heat.map((h) => h.demand))]
  const chartData = useMemo(() => forecast.points.map((p) => ({ ...p, band: p.lower !== undefined ? [p.lower, p.upper] : undefined })), [forecast])

  const TrendIcon = forecast.trendPct > 1 ? TrendingUp : forecast.trendPct < -1 ? TrendingDown : Minus
  const localityOptions = apiLocalities.length > 0 ? apiLocalities : LOCALITIES
  const stats = [
    { label: 'Expected demand', value: `${forecast.expectedDemand.toLocaleString('en-IN')} units`, sub: `next ${horizon} days` },
    { label: 'Demand trend', value: `${forecast.trendPct > 0 ? '+' : ''}${forecast.trendPct}%`, sub: 'vs. last 7 days', icon: TrendIcon, tone: forecast.trendPct > 0 ? 'text-amber' : 'text-teal' },
    {
      label: 'Confidence level',
      value: `${forecast.confidence}%`,
      sub: modelMeta?.evalMetrics
        ? `OOS MAE ${modelMeta.evalMetrics.mae} · RMSE ${modelMeta.evalMetrics.rmse}`
        : 'model calibration',
    },
    { label: 'Potential stockout', value: forecast.stockoutDate ?? 'Not in window', sub: `stock on hand ${forecast.currentStock}`, tone: forecast.stockoutDate ? 'text-coral' : 'text-teal' },
    { label: 'Inventory requirement', value: `${forecast.inventoryRequirement.toLocaleString('en-IN')} units`, sub: 'incl. 15% safety buffer' },
  ]

  return (
    <section id="forecasting" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-5 md:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="Demand forecasting"
            title="See demand before it arrives — street by street."
            description="Hyperlocal forecasts for Ahmedabad localities, with historical demand, predicted demand and the confidence band around every prediction."
          />
          <IllustrativeBadge>
            {liveForecast
              ? modelMeta?.model === 'xgboost'
                ? 'Live ML · XGBoost'
                : modelMeta?.model === 'ridge_baseline'
                  ? 'Live ML · Ridge baseline'
                  : 'Demo estimate · low history'
              : 'Illustrative forecast · not a live model'}
          </IllustrativeBadge>
        </div>
        {modelMeta?.notes && (
          <p className="rounded-md border border-amber/30 bg-amber/10 px-3 py-2 text-xs text-amber">{modelMeta.notes}</p>
        )}

        <div className="flex flex-col gap-3 rounded-lg border border-border bg-card/60 p-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-col gap-3 sm:flex-row">
            <Select value={locality} onValueChange={(v) => v && setLocality(v)}>
              <SelectTrigger className="w-full sm:w-48" aria-label="Locality">
                <MapPin className="size-4 text-cyan" aria-hidden="true" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {localityOptions.map((l) => (
                  <SelectItem key={l} value={l}>
                    {l}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {apiProducts.length > 0 ? (
              <Select value={String(selectedApiProductId ?? apiProducts[0].id)} onValueChange={(v) => v && setSelectedApiProductId(Number(v))}>
                <SelectTrigger className="w-full sm:w-60" aria-label="Product">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {apiProducts.map((p) => (
                    <SelectItem key={p.id} value={String(p.id)}>
                      {p.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            ) : (
              <Select value={productId} onValueChange={(v) => v && setProductId(v)}>
                <SelectTrigger className="w-full sm:w-60" aria-label="Product">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PRODUCTS.map((p) => (
                    <SelectItem key={p.id} value={p.id}>
                      {p.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
          <div className="flex gap-1 rounded-md border border-border p-1" role="group" aria-label="Forecast horizon">
            {HORIZONS.map((h) => (
              <button
                key={h}
                type="button"
                onClick={() => setHorizon(h)}
                aria-pressed={horizon === h}
                className={cn('rounded px-4 py-1.5 font-heading text-sm', horizon === h ? 'bg-teal text-primary-foreground' : 'text-muted-foreground hover:text-foreground')}
              >
                {h}-day
              </button>
            ))}
          </div>
        </div>

        <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-border bg-border md:grid-cols-5">
          {stats.map((s) => (
            <div key={s.label} className="flex flex-col gap-1 bg-background p-4">
              <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">{s.label}</dt>
              <dd className={cn('flex items-center gap-1.5 font-heading text-xl font-semibold text-foreground tabular', s.tone)}>
                {s.icon && <s.icon className="size-4" aria-hidden="true" />}
                {s.value}
              </dd>
              <span className="text-xs text-muted-foreground">{s.sub}</span>
            </div>
          ))}
        </dl>

        <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
          <div className="relative h-[380px] overflow-hidden rounded-lg border border-border bg-surface/40 md:h-[440px]">
            <div className="grid-bg absolute inset-0 opacity-50" aria-hidden="true" />
            <SceneFrame label={`3D forecast graph for ${forecast.product} in ${locality}`} className="size-full" fallback={<StaticSceneFallback title="The 3D forecast graph" />}>
              {(active) => <ForecastScene points={forecast.points} active={active} reduced={reduce} />}
            </SceneFrame>
            <span className="absolute top-4 left-4 font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">
              {forecast.product} · {locality} · drag to tilt
            </span>
          </div>

          <div className="flex flex-col gap-5">
            <div className="rounded-lg border border-border bg-card/60 p-5">
              <h3 className="mb-4 font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">
                Locality demand heatmap · {horizon}-day {liveForecast ? '(cluster benchmark)' : ''}
              </h3>
              <ul className="grid grid-cols-2 gap-2">
                {heat.map((h) => {
                  const t = (h.demand - minH) / Math.max(1, maxH - minH)
                  const color = heatColor(t)
                  return (
                    <li key={h.locality}>
                      <button
                        type="button"
                        onClick={() => setLocality(h.locality)}
                        aria-pressed={locality === h.locality}
                        className={cn('flex w-full items-center justify-between gap-2 rounded-md border px-3 py-2.5 text-left transition-all', locality === h.locality ? 'border-cyan' : 'border-transparent hover:border-border')}
                        style={{ backgroundColor: `${color.replace('rgb', 'rgba').replace(')', ',0.16)')}` }}
                      >
                        <span className="text-sm text-foreground">{h.locality}</span>
                        <span className="font-heading text-xs tabular" style={{ color }}>
                          {h.demand.toLocaleString('en-IN')}
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>
            </div>
            <div className="rounded-lg border border-border bg-card/60 p-5">
              <h3 className="mb-4 font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">External intelligence</h3>
              <ul className="grid grid-cols-2 gap-3">
                {forecast.drivers.map((d) => {
                  const Icon = DRIVER_ICONS[d.label as keyof typeof DRIVER_ICONS] ?? CalendarDays
                  return (
                    <li key={d.label} className="flex items-start gap-2.5">
                      <Icon className={cn('mt-0.5 size-4 shrink-0', d.impact === 'up' ? 'text-amber' : 'text-ice')} aria-hidden="true" />
                      <div className="flex flex-col">
                        <span className="text-sm text-foreground">{d.label}</span>
                        <span className="text-xs leading-relaxed text-muted-foreground">{d.detail}</span>
                      </div>
                    </li>
                  )
                })}
              </ul>
            </div>
          </div>
        </div>

        <div className="rounded-lg border border-border bg-card/60 p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-muted-foreground">Historical vs. predicted demand (units / day)</h3>
            <div className="flex items-center gap-4 text-xs text-muted-foreground">
              <span className="flex items-center gap-1.5"><span className="h-0.5 w-4 bg-ice" />Historical</span>
              <span className="flex items-center gap-1.5"><span className="h-0.5 w-4 bg-cyan" />Predicted</span>
              <span className="flex items-center gap-1.5"><span className="h-2 w-4 rounded-sm bg-cyan/20" />Confidence</span>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={200}>
              <ComposedChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: -16 }}>
                <CartesianGrid stroke="#1e2e45" vertical={false} />
                <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 11 }} tickLine={false} axisLine={false} interval="preserveStartEnd" minTickGap={28} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ background: '#121b2c', border: '1px solid #233149', borderRadius: 6, fontSize: 12 }}
                  labelStyle={{ color: '#F4F6F8' }}
                  formatter={(v, name) => (Array.isArray(v) ? [`${v[0]} – ${v[1]}`, 'Confidence'] : [v, name])}
                />
                <Area dataKey="band" stroke="none" fill="#42E8DC" fillOpacity={0.15} isAnimationActive={!reduce} animationDuration={700} />
                <Line dataKey="historical" name="Historical" stroke="#78B6E5" strokeWidth={2} dot={false} isAnimationActive={!reduce} animationDuration={700} />
                <Line dataKey="predicted" name="Predicted" stroke="#42E8DC" strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={!reduce} animationDuration={700} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </section>
  )
}

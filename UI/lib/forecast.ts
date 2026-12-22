import { PRODUCTS } from './data'
import type { ForecastPoint, ForecastResult } from './types'

// Deterministic illustrative forecast. Replace with a call to the FastAPI forecasting
// service (e.g. GET /forecast?locality=&product=&horizon=) once it is available.

function hash(input: string) {
  let h = 2166136261
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h >>> 0
}

function rng(seed: number) {
  let s = seed || 1
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296
    return s / 4294967296
  }
}

const HISTORY_DAYS = 28
const START = new Date('2026-12-10T00:00:00')

function dayLabel(offset: number) {
  const d = new Date(START)
  d.setDate(d.getDate() + offset)
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' })
}

export function getForecast(locality: string, productId: string, horizon: number): ForecastResult {
  const product = PRODUCTS.find((p) => p.id === productId) ?? PRODUCTS[0]
  const rand = rng(hash(`${locality}:${product.id}`))
  const base = 60 + Math.floor(rand() * 90)
  const growth = (rand() - 0.3) * 0.022
  const weekly = 0.12 + rand() * 0.1
  const festivalBoost = product.id === 'bev-500' || product.id === 'bis-200' ? 0.18 : 0.08

  const points: ForecastPoint[] = []
  for (let i = -HISTORY_DAYS; i < 0; i++) {
    const t = i + HISTORY_DAYS
    const v = base * (1 + growth * t) * (1 + weekly * Math.sin((t / 7) * Math.PI * 2)) * (0.9 + rand() * 0.2)
    points.push({ day: i, label: dayLabel(i), historical: Math.round(v) })
  }
  const last = points[points.length - 1].historical ?? base
  let total = 0
  for (let i = 0; i < horizon; i++) {
    const t = i + HISTORY_DAYS
    const festival = i > horizon * 0.45 && i < horizon * 0.7 ? festivalBoost : 0
    const v = base * (1 + growth * t) * (1 + weekly * Math.sin((t / 7) * Math.PI * 2)) * (1 + festival)
    const spread = 0.06 + (i / Math.max(horizon, 1)) * 0.16
    const predicted = Math.round(i === 0 ? (v + last) / 2 : v)
    total += predicted
    points.push({
      day: i,
      label: dayLabel(i),
      predicted,
      lower: Math.round(predicted * (1 - spread)),
      upper: Math.round(predicted * (1 + spread)),
    })
  }
  // bridge so the predicted line starts where history ends
  points[HISTORY_DAYS - 1].predicted = last
  points[HISTORY_DAYS - 1].lower = last
  points[HISTORY_DAYS - 1].upper = last

  const histAvg = points.slice(HISTORY_DAYS - 7, HISTORY_DAYS).reduce((s, p) => s + (p.historical ?? 0), 0) / 7
  const predAvg = total / horizon
  const trendPct = Math.round(((predAvg - histAvg) / histAvg) * 1000) / 10
  const currentStock = Math.round(base * (3 + rand() * 9))
  let cumulative = 0
  let stockoutDate: string | null = null
  for (const p of points.slice(HISTORY_DAYS)) {
    cumulative += p.predicted ?? 0
    if (cumulative > currentStock) {
      stockoutDate = p.label
      break
    }
  }
  const confidence = Math.round((0.92 - horizon * 0.006 - rand() * 0.05) * 100)

  return {
    source: 'illustrative',
    locality,
    product: product.name,
    horizon,
    points,
    expectedDemand: total,
    trendPct,
    confidence,
    stockoutDate,
    inventoryRequirement: Math.max(0, Math.round(total * 1.1 - currentStock)),
    currentStock,
    drivers: [
      { label: 'Weather', detail: product.id === 'bev-500' ? 'Heatwave 41–43°C expected' : 'Dry, seasonal norm', impact: product.id === 'bev-500' ? 'up' : 'neutral' },
      { label: 'Festivals', detail: 'Uttarayan (14 Jan) in window', impact: 'up' },
      { label: 'Seasonality', detail: 'Winter wedding season', impact: festivalBoost > 0.1 ? 'up' : 'neutral' },
      { label: 'Local events', detail: `${locality} market fair, weekend`, impact: rand() > 0.5 ? 'up' : 'neutral' },
    ],
  }
}

export function getLocalityHeat(productId: string, horizon: number, localities: readonly string[]) {
  return localities.map((l) => {
    const f = getForecast(l, productId, horizon)
    return { locality: l, demand: f.expectedDemand, trend: f.trendPct }
  })
}

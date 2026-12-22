'use client'

import dynamic from 'next/dynamic'
import { useEffect, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Map, Network, X } from 'lucide-react'
import { toast } from 'sonner'
import { SceneFrame } from '@/components/shared/scene-frame'
import { IllustrativeBadge, SectionHeading, StaticSceneFallback } from '@/components/shared/section'
import { TransferCard } from '@/components/shared/transfer-card'
import { transfersApi, type ApiTransfer } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { PRIMARY_TRANSFER, ROLE_COLORS } from '@/lib/data'
import type { NetworkNode, TransferRecommendation, TransferStatus } from '@/lib/types'
import { cn } from '@/lib/utils'

const NetworkScene = dynamic(() => import('@/components/three/network-scene'), { ssr: false })

const LEGEND = [
  { label: 'Manufacturer', color: ROLE_COLORS.manufacturer },
  { label: 'Super-stockist', color: ROLE_COLORS['super-stockist'] },
  { label: 'Distributor', color: ROLE_COLORS.distributor },
  { label: 'Wholesaler / Retailer', color: ROLE_COLORS.retailer },
  { label: 'Excess (A)', color: '#F5A623' },
  { label: 'Shortage (B)', color: '#EF6868' },
]

const ROLE_LABEL: Record<string, string> = {
  manufacturer: 'Manufacturer',
  'super-stockist': 'Super-stockist',
  distributor: 'Distributor',
  wholesaler: 'Wholesaler',
  retailer: 'Retailer',
}

function mapApiTransfer(t: ApiTransfer): TransferRecommendation {
  const mappedStatus: TransferStatus =
    t.status === 'approved' || t.status === 'completed'
      ? 'approved'
      : t.status === 'rejected'
        ? 'rejected'
        : 'awaiting'
  return {
    id: t.transfer_code,
    product: t.product_name,
    sourceId: 'dist-a',
    source: t.source_distributor_name,
    destinationId: 'dist-b',
    destination: t.destination_distributor_name,
    availableExcess: t.source_available_excess,
    required: t.destination_shortage,
    transferQty: t.suggested_quantity,
    distanceKm: t.distance_km,
    transportCost: t.estimated_transport_cost,
    etaHours: t.eta_hours,
    reserveAfterTransfer: t.source_stock_after,
    reserveCoverDays: t.source_reserve_cover_days,
    reservePolicyDays: t.reserve_policy_days,
    purchaseAvoided: t.estimated_purchase_avoided,
    status: mappedStatus,
    source_type: 'live',
  }
}

export function NetworkSection() {
  const { user } = useAuth()
  const reduce = useReducedMotion() ?? false
  const [view, setView] = useState<'india' | 'cluster'>('cluster')
  const [node, setNode] = useState<NetworkNode | null>(null)
  const [status, setStatus] = useState<TransferStatus>('awaiting')
  const [liveApiTransfer, setLiveApiTransfer] = useState<ApiTransfer | null>(null)

  useEffect(() => {
    if (!user) {
      setLiveApiTransfer(null)
      setStatus('awaiting')
      return
    }
    transfersApi
      .list()
      .then((list) => {
        const bev = list.find((t) => t.sku === 'BEV-500-CL') ?? list[0]
        if (!bev) return
        setLiveApiTransfer(bev)
        setStatus(
          bev.status === 'approved' || bev.status === 'completed'
            ? 'approved'
            : bev.status === 'rejected'
              ? 'rejected'
              : 'awaiting',
        )
      })
      .catch(() => {})
  }, [user])

  const activeTransfer = liveApiTransfer ? mapApiTransfer(liveApiTransfer) : PRIMARY_TRANSFER

  const handleStatusChange = async (next: TransferStatus, reason?: string) => {
    if (!liveApiTransfer) {
      setStatus(next)
      return
    }
    if (next === 'awaiting') {
      setStatus(next)
      return
    }
    try {
      const updated =
        next === 'approved'
          ? await transfersApi.approve(liveApiTransfer.id, reason)
          : await transfersApi.reject(liveApiTransfer.id, reason)
      setLiveApiTransfer(updated)
      setStatus(next)
      toast.success(`Transfer ${updated.transfer_code} ${updated.status}`)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Unable to update transfer')
    }
  }

  return (
    <section id="network" className="relative py-24 md:py-32">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-5 md:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="Network exchange · the StockPulse difference"
            title={
              <>
                Move existing stock <span className="text-cyan">before buying more.</span>
              </>
            }
            description="Distributor A holds 300 excess units. Distributor B is 200 short. Ordinary software raises a purchase order — StockPulse finds the transfer, validates the reserve, and waits for your approval."
          />
          <IllustrativeBadge>{liveApiTransfer ? 'Live OR-Tools network' : 'Ahmedabad demo cluster'}</IllustrativeBadge>
        </div>

        <div className="grid gap-5 lg:grid-cols-[1fr_380px]">
          <div className="relative h-[520px] overflow-hidden rounded-lg border border-border md:h-[620px]">
            <SceneFrame
              label="3D supply chain network with distributor transfer route"
              className="size-full"
              fallback={<StaticSceneFallback title="The network map" />}
            >
              {(active) => (
                <NetworkScene active={active} reduced={reduce} view={view} selectedId={node?.id ?? null} onSelect={setNode} transferState={status} />
              )}
            </SceneFrame>

            <div className="glass absolute top-4 left-4 flex gap-1 rounded-lg p-1" role="group" aria-label="Map scale">
              <button
                type="button"
                onClick={() => setView('india')}
                aria-pressed={view === 'india'}
                className={cn('flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm', view === 'india' ? 'bg-muted text-foreground' : 'text-muted-foreground hover:text-foreground')}
              >
                <Map className="size-4" aria-hidden="true" /> India
              </button>
              <button
                type="button"
                onClick={() => setView('cluster')}
                aria-pressed={view === 'cluster'}
                className={cn('flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm', view === 'cluster' ? 'bg-muted text-foreground' : 'text-muted-foreground hover:text-foreground')}
              >
                <Network className="size-4" aria-hidden="true" /> Ahmedabad
              </button>
            </div>

            <ul className="glass absolute bottom-4 left-4 hidden grid-cols-2 gap-x-4 gap-y-1.5 rounded-lg p-3 sm:grid">
              {LEGEND.map((l) => (
                <li key={l.label} className="flex items-center gap-2 text-[11px] text-foreground/80">
                  <span className="size-2 rounded-full" style={{ backgroundColor: l.color }} aria-hidden="true" />
                  {l.label}
                </li>
              ))}
            </ul>

            <AnimatePresence>
              {node && (
                <motion.div
                  initial={{ opacity: 0, y: -8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  className="glass absolute top-4 right-4 w-64 rounded-lg p-4"
                  aria-live="polite"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[10px] uppercase tracking-wider text-muted-foreground">{ROLE_LABEL[node.role]} · {node.locality}</span>
                      <p className="text-sm font-semibold text-foreground">{node.name}</p>
                    </div>
                    <button type="button" onClick={() => setNode(null)} className="rounded p-1 text-muted-foreground hover:text-foreground" aria-label="Close node details">
                      <X className="size-4" />
                    </button>
                  </div>
                  {node.stockNote && <p className="mt-2 text-xs leading-relaxed text-foreground/80">{node.stockNote}</p>}
                </motion.div>
              )}
            </AnimatePresence>
            {view === 'india' && (
              <p className="glass absolute right-4 bottom-4 max-w-56 rounded-md px-3 py-2 text-xs leading-relaxed text-muted-foreground">
                National inbound flows into the Ahmedabad demo hub. Switch to <span className="text-cyan">Ahmedabad</span> to see the distributor exchange.
              </p>
            )}
          </div>

          <TransferCard transfer={activeTransfer} status={status} onStatusChange={handleStatusChange} />
        </div>
      </div>
    </section>
  )
}

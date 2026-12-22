'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  CheckCircle2,
  ClipboardList,
  Edit3,
  Eye,
  Loader2,
  PackageCheck,
  Plus,
  Search,
  Send,
  XCircle,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  productsApi,
  purchaseOrdersApi,
  warehousesApi,
  type ApiProduct,
  type ApiPurchaseOrder,
  type ApiWarehouse,
  type PurchaseOrderStatus,
} from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatINR } from '@/lib/data'
import { cn } from '@/lib/utils'

const BADGE_STYLE: Record<PurchaseOrderStatus, string> = {
  draft: 'border-border bg-muted/60 text-muted-foreground',
  submitted: 'border-amber/40 bg-amber/10 text-amber',
  approved: 'border-cyan/40 bg-cyan/10 text-cyan',
  received: 'border-teal/40 bg-teal/15 text-teal',
  cancelled: 'border-coral/40 bg-coral/10 text-coral',
}

const STATUS_FILTERS: readonly ('all' | PurchaseOrderStatus)[] = [
  'all',
  'draft',
  'submitted',
  'approved',
  'received',
  'cancelled',
]

function formatTimestamp(ts: string | null): string {
  if (!ts) return '—'
  const d = new Date(ts)
  if (Number.isNaN(d.getTime())) return ts
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function PurchaseOrdersManager({
  location,
  query,
  onDataChanged,
}: {
  location: string
  query: string
  onDataChanged?: () => void
}) {
  const { user } = useAuth()
  const [orders, setOrders] = useState<ApiPurchaseOrder[]>([])
  const [warehouses, setWarehouses] = useState<ApiWarehouse[]>([])
  const [products, setProducts] = useState<ApiProduct[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  // Filters
  const [statusFilter, setStatusFilter] = useState<'all' | PurchaseOrderStatus>('all')
  const [localSearch, setLocalSearch] = useState('')

  // Create form state
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [creating, setCreating] = useState(false)
  const [warehouseId, setWarehouseId] = useState('')
  const [productId, setProductId] = useState('')
  const [quantity, setQuantity] = useState('50')
  const [unitCost, setUnitCost] = useState('')
  const [supplierName, setSupplierName] = useState('')
  const [supplierReference, setSupplierReference] = useState('')
  const [notes, setNotes] = useState('')

  // Edit draft dialog state
  const [editTarget, setEditTarget] = useState<ApiPurchaseOrder | null>(null)
  const [editQuantity, setEditQuantity] = useState('')
  const [editUnitCost, setEditUnitCost] = useState('')
  const [editSupplierName, setEditSupplierName] = useState('')
  const [editSupplierRef, setEditSupplierRef] = useState('')
  const [editNotes, setEditNotes] = useState('')
  const [savingEdit, setSavingEdit] = useState(false)

  // Receive confirmation dialog state
  const [receiveTarget, setReceiveTarget] = useState<ApiPurchaseOrder | null>(null)
  const [receiveBatch, setReceiveBatch] = useState('')
  const [receiveNotes, setReceiveNotes] = useState('')
  const [receiving, setReceiving] = useState(false)

  // Cancel confirmation dialog state
  const [cancelTarget, setCancelTarget] = useState<ApiPurchaseOrder | null>(null)
  const [cancelReason, setCancelReason] = useState('')
  const [cancelling, setCancelling] = useState(false)

  // Details dialog state
  const [detailOrder, setDetailOrder] = useState<ApiPurchaseOrder | null>(null)
  const [loadingDetail, setLoadingDetail] = useState(false)

  const isWarehouseManager = user?.role === 'warehouse_manager'
  const assignedWarehouseId = user?.assigned_warehouse_id ?? null
  const canApprove = user?.role === 'admin' || user?.role === 'distributor'
  const canCreateOrOperate =
    user?.role === 'admin' ||
    user?.role === 'distributor' ||
    (isWarehouseManager && assignedWarehouseId !== null)

  const loadAll = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const [poList, whList, prodList] = await Promise.all([
        purchaseOrdersApi.list(),
        warehousesApi.list(),
        productsApi.list(),
      ])
      setOrders(poList)
      setWarehouses(whList)
      setProducts(prodList)

      if (isWarehouseManager && assignedWarehouseId !== null) {
        setWarehouseId(String(assignedWarehouseId))
      } else if (whList.length > 0) {
        setWarehouseId((prev) =>
          prev && whList.some((w) => String(w.id) === prev) ? prev : String(whList[0].id),
        )
      }
      if (prodList.length > 0) {
        const first = prodList[0]
        setProductId((prev) =>
          prev && prodList.some((p) => String(p.id) === prev) ? prev : String(first.id),
        )
        setUnitCost((costPrev) => (costPrev === '' ? String(first.cost_price) : costPrev))
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to load purchase orders'
      setLoadError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }, [assignedWarehouseId, isWarehouseManager])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const handleProductSelect = (nextProdId: string) => {
    setProductId(nextProdId)
    const prod = products.find((p) => String(p.id) === nextProdId)
    if (prod) {
      setUnitCost(String(prod.cost_price))
    }
  }

  const parsedCreateQty = Number(quantity)
  const parsedCreateUnitCost = Number(unitCost)
  const createTotalCost =
    Number.isFinite(parsedCreateQty) &&
    parsedCreateQty > 0 &&
    Number.isFinite(parsedCreateUnitCost) &&
    parsedCreateUnitCost >= 0
      ? Math.round(parsedCreateQty * parsedCreateUnitCost * 100) / 100
      : 0

  const parsedEditQty = Number(editQuantity)
  const parsedEditUnitCost = Number(editUnitCost)
  const editTotalCost =
    Number.isFinite(parsedEditQty) &&
    parsedEditQty > 0 &&
    Number.isFinite(parsedEditUnitCost) &&
    parsedEditUnitCost >= 0
      ? Math.round(parsedEditQty * parsedEditUnitCost * 100) / 100
      : 0

  const locationOrders = useMemo(() => {
    if (location === 'all') return orders
    const targetLoc = location.trim().toLowerCase()
    return orders.filter((po) => po.locality.trim().toLowerCase() === targetLoc)
  }, [location, orders])

  const statusCounts = useMemo(() => {
    const counts: Record<'all' | PurchaseOrderStatus, number> = {
      all: locationOrders.length,
      draft: 0,
      submitted: 0,
      approved: 0,
      received: 0,
      cancelled: 0,
    }
    for (const po of locationOrders) {
      counts[po.status] += 1
    }
    return counts
  }, [locationOrders])

  const kpis = useMemo(() => {
    const pendingApproval = locationOrders.filter(
      (po) => po.status === 'draft' || po.status === 'submitted',
    )
    const awaitingReceipt = locationOrders.filter((po) => po.status === 'approved')
    const received = locationOrders.filter((po) => po.status === 'received')
    return {
      totalCount: locationOrders.length,
      totalValue: locationOrders.reduce((acc, po) => acc + po.total_cost, 0),
      pendingCount: pendingApproval.length,
      submittedCount: statusCounts.submitted,
      awaitingCount: awaitingReceipt.length,
      awaitingValue: awaitingReceipt.reduce((acc, po) => acc + po.total_cost, 0),
      receivedCount: received.length,
      receivedValue: received.reduce((acc, po) => acc + po.total_cost, 0),
    }
  }, [locationOrders, statusCounts.submitted])

  const effectiveSearch = (localSearch || query).trim().toLowerCase()

  const filteredOrders = useMemo(() => {
    return locationOrders.filter((po) => {
      if (statusFilter !== 'all' && po.status !== statusFilter) return false
      if (!effectiveSearch) return true
      const haystack = [
        po.po_code,
        po.sku,
        po.product_name,
        po.warehouse_name,
        po.locality,
        po.supplier_name ?? '',
        po.supplier_reference ?? '',
      ]
        .join(' ')
        .toLowerCase()
      return haystack.includes(effectiveSearch)
    })
  }, [effectiveSearch, locationOrders, statusFilter])

  const canModifyWarehousePo = (po: ApiPurchaseOrder) =>
    !isWarehouseManager || (assignedWarehouseId !== null && po.warehouse_id === assignedWarehouseId)

  const canCancelPo = (po: ApiPurchaseOrder) => {
    if (po.status === 'received' || po.status === 'cancelled') return false
    if (!canModifyWarehousePo(po)) return false
    if (isWarehouseManager && po.status === 'approved') return false
    return true
  }

  const handleCreate = async (submitImmediately: boolean) => {
    const whId = Number(warehouseId)
    const prodId = Number(productId)
    const qty = Number(quantity)
    const cost = unitCost.trim() === '' ? undefined : Number(unitCost)

    if (!Number.isInteger(whId) || whId <= 0) {
      toast.error('Please select a valid warehouse.')
      return
    }
    if (!Number.isInteger(prodId) || prodId <= 0) {
      toast.error('Please select a valid product.')
      return
    }
    if (!Number.isInteger(qty) || qty <= 0) {
      toast.error('Quantity must be a positive integer.')
      return
    }
    if (cost !== undefined && (!Number.isFinite(cost) || cost < 0)) {
      toast.error('Unit cost must be zero or positive.')
      return
    }

    setCreating(true)
    try {
      const created = await purchaseOrdersApi.create({
        warehouse_id: whId,
        product_id: prodId,
        quantity: qty,
        unit_cost: cost,
        supplier_name: supplierName.trim() || null,
        supplier_reference: supplierReference.trim() || null,
        notes: notes.trim() || null,
        submit_immediately: submitImmediately,
      })
      toast.success(
        submitImmediately
          ? `Purchase order ${created.po_code} submitted for approval`
          : `Saved draft ${created.po_code}`,
      )
      setQuantity('50')
      setSupplierName('')
      setSupplierReference('')
      setNotes('')
      setShowCreateForm(false)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to create purchase order')
    } finally {
      setCreating(false)
    }
  }

  const openEditDialog = (po: ApiPurchaseOrder) => {
    setEditTarget(po)
    setEditQuantity(String(po.quantity))
    setEditUnitCost(String(po.unit_cost))
    setEditSupplierName(po.supplier_name ?? '')
    setEditSupplierRef(po.supplier_reference ?? '')
    setEditNotes(po.notes ?? '')
  }

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editTarget) return
    const qty = Number(editQuantity)
    const cost = Number(editUnitCost)
    if (!Number.isInteger(qty) || qty <= 0) {
      toast.error('Quantity must be a positive integer.')
      return
    }
    if (!Number.isFinite(cost) || cost < 0) {
      toast.error('Unit cost must be zero or positive.')
      return
    }

    setSavingEdit(true)
    try {
      const updated = await purchaseOrdersApi.update(editTarget.id, {
        quantity: qty,
        unit_cost: cost,
        supplier_name: editSupplierName.trim() || null,
        supplier_reference: editSupplierRef.trim() || null,
        notes: editNotes.trim() || null,
      })
      toast.success(`Updated draft ${updated.po_code}`)
      setEditTarget(null)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not update draft')
    } finally {
      setSavingEdit(false)
    }
  }

  const handleSubmitOrder = async (po: ApiPurchaseOrder) => {
    setBusyId(po.id)
    try {
      const updated = await purchaseOrdersApi.submit(po.id)
      toast.success(`Purchase order ${updated.po_code} submitted for approval`)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to submit purchase order')
    } finally {
      setBusyId(null)
    }
  }

  const handleApproveOrder = async (po: ApiPurchaseOrder) => {
    setBusyId(po.id)
    try {
      const updated = await purchaseOrdersApi.approve(po.id)
      toast.success(`Purchase order ${updated.po_code} approved`)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to approve purchase order')
    } finally {
      setBusyId(null)
    }
  }

  const handleConfirmReceive = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!receiveTarget) return
    setReceiving(true)
    try {
      const updated = await purchaseOrdersApi.receive(receiveTarget.id, {
        batch_number: receiveBatch.trim() || null,
        notes: receiveNotes.trim() || null,
      })
      toast.success(
        `Received ${updated.quantity} units for ${updated.po_code} into ${updated.warehouse_name}`,
      )
      setReceiveTarget(null)
      setReceiveBatch('')
      setReceiveNotes('')
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to receive purchase order')
    } finally {
      setReceiving(false)
    }
  }

  const handleConfirmCancel = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!cancelTarget) return
    setCancelling(true)
    try {
      const updated = await purchaseOrdersApi.cancel(
        cancelTarget.id,
        cancelReason.trim() || undefined,
      )
      toast.success(`Purchase order ${updated.po_code} cancelled`)
      setCancelTarget(null)
      setCancelReason('')
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to cancel purchase order')
    } finally {
      setCancelling(false)
    }
  }

  const handleOpenDetails = async (po: ApiPurchaseOrder) => {
    setDetailOrder(po)
    setLoadingDetail(true)
    try {
      const fresh = await purchaseOrdersApi.get(po.id)
      setDetailOrder(fresh)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not refresh PO details')
    } finally {
      setLoadingDetail(false)
    }
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Overview KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="glass flex flex-col gap-1 rounded-lg p-4">
          <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
            Total Purchase Orders
          </span>
          <span className="font-heading text-2xl font-semibold text-foreground tabular">
            {kpis.totalCount}
          </span>
          <span className="text-xs text-muted-foreground tabular">
            Order volume {formatINR(kpis.totalValue)}
          </span>
        </div>

        <div className="glass flex flex-col gap-1 rounded-lg p-4">
          <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-amber">
            Pending Approval
          </span>
          <span className="font-heading text-2xl font-semibold text-foreground tabular">
            {kpis.pendingCount}
          </span>
          <span className="text-xs text-muted-foreground tabular">
            {kpis.submittedCount} submitted · {statusCounts.draft} drafts
          </span>
        </div>

        <div className="glass flex flex-col gap-1 rounded-lg p-4">
          <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-cyan">
            Awaiting Receipt
          </span>
          <span className="font-heading text-2xl font-semibold text-foreground tabular">
            {kpis.awaitingCount}
          </span>
          <span className="text-xs text-muted-foreground tabular">
            Approved value {formatINR(kpis.awaitingValue)}
          </span>
        </div>

        <div className="glass flex flex-col gap-1 rounded-lg p-4">
          <span className="font-heading text-[10px] uppercase tracking-[0.18em] text-teal">
            Received
          </span>
          <span className="font-heading text-2xl font-semibold text-foreground tabular">
            {kpis.receivedCount}
          </span>
          <span className="text-xs text-muted-foreground tabular">
            Stocked value {formatINR(kpis.receivedValue)}
          </span>
        </div>
      </div>

      {/* Toolbar & Status Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card/60 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <label className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={localSearch}
              onChange={(e) => setLocalSearch(e.target.value)}
              placeholder="Filter PO code, SKU, supplier…"
              className="rounded-md border border-border bg-background/70 py-1.5 pl-8 pr-3 text-xs text-foreground placeholder:text-muted-foreground focus:border-teal focus:outline-none"
            />
          </label>
          <div className="flex flex-wrap gap-1">
            {STATUS_FILTERS.map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={cn(
                  'rounded-md border px-2.5 py-1 text-xs capitalize transition-colors',
                  statusFilter === st
                    ? 'border-teal/60 bg-teal/15 text-foreground'
                    : 'border-border text-muted-foreground hover:text-foreground',
                )}
              >
                {st} ({statusCounts[st]})
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2">
          {canCreateOrOperate && (
            <button
              type="button"
              onClick={() => setShowCreateForm((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-md bg-teal px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-cyan"
            >
              <Plus className="size-3.5" />
              {showCreateForm ? 'Close Form' : 'New Purchase Order'}
            </button>
          )}
        </div>
      </div>

      {/* Unassigned Warehouse Manager Notice */}
      {isWarehouseManager && assignedWarehouseId === null && (
        <div className="rounded-lg border border-coral/40 bg-coral/10 p-4 text-xs text-coral">
          Your warehouse manager account has no assigned warehouse. Contact an administrator or
          distributor owner to assign a warehouse before managing purchase orders.
        </div>
      )}

      {/* Create Purchase Order Form */}
      {showCreateForm && canCreateOrOperate && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void handleCreate(false)
          }}
          className="flex flex-col gap-4 rounded-lg border border-teal/35 bg-card/70 p-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-heading text-sm font-semibold text-foreground">
                Create Purchase Order
              </h2>
              <p className="text-xs text-muted-foreground">
                Draft orders stay editable before submission. Stock updates only after distributor/admin
                approval and physical warehouse receipt.
              </p>
            </div>
            <div className="rounded-md border border-border bg-background/70 px-3 py-1.5 text-xs tabular">
              <span className="text-muted-foreground">Estimated Total: </span>
              <span className="font-heading font-semibold text-teal">
                {formatINR(createTotalCost)}
              </span>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Warehouse
              </span>
              <select
                required
                value={warehouseId}
                disabled={isWarehouseManager && assignedWarehouseId !== null}
                onChange={(e) => setWarehouseId(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground disabled:opacity-70"
              >
                {warehouses.length === 0 && <option value="">No active warehouses</option>}
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name} ({w.locality})
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Product
              </span>
              <select
                required
                value={productId}
                onChange={(e) => handleProductSelect(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              >
                {products.length === 0 && <option value="">No active products</option>}
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} · {p.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Quantity (units)
              </span>
              <input
                type="number"
                min={1}
                max={1000000}
                required
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground tabular"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Unit Cost (₹)
              </span>
              <input
                type="number"
                step="0.01"
                min={0}
                required
                value={unitCost}
                onChange={(e) => setUnitCost(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground tabular"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Supplier Name (optional)
              </span>
              <input
                type="text"
                maxLength={160}
                placeholder="e.g. Gujarat FMCG Wholesale"
                value={supplierName}
                onChange={(e) => setSupplierName(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Supplier Reference (optional)
              </span>
              <input
                type="text"
                maxLength={100}
                placeholder="e.g. SUP-INV-2026-01"
                value={supplierReference}
                onChange={(e) => setSupplierReference(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs sm:col-span-2">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Notes (optional)
              </span>
              <input
                type="text"
                maxLength={400}
                placeholder="Delivery instructions or reorder reason"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="submit"
              disabled={creating || warehouses.length === 0 || products.length === 0}
              className="inline-flex items-center gap-1.5 rounded-md border border-border bg-background/70 px-4 py-2 text-xs font-medium text-foreground hover:border-teal/50 disabled:opacity-50"
            >
              {creating && <Loader2 className="size-3.5 animate-spin" />}
              Save as Draft
            </button>
            <button
              type="button"
              disabled={creating || warehouses.length === 0 || products.length === 0}
              onClick={() => void handleCreate(true)}
              className="inline-flex items-center gap-1.5 rounded-md bg-teal px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
            >
              {creating ? <Loader2 className="size-3.5 animate-spin" /> : <Send className="size-3.5" />}
              Create &amp; Submit
            </button>
          </div>
        </form>
      )}

      {/* Load Error Banner */}
      {loadError && !loading && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-coral/40 bg-coral/10 p-4 text-xs text-coral">
          <span>Unable to load purchase orders: {loadError}</span>
          <button
            type="button"
            onClick={() => void loadAll()}
            className="rounded border border-coral/50 px-3 py-1 font-medium hover:bg-coral/15"
          >
            Retry
          </button>
        </div>
      )}

      {/* Purchase Orders Table */}
      <div className="overflow-x-auto rounded-lg border border-border bg-card/60">
        {loading ? (
          <div className="flex items-center justify-center gap-2 p-8 text-xs text-muted-foreground">
            <Loader2 className="size-4 animate-spin text-teal" /> Loading purchase orders…
          </div>
        ) : filteredOrders.length === 0 ? (
          <div className="flex flex-col items-center gap-2 p-8 text-center text-sm text-muted-foreground">
            <ClipboardList className="size-5 text-cyan/70" />
            <span>
              {orders.length === 0
                ? 'No purchase orders created yet. Use "New Purchase Order" to reorder stock.'
                : 'No purchase orders match your active filter.'}
            </span>
          </div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-background/50 text-[10px] uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-4 py-3">PO Code</th>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Warehouse</th>
                <th className="px-4 py-3 text-right">Qty / Cost</th>
                <th className="px-4 py-3">Supplier</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filteredOrders.map((po) => {
                const isBusy = busyId === po.id
                const whAllowed = canModifyWarehousePo(po)
                return (
                  <tr key={po.id} className="hover:bg-muted/25">
                    <td className="px-4 py-3">
                      <div className="font-heading font-semibold text-cyan">{po.po_code}</div>
                      <div className="text-[10px] text-muted-foreground">
                        {formatTimestamp(po.created_at)}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-foreground">{po.product_name}</div>
                      <div className="font-heading text-[10px] text-muted-foreground">{po.sku}</div>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      <div className="text-foreground">{po.warehouse_name}</div>
                      <div className="text-[10px]">{po.locality}</div>
                    </td>
                    <td className="px-4 py-3 text-right tabular">
                      <div className="font-heading font-semibold text-foreground">
                        {po.quantity.toLocaleString('en-IN')} u
                      </div>
                      <div className="text-[10px] text-muted-foreground">
                        {formatINR(po.unit_cost)}/u · {formatINR(po.total_cost)}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      <div>{po.supplier_name || '—'}</div>
                      {po.supplier_reference && (
                        <div className="font-heading text-[10px] text-muted-foreground">
                          {po.supplier_reference}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={cn(
                          'inline-flex items-center rounded border px-2 py-0.5 font-heading text-[10px] uppercase',
                          BADGE_STYLE[po.status],
                        )}
                      >
                        {po.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => void handleOpenDetails(po)}
                          className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-[11px] text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                        >
                          <Eye className="size-3" /> Details
                        </button>

                        {po.status === 'draft' && whAllowed && (
                          <>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => openEditDialog(po)}
                              className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-[11px] text-foreground hover:border-teal/50 disabled:opacity-50"
                            >
                              <Edit3 className="size-3" /> Edit
                            </button>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void handleSubmitOrder(po)}
                              className="inline-flex items-center gap-1 rounded bg-teal px-2.5 py-1 text-[11px] font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
                            >
                              {isBusy ? (
                                <Loader2 className="size-3 animate-spin" />
                              ) : (
                                <Send className="size-3" />
                              )}
                              Submit
                            </button>
                          </>
                        )}

                        {po.status === 'submitted' && canApprove && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => void handleApproveOrder(po)}
                            className="inline-flex items-center gap-1 rounded bg-teal px-2.5 py-1 text-[11px] font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
                          >
                            {isBusy ? (
                              <Loader2 className="size-3 animate-spin" />
                            ) : (
                              <CheckCircle2 className="size-3" />
                            )}
                            Approve
                          </button>
                        )}

                        {po.status === 'approved' && whAllowed && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => {
                              setReceiveTarget(po)
                              setReceiveBatch('')
                              setReceiveNotes('')
                            }}
                            className="inline-flex items-center gap-1 rounded bg-cyan px-2.5 py-1 text-[11px] font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
                          >
                            <PackageCheck className="size-3" /> Receive
                          </button>
                        )}

                        {canCancelPo(po) && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => {
                              setCancelTarget(po)
                              setCancelReason('')
                            }}
                            className="inline-flex items-center gap-1 rounded border border-coral/40 px-2 py-1 text-[11px] text-coral hover:bg-coral/10 disabled:opacity-50"
                          >
                            <XCircle className="size-3" /> Cancel
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Edit Draft Dialog */}
      <Dialog open={editTarget !== null} onOpenChange={(o) => !o && !savingEdit && setEditTarget(null)}>
        <DialogContent className="glass border-border sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Edit Draft {editTarget?.po_code}</DialogTitle>
            <DialogDescription>
              {editTarget?.product_name} ({editTarget?.sku}) · {editTarget?.warehouse_name}
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSaveEdit} className="flex flex-col gap-3">
            <div className="grid grid-cols-2 gap-3">
              <label className="flex flex-col gap-1 text-xs">
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                  Quantity
                </span>
                <input
                  type="number"
                  min={1}
                  max={1000000}
                  required
                  value={editQuantity}
                  onChange={(e) => setEditQuantity(e.target.value)}
                  className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground tabular"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs">
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                  Unit Cost (₹)
                </span>
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  required
                  value={editUnitCost}
                  onChange={(e) => setEditUnitCost(e.target.value)}
                  className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground tabular"
                />
              </label>
            </div>
            <div className="rounded-md border border-border bg-background/60 px-3 py-2 text-xs tabular">
              Calculated total:{' '}
              <span className="font-heading font-semibold text-teal">{formatINR(editTotalCost)}</span>
            </div>
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Supplier Name
              </span>
              <input
                type="text"
                maxLength={160}
                value={editSupplierName}
                onChange={(e) => setEditSupplierName(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Supplier Reference
              </span>
              <input
                type="text"
                maxLength={100}
                value={editSupplierRef}
                onChange={(e) => setEditSupplierRef(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Notes
              </span>
              <input
                type="text"
                maxLength={400}
                value={editNotes}
                onChange={(e) => setEditNotes(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <DialogFooter className="mt-1 gap-2">
              <button
                type="button"
                disabled={savingEdit}
                onClick={() => setEditTarget(null)}
                className="rounded-md border border-border px-4 py-2 text-xs hover:bg-muted"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingEdit}
                className="inline-flex items-center gap-1.5 rounded-md bg-teal px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
              >
                {savingEdit && <Loader2 className="size-3.5 animate-spin" />}
                Save Draft
              </button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Receive Confirmation Dialog */}
      <Dialog
        open={receiveTarget !== null}
        onOpenChange={(o) => !o && !receiving && setReceiveTarget(null)}
      >
        <DialogContent className="glass border-border sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Confirm Stock Receipt · {receiveTarget?.po_code}</DialogTitle>
            <DialogDescription>
              Receiving {receiveTarget?.quantity.toLocaleString('en-IN')} units of{' '}
              {receiveTarget?.product_name} ({receiveTarget?.sku}) into{' '}
              {receiveTarget?.warehouse_name} ({formatINR(receiveTarget?.total_cost ?? 0)}).
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleConfirmReceive} className="flex flex-col gap-3">
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Batch Number (optional)
              </span>
              <input
                type="text"
                maxLength={64}
                placeholder="e.g. B2026-12"
                value={receiveBatch}
                onChange={(e) => setReceiveBatch(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Receiving Notes (optional)
              </span>
              <input
                type="text"
                maxLength={400}
                placeholder="e.g. GRN verified at receiving dock"
                value={receiveNotes}
                onChange={(e) => setReceiveNotes(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <DialogFooter className="mt-1 gap-2">
              <button
                type="button"
                disabled={receiving}
                onClick={() => setReceiveTarget(null)}
                className="rounded-md border border-border px-4 py-2 text-xs hover:bg-muted"
              >
                Back
              </button>
              <button
                type="submit"
                disabled={receiving}
                className="inline-flex items-center gap-1.5 rounded-md bg-teal px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
              >
                {receiving && <Loader2 className="size-3.5 animate-spin" />}
                Confirm Receive &amp; Update Stock
              </button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Cancel Confirmation Dialog */}
      <Dialog
        open={cancelTarget !== null}
        onOpenChange={(o) => !o && !cancelling && setCancelTarget(null)}
      >
        <DialogContent className="glass border-border sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Cancel Purchase Order {cancelTarget?.po_code}?</DialogTitle>
            <DialogDescription>
              This marks {cancelTarget?.quantity.toLocaleString('en-IN')} units of{' '}
              {cancelTarget?.product_name} as cancelled without modifying inventory.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleConfirmCancel} className="flex flex-col gap-3">
            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
                Cancellation Reason (optional)
              </span>
              <input
                type="text"
                maxLength={400}
                placeholder="Reason for cancelling purchase order"
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground"
              />
            </label>
            <DialogFooter className="mt-1 gap-2">
              <button
                type="button"
                disabled={cancelling}
                onClick={() => setCancelTarget(null)}
                className="rounded-md border border-border px-4 py-2 text-xs hover:bg-muted"
              >
                Keep Order
              </button>
              <button
                type="submit"
                disabled={cancelling}
                className="inline-flex items-center gap-1.5 rounded-md bg-coral px-4 py-2 text-xs font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
              >
                {cancelling && <Loader2 className="size-3.5 animate-spin" />}
                Confirm Cancellation
              </button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Purchase Order Lifecycle Details Dialog */}
      <Dialog open={detailOrder !== null} onOpenChange={(o) => !o && setDetailOrder(null)}>
        <DialogContent className="glass border-border sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <span>{detailOrder?.po_code}</span>
              {detailOrder && (
                <span
                  className={cn(
                    'rounded border px-2 py-0.5 font-heading text-[10px] uppercase',
                    BADGE_STYLE[detailOrder.status],
                  )}
                >
                  {detailOrder.status}
                </span>
              )}
              {loadingDetail && <Loader2 className="size-3.5 animate-spin text-teal" />}
            </DialogTitle>
            <DialogDescription>
              {detailOrder?.product_name} ({detailOrder?.sku}) · {detailOrder?.warehouse_name} (
              {detailOrder?.locality})
            </DialogDescription>
          </DialogHeader>

          {detailOrder && (
            <div className="flex flex-col gap-4 text-xs">
              <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-border bg-border sm:grid-cols-3">
                {[
                  ['Quantity', `${detailOrder.quantity.toLocaleString('en-IN')} units`],
                  ['Unit Cost', formatINR(detailOrder.unit_cost)],
                  ['Total Cost', formatINR(detailOrder.total_cost)],
                  ['Supplier', detailOrder.supplier_name || '—'],
                  ['Reference', detailOrder.supplier_reference || '—'],
                  ['Warehouse', detailOrder.warehouse_name],
                ].map(([label, val]) => (
                  <div key={label} className="flex flex-col gap-0.5 bg-background p-2.5">
                    <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                      {label}
                    </dt>
                    <dd className="font-heading text-foreground tabular">{val}</dd>
                  </div>
                ))}
              </dl>

              {detailOrder.notes && (
                <div className="rounded-md border border-border bg-background/60 p-3">
                  <span className="block text-[10px] uppercase tracking-wider text-muted-foreground">
                    Notes
                  </span>
                  <p className="mt-1 text-foreground/90">{detailOrder.notes}</p>
                </div>
              )}

              <div className="rounded-md border border-border bg-background/60 p-3">
                <span className="mb-2 block text-[10px] uppercase tracking-wider text-cyan">
                  Lifecycle Timestamps
                </span>
                <dl className="grid grid-cols-2 gap-2">
                  {[
                    ['Created', formatTimestamp(detailOrder.created_at)],
                    ['Submitted', formatTimestamp(detailOrder.submitted_at)],
                    ['Approved', formatTimestamp(detailOrder.approved_at)],
                    ['Received', formatTimestamp(detailOrder.received_at)],
                    ['Cancelled', formatTimestamp(detailOrder.cancelled_at)],
                    ['Last Updated', formatTimestamp(detailOrder.updated_at)],
                  ].map(([k, v]) => (
                    <div key={k} className="flex flex-col">
                      <dt className="text-[10px] text-muted-foreground">{k}</dt>
                      <dd className="font-heading text-foreground tabular">{v}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            </div>
          )}

          <DialogFooter showCloseButton />
        </DialogContent>
      </Dialog>
    </div>
  )
}

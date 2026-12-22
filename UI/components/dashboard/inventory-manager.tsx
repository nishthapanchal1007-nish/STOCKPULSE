'use client'

import { useCallback, useEffect, useState } from 'react'
import { Building2, History, Loader2, PackagePlus, Plus, Search, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import {
  inventoryApi,
  productsApi,
  warehousesApi,
  type ApiInventoryItem,
  type ApiInventoryMovement,
  type ApiProduct,
  type ApiWarehouse,
} from '@/lib/api'
import { STATUS_COLORS, STATUS_LABELS } from '@/lib/data'
import type { InventoryStatus } from '@/lib/types'
import { cn } from '@/lib/utils'

export function InventoryManager({
  location,
  query,
  onDataChanged,
}: {
  location: string
  query: string
  onDataChanged?: () => void
}) {
  const [warehouses, setWarehouses] = useState<ApiWarehouse[]>([])
  const [products, setProducts] = useState<ApiProduct[]>([])
  const [items, setItems] = useState<ApiInventoryItem[]>([])
  const [movements, setMovements] = useState<ApiInventoryMovement[]>([])
  const [loading, setLoading] = useState(true)
  const [localSearch, setLocalSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [adjustDelta, setAdjustDelta] = useState<Record<number, string>>({})

  // New Product form
  const [showProdForm, setShowProdForm] = useState(false)
  const [prodSku, setProdSku] = useState('')
  const [prodName, setProdName] = useState('')
  const [prodCat, setProdCat] = useState('Beverages')
  const [prodBrand, setProdBrand] = useState('StockPulse FMCG')
  const [prodUnitPrice, setProdUnitPrice] = useState('34')
  const [prodCostPrice, setProdCostPrice] = useState('24')
  const [prodExpiry, setProdExpiry] = useState('')
  const [initQty, setInitQty] = useState('120')
  const [initWhId, setInitWhId] = useState('')

  // New Warehouse form
  const [showWhForm, setShowWhForm] = useState(false)
  const [whName, setWhName] = useState('')
  const [whAddress, setWhAddress] = useState('')
  const [whLocality, setWhLocality] = useState('Bopal')
  const [whLat, setWhLat] = useState('23.0339')
  const [whLon, setWhLon] = useState('72.4675')
  const [whCap, setWhCap] = useState('5000')

  const effectiveSearch = (localSearch || query).trim()

  const loadAll = useCallback(async () => {
    setLoading(true)
    try {
      const [whList, prodList, invList, movList] = await Promise.all([
        warehousesApi.list(),
        productsApi.list(effectiveSearch || undefined, categoryFilter),
        inventoryApi.list({
          category: categoryFilter,
          search: effectiveSearch || undefined,
          locality: location !== 'all' ? location : undefined,
        }),
        inventoryApi.movements(15),
      ])
      setWarehouses(whList)
      setProducts(prodList)
      setItems(invList)
      setMovements(movList)
      if (whList.length > 0) setInitWhId((prev) => prev || String(whList[0].id))
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to load inventory')
    } finally {
      setLoading(false)
    }
  }, [categoryFilter, effectiveSearch, location])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const handleAdjust = async (item: ApiInventoryItem, movementType: 'inbound' | 'outbound' | 'set') => {
    const raw = adjustDelta[item.id] ?? '25'
    const qty = Number(raw)
    if (!Number.isInteger(qty) || qty < 0 || (movementType !== 'set' && qty <= 0)) {
      toast.error('Enter a valid non-negative integer quantity.')
      return
    }
    try {
      await inventoryApi.adjust(item.id, {
        movement_type: movementType,
        quantity: qty,
        notes: `Dashboard ${movementType} update`,
      })
      toast.success(`Updated ${item.sku} stock`)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Stock adjustment failed')
    }
  }

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const created = await productsApi.create({
        sku: prodSku.trim().toUpperCase(),
        name: prodName.trim(),
        category: prodCat,
        brand: prodBrand.trim() || 'StockPulse FMCG',
        unit_price: Number(prodUnitPrice),
        cost_price: Number(prodCostPrice),
        expiry_date: prodExpiry || null,
      })
      const targetWh = Number(initWhId) || warehouses[0]?.id
      if (targetWh) {
        await inventoryApi.create({
          warehouse_id: targetWh,
          product_id: created.id,
          available_quantity: Math.max(0, Number(initQty) || 0),
          min_stock_level: 80,
          max_stock_level: 400,
        })
      }
      toast.success(`Created product ${created.sku}`)
      setProdSku('')
      setProdName('')
      setShowProdForm(false)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not create product')
    }
  }

  const handleDeleteProduct = async (prodId: number, sku: string) => {
    try {
      await productsApi.remove(prodId)
      toast.success(`Archived ${sku}`)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not delete product')
    }
  }

  const handleCreateWarehouse = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const wh = await warehousesApi.create({
        name: whName.trim(),
        address: whAddress.trim(),
        locality: whLocality.trim(),
        latitude: Number(whLat),
        longitude: Number(whLon),
        capacity_units: Number(whCap) || 5000,
      })
      toast.success(`Added warehouse ${wh.name}`)
      setWhName('')
      setWhAddress('')
      setShowWhForm(false)
      await loadAll()
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not add warehouse')
    }
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-card/60 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <label className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={localSearch}
              onChange={(e) => setLocalSearch(e.target.value)}
              placeholder="Filter SKU, name, rack…"
              className="rounded-md border border-border bg-background/70 py-1.5 pl-8 pr-3 text-xs text-foreground placeholder:text-muted-foreground focus:border-teal focus:outline-none"
            />
          </label>
          <div className="flex flex-wrap gap-1">
            {(['All', 'Beverages', 'Snacks', 'Home Care', 'Staples'] as const).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategoryFilter(cat)}
                className={cn(
                  'rounded-md border px-2.5 py-1 text-xs transition-colors',
                  categoryFilter === cat ? 'border-teal/60 bg-teal/15 text-foreground' : 'border-border text-muted-foreground hover:text-foreground',
                )}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setShowWhForm((v) => !v)
              setShowProdForm(false)
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-border bg-background/70 px-3 py-1.5 text-xs text-foreground hover:border-teal/50"
          >
            <Building2 className="size-3.5 text-cyan" /> Add Warehouse
          </button>
          <button
            type="button"
            onClick={() => {
              setShowProdForm((v) => !v)
              setShowWhForm(false)
            }}
            className="inline-flex items-center gap-1.5 rounded-md bg-teal px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-cyan"
          >
            <PackagePlus className="size-3.5" /> Add Product & Stock
          </button>
        </div>
      </div>

      {/* Add Warehouse Form */}
      {showWhForm && (
        <form onSubmit={handleCreateWarehouse} className="grid gap-3 rounded-lg border border-teal/35 bg-card/70 p-4 sm:grid-cols-3">
          <input required placeholder="Warehouse name" value={whName} onChange={(e) => setWhName(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input required placeholder="Locality (e.g. Bopal)" value={whLocality} onChange={(e) => setWhLocality(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input required placeholder="Street address" value={whAddress} onChange={(e) => setWhAddress(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input type="number" step="0.0001" required placeholder="Latitude" value={whLat} onChange={(e) => setWhLat(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input type="number" step="0.0001" required placeholder="Longitude" value={whLon} onChange={(e) => setWhLon(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <div className="flex gap-2">
            <input type="number" min={10} required placeholder="Capacity" value={whCap} onChange={(e) => setWhCap(e.target.value)} className="w-full rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
            <button type="submit" className="shrink-0 rounded-md bg-teal px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan">
              Save
            </button>
          </div>
        </form>
      )}

      {/* Add Product Form */}
      {showProdForm && (
        <form onSubmit={handleCreateProduct} className="grid gap-3 rounded-lg border border-teal/35 bg-card/70 p-4 sm:grid-cols-4">
          <input required placeholder="SKU (e.g. BEV-250-LM)" value={prodSku} onChange={(e) => setProdSku(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input required placeholder="Product name" value={prodName} onChange={(e) => setProdName(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <select value={prodCat} onChange={(e) => setProdCat(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground">
            <option value="Beverages">Beverages</option>
            <option value="Snacks">Snacks</option>
            <option value="Home Care">Home Care</option>
            <option value="Staples">Staples</option>
          </select>
          <input placeholder="Brand" value={prodBrand} onChange={(e) => setProdBrand(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input type="number" step="0.01" min={0} required placeholder="Unit price (₹)" value={prodUnitPrice} onChange={(e) => setProdUnitPrice(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <input type="number" step="0.01" min={0} required placeholder="Cost price (₹)" value={prodCostPrice} onChange={(e) => setProdCostPrice(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
          <select value={initWhId} onChange={(e) => setInitWhId(e.target.value)} className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground">
            {warehouses.map((w) => (
              <option key={w.id} value={w.id}>{w.name}</option>
            ))}
          </select>
          <div className="flex gap-2">
            <input type="number" min={0} required placeholder="Initial stock" value={initQty} onChange={(e) => setInitQty(e.target.value)} className="w-full rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground" />
            <input type="date" value={prodExpiry} onChange={(e) => setProdExpiry(e.target.value)} className="rounded-md border border-border bg-background/70 px-2 py-2 text-xs text-foreground" title="Expiry date (optional)" />
            <button type="submit" className="inline-flex shrink-0 items-center gap-1 rounded-md bg-teal px-3 py-2 text-xs font-medium text-primary-foreground hover:bg-cyan">
              <Plus className="size-3.5" /> Add
            </button>
          </div>
        </form>
      )}

      {/* Warehouses summary cards */}
      {warehouses.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {warehouses.map((w) => (
            <div key={w.id} className="rounded-lg border border-border bg-card/60 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-heading text-xs font-semibold text-foreground">{w.name}</span>
                <span className="rounded bg-teal/15 px-1.5 py-0.5 font-heading text-[10px] text-cyan">{w.locality}</span>
              </div>
              <p className="mt-1 truncate text-[11px] text-muted-foreground">{w.address}</p>
              <div className="mt-2.5 flex items-center justify-between text-xs tabular">
                <span className="text-foreground">{w.total_units.toLocaleString('en-IN')} / {w.capacity_units.toLocaleString('en-IN')} u</span>
                <span className="text-muted-foreground">{w.utilization_pct}% cap</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Live Inventory Table */}
      <div className="overflow-x-auto rounded-lg border border-border bg-card/60">
        {loading ? (
          <div className="flex items-center justify-center gap-2 p-8 text-xs text-muted-foreground">
            <Loader2 className="size-4 animate-spin text-teal" /> Loading live inventory…
          </div>
        ) : items.length === 0 ? (
          <div className="p-8 text-center text-sm text-muted-foreground">No inventory items match your filter.</div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-background/50 text-[10px] uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-4 py-3">SKU / Product</th>
                <th className="px-4 py-3">Warehouse</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Available</th>
                <th className="px-4 py-3 text-right">Min / Max</th>
                <th className="px-4 py-3">Adjust Stock</th>
                <th className="px-4 py-3 text-right">Catalog</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.map((it) => {
                const stColor = STATUS_COLORS[it.status as InventoryStatus] || '#20C7B7'
                return (
                  <tr key={it.id} className="hover:bg-muted/25">
                    <td className="px-4 py-3">
                      <div className="font-medium text-foreground">{it.product_name}</div>
                      <div className="font-heading text-[10px] text-muted-foreground">{it.sku} · {it.category}</div>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      <div>{it.warehouse_name}</div>
                      <div className="text-[10px]">{it.locality} · {it.rack_code || 'Bay'}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className="inline-flex items-center gap-1.5 rounded px-2 py-0.5 font-heading text-[10px] uppercase"
                        style={{ color: stColor, backgroundColor: `${stColor}1a` }}
                      >
                        <span className="size-1.5 rounded-full" style={{ backgroundColor: stColor }} />
                        {STATUS_LABELS[it.status as InventoryStatus] || it.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-heading text-sm font-semibold text-foreground tabular">
                      {it.available_quantity} u
                    </td>
                    <td className="px-4 py-3 text-right font-heading text-muted-foreground tabular">
                      {it.min_stock_level} / {it.max_stock_level}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <input
                          type="number"
                          min={0}
                          value={adjustDelta[it.id] ?? '25'}
                          onChange={(e) => setAdjustDelta((prev) => ({ ...prev, [it.id]: e.target.value }))}
                          className="w-16 rounded border border-border bg-background/80 px-2 py-1 text-xs text-foreground tabular"
                          aria-label={`Quantity for ${it.sku}`}
                        />
                        <button
                          type="button"
                          onClick={() => void handleAdjust(it, 'inbound')}
                          className="rounded border border-teal/40 bg-teal/15 px-2 py-1 text-[11px] font-medium text-teal hover:bg-teal/25"
                        >
                          +In
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleAdjust(it, 'outbound')}
                          className="rounded border border-coral/40 bg-coral/10 px-2 py-1 text-[11px] font-medium text-coral hover:bg-coral/20"
                        >
                          -Out
                        </button>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => void handleDeleteProduct(it.product_id, it.sku)}
                        title="Archive product"
                        className="rounded p-1 text-muted-foreground hover:bg-coral/10 hover:text-coral"
                      >
                        <Trash2 className="size-3.5" />
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Recent Stock Movements */}
      <div className="rounded-lg border border-border bg-card/60 p-4">
        <h3 className="mb-3 flex items-center gap-2 font-heading text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
          <History className="size-3.5 text-cyan" /> Recent Stock Movements ({movements.length})
        </h3>
        {movements.length === 0 ? (
          <p className="text-xs text-muted-foreground">No stock movements recorded yet.</p>
        ) : (
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {movements.slice(0, 6).map((m) => (
              <div key={m.id} className="flex items-center justify-between rounded-md border border-border bg-background/60 px-3 py-2 text-xs">
                <div className="min-w-0">
                  <span className="font-heading text-[10px] uppercase tracking-wider text-cyan">{m.movement_type}</span>
                  <p className="truncate text-muted-foreground">{m.notes || `Inventory #${m.inventory_id}`}</p>
                </div>
                <span className={cn('ml-2 shrink-0 font-heading tabular', m.quantity_delta >= 0 ? 'text-teal' : 'text-coral')}>
                  {m.quantity_delta >= 0 ? `+${m.quantity_delta}` : m.quantity_delta} → {m.new_quantity} u
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

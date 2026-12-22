'use client'

import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2, FileSpreadsheet, Loader2, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { salesApi, type ApiSale, type ApiSalesUpload } from '@/lib/api'
import { formatINR } from '@/lib/data'
import { cn } from '@/lib/utils'

export function SalesUploadPanel({ onDataChanged }: { onDataChanged?: () => void }) {
  const [uploads, setUploads] = useState<ApiSalesUpload[]>([])
  const [sales, setSales] = useState<ApiSale[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [deductInventory, setDeductInventory] = useState(false)
  const [lastResult, setLastResult] = useState<ApiSalesUpload | null>(null)

  const loadData = useCallback(async (isInitial = false) => {
    if (isInitial) setLoading(true)
    else setRefreshing(true)
    try {
      const [upList, saleList] = await Promise.all([salesApi.listUploads(), salesApi.listSales(50)])
      setUploads(upList)
      setSales(saleList)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to load sales records')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    void loadData(true)
  }, [loadData])

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return

    setUploading(true)
    try {
      const res = await salesApi.upload(file, deductInventory)
      setLastResult(res)
      if (res.error_rows > 0) {
        toast.warning(`Uploaded with ${res.valid_rows} valid and ${res.error_rows} error rows`)
      } else {
        toast.success(`Processed ${res.valid_rows} sales rows (${res.duplicate_rows} duplicates skipped)`)
      }
      await loadData(false)
      onDataChanged?.()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Upload Card */}
      <div className="rounded-lg border border-border bg-card/60 p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="font-heading text-base font-semibold text-foreground">Upload Sales Records (CSV / Excel)</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Required columns: <code className="text-cyan">sku</code> (or <code className="text-cyan">product_name</code>),{' '}
              <code className="text-cyan">quantity_sold</code>, <code className="text-cyan">sales_date</code>. Optional:{' '}
              <code className="text-cyan">warehouse</code>, <code className="text-cyan">selling_price</code>.
            </p>
          </div>
          <label className="flex items-center gap-2 text-xs text-muted-foreground">
            <input
              type="checkbox"
              checked={deductInventory}
              onChange={(e) => setDeductInventory(e.target.checked)}
              className="rounded border-border"
            />
            Deduct warehouse stock on upload
          </label>
        </div>

        <label className="mt-4 flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-teal/45 bg-background/50 p-8 text-center transition-colors hover:border-cyan hover:bg-teal/5">
          {uploading ? (
            <Loader2 className="size-7 animate-spin text-teal" />
          ) : (
            <Upload className="size-7 text-cyan" />
          )}
          <span className="text-sm font-medium text-foreground">
            {uploading ? 'Validating, cleaning & matching SKUs…' : 'Click to upload .csv or .xlsx sales file'}
          </span>
          <span className="text-xs text-muted-foreground">Automatic duplicate detection, SKU matching, and row-level error reporting</span>
          <input type="file" accept=".csv,.xlsx" disabled={uploading} onChange={handleFileChange} className="sr-only" />
        </label>

        {lastResult && (
          <div className="mt-4 rounded-md border border-border bg-background/70 p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 font-medium text-foreground">
                {lastResult.error_rows === 0 ? (
                  <CheckCircle2 className="size-4 text-teal" />
                ) : (
                  <AlertCircle className="size-4 text-amber" />
                )}
                {lastResult.filename} ({lastResult.status})
              </span>
              <div className="flex gap-3 font-heading tabular">
                <span className="text-foreground">Total: {lastResult.total_rows}</span>
                <span className="text-teal">Valid: {lastResult.valid_rows}</span>
                <span className="text-ice">Duplicates: {lastResult.duplicate_rows}</span>
                <span className="text-coral">Errors: {lastResult.error_rows}</span>
              </div>
            </div>
            {lastResult.errors.length > 0 && (
              <ul className="mt-2 flex max-h-32 flex-col gap-1 overflow-y-auto border-t border-border pt-2 text-coral">
                {lastResult.errors.map((err, i) => (
                  <li key={i}>Row {err.row}: {err.reason}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* Upload History */}
      {uploads.length > 0 && (
        <div className="rounded-lg border border-border bg-card/60 p-4">
          <h3 className="mb-3 flex items-center gap-2 font-heading text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
            <FileSpreadsheet className="size-3.5 text-cyan" /> Upload History
          </h3>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {uploads.slice(0, 6).map((u) => (
              <div key={u.id} className="rounded-md border border-border bg-background/60 p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium text-foreground">{u.filename}</span>
                  <span className={cn('rounded px-1.5 py-0.5 font-heading text-[10px] uppercase', u.status === 'completed' ? 'bg-teal/15 text-teal' : 'bg-amber/15 text-amber')}>
                    {u.status}
                  </span>
                </div>
                <p className="mt-1 text-muted-foreground tabular">
                  {u.valid_rows} valid · {u.duplicate_rows} dup · {u.error_rows} errors
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Sales Records Table */}
      <div className="overflow-x-auto rounded-lg border border-border bg-card/60">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <h3 className="font-heading text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
            Stored Sales Records ({sales.length} recent)
          </h3>
          {refreshing && <Loader2 className="size-3.5 animate-spin text-teal" />}
        </div>
        {loading ? (
          <div className="flex items-center justify-center gap-2 p-8 text-xs text-muted-foreground">
            <Loader2 className="size-4 animate-spin text-teal" /> Loading sales records…
          </div>
        ) : sales.length === 0 ? (
          <div className="p-8 text-center text-sm text-muted-foreground">No sales records uploaded yet.</div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-background/50 text-[10px] uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-4 py-2.5">Date</th>
                <th className="px-4 py-2.5">SKU / Product</th>
                <th className="px-4 py-2.5">Warehouse</th>
                <th className="px-4 py-2.5 text-right">Qty Sold</th>
                <th className="px-4 py-2.5 text-right">Price</th>
                <th className="px-4 py-2.5 text-right">Revenue</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {sales.map((s) => (
                <tr key={s.id} className="hover:bg-muted/25">
                  <td className="px-4 py-2.5 font-heading text-muted-foreground tabular">{s.sales_date}</td>
                  <td className="px-4 py-2.5">
                    <span className="font-medium text-foreground">{s.product_name}</span>
                    <span className="ml-2 font-heading text-[10px] text-muted-foreground">{s.sku}</span>
                  </td>
                  <td className="px-4 py-2.5 text-muted-foreground">{s.warehouse_name || `#${s.warehouse_id}`}</td>
                  <td className="px-4 py-2.5 text-right font-heading text-foreground tabular">{s.quantity_sold}</td>
                  <td className="px-4 py-2.5 text-right font-heading text-muted-foreground tabular">{formatINR(s.selling_price)}</td>
                  <td className="px-4 py-2.5 text-right font-heading text-teal tabular">{formatINR(s.total_revenue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

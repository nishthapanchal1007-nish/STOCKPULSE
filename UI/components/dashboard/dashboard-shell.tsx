'use client'

import Link from 'next/link'
import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowRightLeft,
  Bell,
  Boxes,
  ClipboardList,
  FileBarChart,
  FileSpreadsheet,
  FlaskConical,
  LayoutGrid,
  LineChart,
  Loader2,
  LogOut,
  Menu,
  Network,
  Radar,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { toast } from 'sonner'
import { Logo } from '@/components/shared/logo'
import { IllustrativeBadge } from '@/components/shared/section'
import { RecommendationPanel } from '@/components/shared/recommendation-panel'
import { DashboardOverview } from '@/components/dashboard/overview'
import { InventoryManager } from '@/components/dashboard/inventory-manager'
import { PurchaseOrdersManager } from '@/components/dashboard/purchase-orders-manager'
import { SalesUploadPanel } from '@/components/dashboard/sales-upload-panel'
import { TransfersManager } from '@/components/dashboard/transfers-manager'
import { WarehouseSection } from '@/components/site/warehouse-section'
import { ForecastingSection } from '@/components/site/forecasting-section'
import { NetworkSection } from '@/components/site/network-section'
import { RiskRadarSection } from '@/components/site/risk-radar-section'
import { SimulatorPanel } from '@/components/site/simulator-section'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Switch } from '@/components/ui/switch'
import {
  dashboardApi,
  distributorsApi,
  notificationsApi,
  type ApiAuditLog,
  type ApiDashboardSummary,
  type ApiDistributor,
  type ApiNotification,
} from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatINR } from '@/lib/data'
import { cn } from '@/lib/utils'

const NAV = [
  { id: 'overview', label: 'Overview', icon: LayoutGrid },
  { id: 'inventory', label: 'Inventory', icon: Boxes },
  { id: 'sales', label: 'Sales & Uploads', icon: FileSpreadsheet },
  { id: 'forecast', label: 'Demand Forecast', icon: LineChart },
  { id: 'network', label: 'Network Exchange', icon: Network },
  { id: 'risk', label: 'Risk Alerts', icon: Radar },
  { id: 'reorder', label: 'Reorder Recommendations', icon: Sparkles },
  { id: 'purchase-orders', label: 'Purchase Orders', icon: ClipboardList },
  { id: 'transfers', label: 'Transfers', icon: ArrowRightLeft },
  { id: 'simulator', label: 'What-if Simulator', icon: FlaskConical },
  { id: 'reports', label: 'Reports & Audit', icon: FileBarChart },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const

type ViewId = (typeof NAV)[number]['id']

const LOCATIONS = ['all', 'Naroda', 'Satellite', 'Chandkheda', 'Maninagar', 'Bopal', 'Gota', 'Vastrapur']

function SidebarNav({ view, onSelect }: { view: ViewId; onSelect: (v: ViewId) => void }) {
  return (
    <ul className="flex flex-col gap-1">
      {NAV.map((n) => (
        <li key={n.id}>
          <button
            type="button"
            onClick={() => onSelect(n.id)}
            aria-current={view === n.id ? 'page' : undefined}
            className={cn(
              'flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm transition-colors',
              view === n.id ? 'bg-teal/12 text-teal' : 'text-muted-foreground hover:bg-muted/60 hover:text-foreground',
            )}
          >
            <n.icon className="size-4 shrink-0" aria-hidden="true" />
            {n.label}
          </button>
        </li>
      ))}
    </ul>
  )
}

function Embedded({ children }: { children: React.ReactNode }) {
  return <div className="-mx-5 [&>section]:py-8 md:-mx-8">{children}</div>
}

function AuthGate() {
  const { login } = useAuth()
  const [email, setEmail] = useState('dist-a@stockpulse.ai')
  const [password, setPassword] = useState('Demo@1234')
  const [busy, setBusy] = useState(false)

  const handleSignIn = async (targetEmail: string, targetPass: string) => {
    setBusy(true)
    try {
      const u = await login(targetEmail, targetPass)
      toast.success(`Signed in as ${u.full_name}`)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Unable to reach FastAPI backend')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="relative flex min-h-dvh items-center justify-center bg-background px-5 py-12">
      <div className="grid-bg pointer-events-none absolute inset-0 -z-10 opacity-40" aria-hidden="true" />
      <div className="glass glow-border flex w-full max-w-md flex-col gap-5 rounded-xl p-6">
        <div className="flex items-center justify-between">
          <Logo />
          <Link href="/" className="text-xs text-muted-foreground hover:text-foreground">Back to site</Link>
        </div>
        <div>
          <h1 className="font-heading text-xl font-semibold text-foreground">Protected Distributor Workspace</h1>
          <p className="mt-1 text-xs text-muted-foreground">
            Sign in with your distributor credentials to access tenant-isolated inventory, ML forecasts, and OR-Tools transfers.
          </p>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void handleSignIn(email, password)
          }}
          className="flex flex-col gap-3"
        >
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground"
          />
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground"
          />
          <button
            type="submit"
            disabled={busy}
            className="inline-flex items-center justify-center gap-2 rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground hover:bg-cyan disabled:opacity-50"
          >
            {busy && <Loader2 className="size-4 animate-spin" />}
            Sign In to Dashboard
          </button>
        </form>
        <div className="flex flex-col gap-1.5 border-t border-border pt-3">
          <span className="flex items-center gap-1.5 font-heading text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
            <ShieldCheck className="size-3.5 text-teal" /> Quick Demo Access
          </span>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleSignIn('dist-a@stockpulse.ai', 'Demo@1234')}
              className="rounded-md border border-border bg-background/60 px-3 py-2 text-xs text-foreground hover:border-teal/50"
            >
              Distributor A · Naroda
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleSignIn('dist-b@stockpulse.ai', 'Demo@1234')}
              className="rounded-md border border-border bg-background/60 px-3 py-2 text-xs text-foreground hover:border-teal/50"
            >
              Distributor B · Satellite
            </button>
          </div>
          <Link href="/login" className="mt-1 text-center text-xs text-cyan hover:underline">
            Register a new distributor or reset password →
          </Link>
        </div>
      </div>
    </div>
  )
}

export function DashboardShell() {
  const { user, loading, logout } = useAuth()
  const [view, setView] = useState<ViewId>('overview')
  const [location, setLocation] = useState('all')
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [mobileOpen, setMobileOpen] = useState(false)
  const [notifications, setNotifications] = useState<ApiNotification[]>([])
  const [activities, setActivities] = useState<ApiAuditLog[]>([])
  const [distributor, setDistributor] = useState<ApiDistributor | null>(null)
  const [summary, setSummary] = useState<ApiDashboardSummary | null>(null)

  const current = NAV.find((n) => n.id === view)!

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQuery(query), 280)
    return () => clearTimeout(t)
  }, [query])

  const loadHeaderData = useCallback(async () => {
    if (!user) return
    try {
      const [notifs, acts, dists, sum] = await Promise.all([
        notificationsApi.list(),
        notificationsApi.activity(),
        distributorsApi.list(),
        dashboardApi.summary(location, debouncedQuery),
      ])
      setNotifications(notifs)
      setActivities(acts)
      setDistributor(dists[0] ?? null)
      setSummary(sum)
    } catch {
      // ignore transient errors
    }
  }, [debouncedQuery, location, user])

  useEffect(() => {
    void loadHeaderData()
  }, [loadHeaderData])

  if (loading) {
    return (
      <div className="flex min-h-dvh items-center justify-center bg-background text-sm text-muted-foreground">
        <Loader2 className="mr-2 size-4 animate-spin text-teal" /> Loading workspace…
      </div>
    )
  }

  if (!user) {
    return <AuthGate />
  }

  const unreadCount = notifications.filter((n) => !n.is_read).length
  const initials = user.full_name
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const select = (v: ViewId) => {
    setView(v)
    setMobileOpen(false)
    window.scrollTo({ top: 0 })
  }

  const handleToggleShare = async (checked: boolean) => {
    if (!distributor) return
    try {
      const updated = await distributorsApi.update(distributor.id, { share_excess_stock: checked })
      setDistributor(updated)
      toast.success(
        checked
          ? 'Excess stock sharing enabled for network matches.'
          : 'Excess stock sharing paused — inventory kept private.',
      )
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Unable to update consent setting')
    }
  }

  return (
    <div className="flex min-h-dvh bg-background">
      <aside className="sticky top-0 hidden h-dvh w-64 shrink-0 flex-col gap-8 border-r border-border bg-surface/50 p-5 lg:flex">
        <Logo />
        <nav aria-label="Dashboard">
          <SidebarNav view={view} onSelect={select} />
        </nav>
        <div className="mt-auto rounded-md border border-border bg-background/60 p-3 text-xs leading-relaxed text-muted-foreground">
          Connected to FastAPI · Role: <span className="font-heading uppercase text-cyan">{user.role}</span>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="glass sticky top-0 z-40 flex items-center gap-3 border-x-0 border-t-0 px-5 py-3 md:px-8">
          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetTrigger className="rounded-md p-2 text-foreground hover:bg-muted lg:hidden" aria-label="Open dashboard menu">
              <Menu className="size-5" />
            </SheetTrigger>
            <SheetContent side="left" className="w-72 bg-surface p-5">
              <SheetHeader className="p-0 pb-6">
                <SheetTitle className="sr-only">Dashboard navigation</SheetTitle>
                <Logo />
              </SheetHeader>
              <nav aria-label="Dashboard mobile">
                <SidebarNav view={view} onSelect={select} />
              </nav>
            </SheetContent>
          </Sheet>

          <label className="relative hidden max-w-sm flex-1 md:block">
            <span className="sr-only">Search products and SKUs</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search products, SKUs…"
              className="w-full rounded-md border border-border bg-background/60 py-2 pl-9 pr-3 text-sm text-foreground placeholder:text-muted-foreground focus:border-teal/50 focus:outline-none"
            />
          </label>

          <div className="ml-auto flex items-center gap-2">
            <Select value={location} onValueChange={(v) => v && setLocation(v)}>
              <SelectTrigger className="w-40 border-border bg-background/60" aria-label="Location">
                <SelectValue>{(v: string) => (v === 'all' ? 'All Ahmedabad' : v)}</SelectValue>
              </SelectTrigger>
              <SelectContent>
                {LOCATIONS.map((l) => (
                  <SelectItem key={l} value={l}>
                    {l === 'all' ? 'All Ahmedabad' : l}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <DropdownMenu>
              <DropdownMenuTrigger className="relative rounded-md p-2 text-foreground hover:bg-muted" aria-label={`Notifications, ${unreadCount} unread`}>
                <Bell className="size-5" />
                {unreadCount > 0 && <span className="absolute right-1.5 top-1.5 size-2 rounded-full bg-coral" aria-hidden="true" />}
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-80">
                <DropdownMenuGroup>
                  <DropdownMenuLabel className="flex items-center justify-between">
                    <span>Notifications ({unreadCount})</span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={() => void notificationsApi.markAllRead().then(loadHeaderData)}
                        className="text-[11px] font-normal text-cyan hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  {notifications.slice(0, 5).map((n) => (
                    <DropdownMenuItem
                      key={n.id}
                      onClick={() => {
                        void notificationsApi.markRead(n.id).then(loadHeaderData)
                        if (n.category.includes('transfer')) select('transfers')
                        else if (n.category === 'purchase_order') select('purchase-orders')
                        else if (n.category === 'sales_upload') select('sales')
                        else select('risk')
                      }}
                      className="flex flex-col items-start gap-0.5"
                    >
                      <span className={cn('text-sm', !n.is_read ? 'font-medium text-foreground' : 'text-muted-foreground')}>{n.title}</span>
                      <span className="line-clamp-2 text-xs text-muted-foreground">{n.message}</span>
                    </DropdownMenuItem>
                  ))}
                  {notifications.length === 0 && (
                    <div className="px-3 py-4 text-xs text-muted-foreground">No notifications yet.</div>
                  )}
                </DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>

            <DropdownMenu>
              <DropdownMenuTrigger className="flex items-center gap-3 rounded-md p-1.5 hover:bg-muted" aria-label="User menu">
                <span className="flex size-8 items-center justify-center rounded-full bg-teal/15 font-heading text-xs font-semibold text-teal">{initials}</span>
                <span className="hidden flex-col text-left xl:flex">
                  <span className="text-sm leading-tight text-foreground">{user.full_name}</span>
                  <span className="text-xs leading-tight text-muted-foreground">{distributor?.name ?? user.email}</span>
                </span>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuGroup>
                  <DropdownMenuLabel>{distributor?.name ?? user.email}</DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={() => select('settings')}>Settings</DropdownMenuItem>
                  <DropdownMenuItem onClick={() => (window.location.href = '/')}>Back to website</DropdownMenuItem>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => void logout()} className="text-coral">
                  <LogOut className="mr-2 size-3.5" /> Sign Out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>

        <main className="flex flex-col gap-6 px-5 py-8 md:px-8">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="flex flex-col gap-1">
              <p className="font-heading text-xs uppercase tracking-[0.2em] text-cyan">
                {distributor?.name ?? 'Tenant Workspace'} · {distributor?.locality ?? 'Ahmedabad'}
              </p>
              <h1 className="font-heading text-3xl font-semibold text-foreground">{current.label}</h1>
            </div>
            <IllustrativeBadge>Live API connected</IllustrativeBadge>
          </div>

          <AnimatePresence mode="wait">
            <motion.div key={view} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.22 }}>
              {view === 'overview' && <DashboardOverview location={location} query={debouncedQuery} onDataChanged={loadHeaderData} />}
              {view === 'inventory' && (
                <div className="flex flex-col gap-8">
                  <InventoryManager location={location} query={debouncedQuery} onDataChanged={loadHeaderData} />
                  <Embedded><WarehouseSection /></Embedded>
                </div>
              )}
              {view === 'sales' && <SalesUploadPanel onDataChanged={loadHeaderData} />}
              {view === 'forecast' && <Embedded><ForecastingSection /></Embedded>}
              {view === 'network' && <Embedded><NetworkSection /></Embedded>}
              {view === 'transfers' && (
                <div className="flex flex-col gap-8">
                  <TransfersManager onDataChanged={loadHeaderData} />
                  <Embedded><NetworkSection /></Embedded>
                </div>
              )}
              {view === 'risk' && <Embedded><RiskRadarSection onDataChanged={loadHeaderData} /></Embedded>}
              {view === 'reorder' && <RecommendationPanel className="max-w-3xl" />}
              {view === 'purchase-orders' && <PurchaseOrdersManager location={location} query={debouncedQuery} onDataChanged={loadHeaderData} />}
              {view === 'simulator' && <SimulatorPanel />}
              {view === 'reports' && (
                <div className="flex flex-col gap-6">
                  <section className="flex flex-col gap-4 rounded-lg border border-border bg-card/60 p-6">
                    <h2 className="font-heading text-lg font-semibold text-foreground">Live Intelligence Summary</h2>
                    <dl className="flex flex-col divide-y divide-border">
                      {[
                        ['Active SKUs', String(summary?.kpis.total_products ?? 0)],
                        ['Total Inventory Value', formatINR(summary?.kpis.total_inventory_value ?? 0)],
                        ['Total Recorded Sales Revenue', formatINR(summary?.kpis.total_sales_revenue ?? 0)],
                        ['Total Sales Units', String(summary?.kpis.total_sales_units ?? 0)],
                        ['Pending Transfer Approvals', String(summary?.kpis.pending_transfer_approvals ?? 0)],
                        ['Projected Transfer Savings', formatINR(summary?.kpis.transfer_savings_potential ?? 0)],
                      ].map(([k, v]) => (
                        <div key={k} className="flex items-center justify-between gap-4 py-3 text-sm">
                          <dt className="text-muted-foreground">{k}</dt>
                          <dd className="font-heading text-foreground tabular">{v}</dd>
                        </div>
                      ))}
                    </dl>
                  </section>

                  <section className="flex flex-col gap-4 rounded-lg border border-border bg-card/60 p-6">
                    <h2 className="font-heading text-lg font-semibold text-foreground">Audit & Activity Log</h2>
                    <ul className="flex flex-col divide-y divide-border text-xs">
                      {activities.map((a) => (
                        <li key={a.id} className="flex items-center justify-between gap-4 py-2.5">
                          <div>
                            <span className="font-heading uppercase tracking-wider text-cyan">{a.action}</span>
                            <span className="ml-2 text-foreground">{a.entity_type} #{a.entity_id}</span>
                          </div>
                          <span className="text-muted-foreground">{a.user_email ?? 'system'}</span>
                        </li>
                      ))}
                      {activities.length === 0 && <li className="py-3 text-muted-foreground">No audit events recorded.</li>}
                    </ul>
                  </section>
                </div>
              )}
              {view === 'settings' && (
                <section className="flex flex-col gap-4 rounded-lg border border-border bg-card/60 p-6">
                  <h2 className="font-heading text-lg font-semibold text-foreground">Workspace & Privacy Settings</h2>
                  <dl className="flex flex-col divide-y divide-border">
                    <div className="flex items-center justify-between gap-4 py-3 text-sm">
                      <dt className="text-muted-foreground">Distributor</dt>
                      <dd className="text-foreground">{distributor?.name ?? user.email}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4 py-3 text-sm">
                      <dt className="text-muted-foreground">Reserve policy</dt>
                      <dd className="text-foreground">{distributor?.reserve_policy_days ?? 7} days minimum cover</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4 py-3 text-sm">
                      <dt className="flex flex-col gap-0.5">
                        <span className="text-foreground">Share excess stock with connected distributors</span>
                        <span className="text-xs text-muted-foreground">Private inventory & sales remain hidden unless opted in for transfer matching.</span>
                      </dt>
                      <Switch
                        checked={distributor?.share_excess_stock ?? true}
                        onCheckedChange={(c) => void handleToggleShare(c)}
                      />
                    </div>
                    <div className="flex items-center justify-between gap-4 py-3 text-sm">
                      <dt className="text-muted-foreground">Approval mode</dt>
                      <dd className="text-teal">Human approval required (no auto-transfers)</dd>
                    </div>
                  </dl>
                </section>
              )}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}

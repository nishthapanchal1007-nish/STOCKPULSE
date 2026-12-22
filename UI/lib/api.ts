export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, '') || 'http://127.0.0.1:8000/api'

const TOKEN_KEY = 'stockpulse_access_token'

export function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null
  return window.localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (typeof window === 'undefined') return
  if (token) {
    window.localStorage.setItem(TOKEN_KEY, token)
  } else {
    window.localStorage.removeItem(TOKEN_KEY)
  }
}

export class ApiError extends Error {
  status: number
  detail: string
  constructor(status: number, detail: string) {
    super(detail)
    this.status = status
    this.detail = detail
  }
}

export const UNAUTHORIZED_EVENT = 'stockpulse:unauthorized'

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { skipAuth?: boolean; timeoutMs?: number } = {},
): Promise<T> {
  const { skipAuth, timeoutMs, headers, body, ...rest } = options
  const hdrs = new Headers(headers)
  const token = !skipAuth ? getStoredToken() : null

  if (!skipAuth && token) {
    hdrs.set('Authorization', `Bearer ${token}`)
  }

  if (body && !(body instanceof FormData) && !hdrs.has('Content-Type')) {
    hdrs.set('Content-Type', 'application/json')
  }

  const controller = new AbortController()
  const effectiveTimeout = timeoutMs ?? (body instanceof FormData ? 60000 : 15000)
  const timer = setTimeout(() => controller.abort(), effectiveTimeout)

  let res: Response
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: hdrs,
      body,
      signal: options.signal ?? controller.signal,
    })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(408, 'Request timed out. Please verify the FastAPI backend is running.')
    }
    throw err
  } finally {
    clearTimeout(timer)
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (typeof data?.detail === 'string') {
        detail = data.detail
      } else if (Array.isArray(data?.detail)) {
        detail = data.detail.map((d: { msg?: string }) => d.msg || 'Validation error').join(', ')
      }
    } catch {
      // keep default detail
    }
    if (res.status === 401 && token && typeof window !== 'undefined') {
      setStoredToken(null)
      window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT))
    }
    throw new ApiError(res.status, detail)
  }

  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export interface ApiUser {
  id: number
  email: string
  full_name: string
  role: 'admin' | 'distributor' | 'warehouse_manager'
  distributor_id: number | null
  assigned_warehouse_id: number | null
  is_active: boolean
  created_at: string
}

export interface TokenPayload {
  access_token: string
  token_type: string
  user: ApiUser
}

export interface ApiDistributor {
  id: number
  code: string
  name: string
  locality: string
  city: string
  contact_email: string | null
  contact_phone: string | null
  share_excess_stock: boolean
  reserve_policy_days: number
  is_active: boolean
}

export interface ApiWarehouse {
  id: number
  code: string
  distributor_id: number
  name: string
  address: string
  locality: string
  city: string
  latitude: number
  longitude: number
  capacity_units: number
  is_active: boolean
  total_units: number
  utilization_pct: number
  created_at: string
}

export interface ApiProduct {
  id: number
  distributor_id: number
  sku: string
  name: string
  category: string
  brand: string
  unit_price: number
  cost_price: number
  expiry_date: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ApiInventoryItem {
  id: number
  distributor_id: number
  warehouse_id: number
  warehouse_name: string
  locality: string
  product_id: number
  sku: string
  product_name: string
  category: string
  unit_price: number
  cost_price: number
  rack_code: string | null
  batch_number: string
  available_quantity: number
  reserved_quantity: number
  min_stock_level: number
  max_stock_level: number
  expiry_date: string | null
  share_for_transfer: boolean
  status: 'healthy' | 'excess' | 'stockout' | 'expiry'
  cover_days: number
  recommended_action: string
  last_updated: string
}

export interface ApiInventoryMovement {
  id: number
  inventory_id: number
  warehouse_id: number
  product_id: number
  movement_type: string
  quantity_delta: number
  previous_quantity: number
  new_quantity: number
  reference_type: string | null
  reference_id: string | null
  notes: string | null
  created_at: string
}

export interface ApiSale {
  id: number
  distributor_id: number
  upload_id: number | null
  warehouse_id: number
  warehouse_name: string | null
  product_id: number
  sku: string
  product_name: string
  quantity_sold: number
  selling_price: number
  total_revenue: number
  sales_date: string
  created_at: string
}

export interface ApiSalesUpload {
  id: number
  filename: string
  file_type: string
  total_rows: number
  valid_rows: number
  duplicate_rows: number
  error_rows: number
  status: string
  errors: { row: number; reason: string }[]
  created_at: string
}

export interface ApiForecast {
  id: number | null
  source: 'live' | 'illustrative'
  model_used: string
  is_demo_estimate: boolean
  history_days_count: number
  locality: string
  product_id: number
  product_name: string
  sku: string
  horizon_days: number
  predicted_demand: number
  current_stock: number
  expected_shortage: number
  expected_excess: number
  recommended_reorder_qty: number
  confidence_score: number
  trend_pct: number
  stockout_date: string | null
  notes: string | null
  eval_metrics?: {
    mae: number
    rmse: number
    mape: number | null
    wape: number
    validation_days: number
  } | null
  points: { day: number; label: string; historical?: number; predicted?: number; lower?: number; upper?: number }[]
  drivers: { label: string; detail: string; impact: 'up' | 'down' | 'neutral' }[]
  created_at?: string | null
}

export interface ApiRisk {
  id: number
  distributor_id: number
  warehouse_id: number
  warehouse_name: string
  locality: string
  product_id: number
  sku: string
  product_name: string
  risk_category: 'stockout' | 'overstock' | 'expiry' | 'dead_stock'
  risk_level: 'critical' | 'high' | 'medium' | 'low'
  affected_quantity: number
  estimated_financial_impact: number
  confidence: number
  days_until_impact: number | null
  evidence: string[]
  recommended_action: string
  is_resolved: boolean
  detected_at: string
}

export interface ApiTransfer {
  id: number
  transfer_code: string
  source_distributor_id: number
  source_distributor_name: string
  destination_distributor_id: number
  destination_distributor_name: string
  source_warehouse_id: number
  source_warehouse_name: string
  destination_warehouse_id: number
  destination_warehouse_name: string
  product_id: number
  sku: string
  product_name: string
  suggested_quantity: number
  source_available_excess: number
  destination_shortage: number
  source_stock_after: number
  destination_stock_after: number
  source_reserve_cover_days: number
  reserve_policy_days: number
  distance_km: number
  eta_hours: number
  estimated_transport_cost: number
  estimated_purchase_avoided: number
  net_savings: number
  explanation: string
  solver_method: string
  status: 'pending' | 'approved' | 'rejected' | 'completed'
  approvals: { id: number; decision: string; reason: string | null; created_at: string }[]
  created_at: string
  updated_at: string
}

export type PurchaseOrderStatus = 'draft' | 'submitted' | 'approved' | 'received' | 'cancelled'

export interface ApiPurchaseOrder {
  id: number
  po_code: string
  distributor_id: number
  warehouse_id: number
  warehouse_name: string
  locality: string
  product_id: number
  sku: string
  product_name: string
  quantity: number
  unit_cost: number
  total_cost: number
  supplier_name: string | null
  supplier_reference: string | null
  notes: string | null
  status: PurchaseOrderStatus
  created_by_user_id: number | null
  approved_by_user_id: number | null
  received_by_user_id: number | null
  submitted_at: string | null
  approved_at: string | null
  received_at: string | null
  cancelled_at: string | null
  created_at: string
  updated_at: string
}

export interface PurchaseOrderCreateRequest {
  warehouse_id: number
  product_id: number
  quantity: number
  unit_cost?: number | null
  supplier_name?: string | null
  supplier_reference?: string | null
  notes?: string | null
  submit_immediately?: boolean
}

export interface PurchaseOrderUpdateRequest {
  quantity?: number | null
  unit_cost?: number | null
  supplier_name?: string | null
  supplier_reference?: string | null
  notes?: string | null
}

export interface PurchaseOrderReceiveRequest {
  notes?: string | null
  batch_number?: string | null
}

export interface ApiSimulation {
  scenario_type: string
  product_name: string
  warehouse_name: string
  baseline_stock: number
  projected_stock: number
  baseline_demand: number
  projected_demand: number
  expected_shortage: number
  expected_excess: number
  estimated_financial_impact: number
  potential_savings: number
  recommended_decision: string
  narrative: string
  metrics: { label: string; baseline: string; simulated: string; tone: 'good' | 'bad' | 'neutral' }[]
  mutated_inventory: boolean
}

export interface ApiNotification {
  id: number
  category: string
  title: string
  message: string
  severity: string
  is_read: boolean
  related_entity_type: string | null
  related_entity_id: string | null
  created_at: string
}

export interface ApiAuditLog {
  id: number
  user_email: string | null
  action: string
  entity_type: string
  entity_id: string
  details_json: Record<string, unknown> | null
  created_at: string
}

export interface ApiDashboardSummary {
  distributor: {
    id: number
    name: string
    locality: string
    share_excess_stock: boolean
    reserve_policy_days: number
  }
  kpis: {
    total_products: number
    total_warehouses: number
    total_inventory_units: number
    total_inventory_value: number
    total_sales_units: number
    total_sales_revenue: number
    stockout_alerts: number
    overstock_alerts: number
    expiry_alerts: number
    dead_stock_alerts: number
    pending_transfer_approvals: number
    transfer_savings_potential: number
    pending_transfer_savings?: number
  }
  inventory_health: {
    healthy: number
    excess: number
    stockout: number
    expiry: number
  }
  primary_forecast: ApiForecast | null
  recent_forecasts_count: number
  recent_activities: {
    id: number
    movement_type: string
    product_name: string
    warehouse_name: string
    quantity_delta: number
    new_quantity: number
    notes: string | null
    created_at: string
  }[]
}

export const authApi = {
  login: (email: string, password: string) =>
    apiFetch<TokenPayload>('/auth/login', {
      method: 'POST',
      skipAuth: true,
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: {
    email: string
    password: string
    full_name: string
    role: 'distributor' | 'warehouse_manager'
    distributor_name?: string
    locality?: string
    distributor_id?: number
  }) =>
    apiFetch<TokenPayload>('/auth/register', {
      method: 'POST',
      skipAuth: true,
      body: JSON.stringify(payload),
    }),
  logout: () => apiFetch<{ message: string }>('/auth/logout', { method: 'POST' }),
  me: () => apiFetch<ApiUser>('/auth/me'),
  forgotPassword: (email: string) =>
    apiFetch<{ message: string; dev_reset_token?: string }>('/auth/forgot-password', {
      method: 'POST',
      skipAuth: true,
      body: JSON.stringify({ email }),
    }),
  resetPassword: (token: string, new_password: string) =>
    apiFetch<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      skipAuth: true,
      body: JSON.stringify({ token, new_password }),
    }),
}

export const distributorsApi = {
  list: () => apiFetch<ApiDistributor[]>('/distributors'),
  connected: () =>
    apiFetch<
      {
        id: number
        code: string
        name: string
        locality: string
        city: string
        share_excess_stock: boolean
        warehouse_count: number
        distance_km: number | null
      }[]
    >('/distributors/connected'),
  update: (id: number, payload: Partial<ApiDistributor>) =>
    apiFetch<ApiDistributor>(`/distributors/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
}

export const warehousesApi = {
  list: () => apiFetch<ApiWarehouse[]>('/warehouses'),
  create: (payload: {
    name: string
    address: string
    locality: string
    city?: string
    latitude: number
    longitude: number
    capacity_units: number
  }) =>
    apiFetch<ApiWarehouse>('/warehouses', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

export const productsApi = {
  list: (search?: string, category?: string) => {
    const q = new URLSearchParams()
    if (search) q.set('search', search)
    if (category && category !== 'All') q.set('category', category)
    const qs = q.toString()
    return apiFetch<ApiProduct[]>(`/products${qs ? `?${qs}` : ''}`)
  },
  create: (payload: {
    sku: string
    name: string
    category: string
    brand?: string
    unit_price: number
    cost_price: number
    expiry_date?: string | null
  }) =>
    apiFetch<ApiProduct>('/products', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  update: (id: number, payload: Partial<ApiProduct>) =>
    apiFetch<ApiProduct>(`/products/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  remove: (id: number) =>
    apiFetch<{ message: string }>(`/products/${id}`, { method: 'DELETE' }),
}

export const inventoryApi = {
  list: (params?: { category?: string; search?: string; locality?: string; warehouse_id?: number }) => {
    const q = new URLSearchParams()
    if (params?.category && params.category !== 'All') q.set('category', params.category)
    if (params?.search) q.set('search', params.search)
    if (params?.locality && params.locality !== 'all') q.set('locality', params.locality)
    if (params?.warehouse_id) q.set('warehouse_id', String(params.warehouse_id))
    const qs = q.toString()
    return apiFetch<ApiInventoryItem[]>(`/inventory${qs ? `?${qs}` : ''}`)
  },
  create: (payload: {
    warehouse_id: number
    product_id: number
    rack_code?: string
    available_quantity: number
    min_stock_level?: number
    max_stock_level?: number
    batch_number?: string
  }) =>
    apiFetch<ApiInventoryItem>('/inventory', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adjust: (
    inventoryId: number,
    payload: { movement_type: 'inbound' | 'outbound' | 'adjustment' | 'set'; quantity: number; notes?: string },
  ) =>
    apiFetch<ApiInventoryItem>(`/inventory/${inventoryId}/adjust`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  movements: (limit = 30) => apiFetch<ApiInventoryMovement[]>(`/inventory/movements?limit=${limit}`),
}

export const salesApi = {
  upload: (file: File, deductInventory = false) => {
    const form = new FormData()
    form.append('file', file)
    return apiFetch<ApiSalesUpload>(`/sales/upload?deduct_inventory=${deductInventory}`, {
      method: 'POST',
      body: form,
    })
  },
  listUploads: () => apiFetch<ApiSalesUpload[]>('/sales/uploads'),
  listSales: (limit = 100) => apiFetch<ApiSale[]>(`/sales?limit=${limit}`),
}

export const forecastApi = {
  get: (productId: number, horizonDays: 7 | 14 | 30, locality?: string) => {
    const q = new URLSearchParams({
      product_id: String(productId),
      horizon_days: String(horizonDays),
    })
    if (locality) q.set('locality', locality)
    return apiFetch<ApiForecast>(`/forecast?${q.toString()}`)
  },
  history: () => apiFetch<ApiForecast[]>('/forecast/history'),
}

export const risksApi = {
  list: (category?: string, location?: string) => {
    const q = new URLSearchParams()
    if (category && category !== 'all') q.set('category', category)
    if (location && location !== 'all') q.set('location', location)
    const qs = q.toString()
    return apiFetch<ApiRisk[]>(`/risks${qs ? `?${qs}` : ''}`)
  },
  scan: () => apiFetch<ApiRisk[]>('/risks/scan', { method: 'POST' }),
}

export const transfersApi = {
  list: (status?: string) =>
    apiFetch<ApiTransfer[]>(`/transfers${status ? `?status=${status}` : ''}`),
  generate: () =>
    apiFetch<ApiTransfer[]>('/transfers/recommendations/generate', { method: 'POST' }),
  approve: (id: number, reason?: string) =>
    apiFetch<ApiTransfer>(`/transfers/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
  reject: (id: number, reason?: string) =>
    apiFetch<ApiTransfer>(`/transfers/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
  complete: (id: number, reason?: string) =>
    apiFetch<ApiTransfer>(`/transfers/${id}/complete`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
}

export const purchaseOrdersApi = {
  list: (filters?: {
    status?: PurchaseOrderStatus | 'all'
    warehouse_id?: number
    product_id?: number
    distributor_id?: number
  }) => {
    const q = new URLSearchParams()
    if (filters?.status && filters.status !== 'all') q.set('status', filters.status)
    if (filters?.warehouse_id !== undefined) q.set('warehouse_id', String(filters.warehouse_id))
    if (filters?.product_id !== undefined) q.set('product_id', String(filters.product_id))
    if (filters?.distributor_id !== undefined) q.set('distributor_id', String(filters.distributor_id))
    const qs = q.toString()
    return apiFetch<ApiPurchaseOrder[]>(`/purchase-orders${qs ? `?${qs}` : ''}`)
  },
  get: (id: number) => apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}`),
  create: (data: PurchaseOrderCreateRequest) =>
    apiFetch<ApiPurchaseOrder>('/purchase-orders', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: number, data: PurchaseOrderUpdateRequest) =>
    apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
  submit: (id: number, reason?: string) =>
    apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}/submit`, {
      method: 'POST',
      ...(reason !== undefined ? { body: JSON.stringify({ reason }) } : {}),
    }),
  approve: (id: number, reason?: string) =>
    apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}/approve`, {
      method: 'POST',
      ...(reason !== undefined ? { body: JSON.stringify({ reason }) } : {}),
    }),
  receive: (id: number, data?: PurchaseOrderReceiveRequest) =>
    apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}/receive`, {
      method: 'POST',
      ...(data !== undefined ? { body: JSON.stringify(data) } : {}),
    }),
  cancel: (id: number, reason?: string) =>
    apiFetch<ApiPurchaseOrder>(`/purchase-orders/${id}/cancel`, {
      method: 'POST',
      ...(reason !== undefined ? { body: JSON.stringify({ reason }) } : {}),
    }),
}

export const simulationsApi = {
  run: (payload: {
    product_id: number
    warehouse_id?: number
    scenario_type: 'transfer' | 'demand_surge' | 'reorder' | 'transport_cost' | 'supplier_delay' | 'stockout_transfer'
    transfer_units?: number
    demand_change_pct?: number
    reorder_units?: number
    transport_cost_change_pct?: number
    horizon_days?: 7 | 14 | 30
  }) =>
    apiFetch<ApiSimulation>('/simulations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

export const notificationsApi = {
  list: () => apiFetch<ApiNotification[]>('/notifications'),
  markRead: (id: number) =>
    apiFetch<ApiNotification>(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllRead: () => apiFetch<{ marked_read: number }>('/notifications/read-all', { method: 'POST' }),
  activity: () => apiFetch<ApiAuditLog[]>('/notifications/activity'),
}

export const dashboardApi = {
  summary: (location?: string, search?: string) => {
    const q = new URLSearchParams()
    if (location && location !== 'all') q.set('location', location)
    if (search) q.set('search', search)
    const qs = q.toString()
    return apiFetch<ApiDashboardSummary>(`/dashboard/summary${qs ? `?${qs}` : ''}`)
  },
}

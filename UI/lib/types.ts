// Domain types shared by the UI and the future FastAPI / PostGIS / OR-Tools services.
// Every payload carries `source` so the UI can always label illustrative data honestly.

export type DataSource = 'illustrative' | 'live'

export type InventoryStatus = 'healthy' | 'excess' | 'stockout' | 'expiry'

export type Category = 'Beverages' | 'Snacks' | 'Home Care' | 'Staples'

export interface Rack {
  id: string
  aisle: number
  slot: number
  product: string
  sku: string
  category: Category
  quantity: number
  capacity: number
  batch: string
  coverDays: number
  expiry: string
  status: InventoryStatus
  action: string
}

export type NodeRole = 'manufacturer' | 'super-stockist' | 'distributor' | 'wholesaler' | 'retailer'

export interface NetworkNode {
  id: string
  name: string
  role: NodeRole
  locality: string
  position: [number, number]
  stockNote?: string
}

export type TransferStatus = 'awaiting' | 'approved' | 'rejected'

export interface TransferRecommendation {
  id: string
  product: string
  sourceId: string
  source: string
  destinationId: string
  destination: string
  availableExcess: number
  required: number
  transferQty: number
  distanceKm: number
  transportCost: number
  etaHours: number
  reserveAfterTransfer: number
  reserveCoverDays: number
  reservePolicyDays: number
  purchaseAvoided: number
  status: TransferStatus
  source_type: DataSource
}

export type RiskCategory = 'stockout' | 'overstock' | 'expiry'

export interface RiskSignal {
  id: string
  sku: string
  product: string
  location: string
  category: RiskCategory
  evidence: string[]
  confidence: number
  impact: number
  action: string
  angle: number
  radius: number
}

export interface ForecastPoint {
  day: number
  label: string
  historical?: number
  predicted?: number
  lower?: number
  upper?: number
}

export interface ForecastResult {
  source: DataSource
  locality: string
  product: string
  horizon: number
  points: ForecastPoint[]
  expectedDemand: number
  trendPct: number
  confidence: number
  stockoutDate: string | null
  inventoryRequirement: number
  currentStock: number
  drivers: { label: string; detail: string; impact: 'up' | 'down' | 'neutral' }[]
}

export interface Scenario {
  id: string
  title: string
  short: string
  affected: string[]
  flowFactor: number
  metrics: { label: string; baseline: string; simulated: string; tone: 'good' | 'bad' | 'neutral' }[]
  narrative: string
}

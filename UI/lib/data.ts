import type {
  Category,
  InventoryStatus,
  NetworkNode,
  Rack,
  RiskSignal,
  Scenario,
  TransferRecommendation,
} from './types'

export const STATUS_COLORS: Record<InventoryStatus, string> = {
  healthy: '#20C7B7',
  excess: '#F5A623',
  stockout: '#EF6868',
  expiry: '#78B6E5',
}

export const STATUS_LABELS: Record<InventoryStatus, string> = {
  healthy: 'Healthy stock',
  excess: 'Excess inventory',
  stockout: 'Stockout risk',
  expiry: 'Expiry / slow-moving',
}

export const CATEGORIES: Category[] = ['Beverages', 'Snacks', 'Home Care', 'Staples']

export const LOCALITIES = [
  'Naroda',
  'Gota',
  'Chandkheda',
  'Maninagar',
  'Navrangpura',
  'Vastrapur',
  'Satellite',
  'Bopal',
] as const

export const PRODUCTS = [
  { id: 'bev-500', name: 'Beverage 500 ml', unitCost: 34 },
  { id: 'bis-200', name: 'Glucose Biscuits 200 g', unitCost: 18 },
  { id: 'det-1kg', name: 'Detergent Powder 1 kg', unitCost: 96 },
  { id: 'oil-1l', name: 'Sunflower Oil 1 L', unitCost: 142 },
  { id: 'ndl-70', name: 'Instant Noodles 70 g', unitCost: 12 },
] as const

const rackCatalog: { product: string; sku: string; category: Category }[] = [
  { product: 'Beverage 500 ml', sku: 'BEV-500-CL', category: 'Beverages' },
  { product: 'Lemon Drink 250 ml', sku: 'BEV-250-LM', category: 'Beverages' },
  { product: 'Mango Nectar 1 L', sku: 'BEV-1L-MG', category: 'Beverages' },
  { product: 'Packaged Water 1 L', sku: 'BEV-1L-WT', category: 'Beverages' },
  { product: 'Energy Drink 300 ml', sku: 'BEV-300-EN', category: 'Beverages' },
  { product: 'Buttermilk 200 ml', sku: 'BEV-200-BM', category: 'Beverages' },
  { product: 'Glucose Biscuits 200 g', sku: 'SNK-200-GL', category: 'Snacks' },
  { product: 'Salted Chips 52 g', sku: 'SNK-052-SC', category: 'Snacks' },
  { product: 'Namkeen Mix 400 g', sku: 'SNK-400-NM', category: 'Snacks' },
  { product: 'Instant Noodles 70 g', sku: 'SNK-070-ND', category: 'Snacks' },
  { product: 'Cream Wafers 150 g', sku: 'SNK-150-CW', category: 'Snacks' },
  { product: 'Roasted Peanuts 200 g', sku: 'SNK-200-RP', category: 'Snacks' },
  { product: 'Detergent Powder 1 kg', sku: 'HC-1KG-DP', category: 'Home Care' },
  { product: 'Dishwash Bar 200 g', sku: 'HC-200-DB', category: 'Home Care' },
  { product: 'Floor Cleaner 1 L', sku: 'HC-1L-FC', category: 'Home Care' },
  { product: 'Toilet Cleaner 500 ml', sku: 'HC-500-TC', category: 'Home Care' },
  { product: 'Hand Wash 250 ml', sku: 'HC-250-HW', category: 'Home Care' },
  { product: 'Bath Soap 4x100 g', sku: 'HC-4X100-BS', category: 'Home Care' },
  { product: 'Sunflower Oil 1 L', sku: 'STP-1L-SO', category: 'Staples' },
  { product: 'Basmati Rice 5 kg', sku: 'STP-5KG-BR', category: 'Staples' },
  { product: 'Wheat Atta 10 kg', sku: 'STP-10K-WA', category: 'Staples' },
  { product: 'Toor Dal 1 kg', sku: 'STP-1KG-TD', category: 'Staples' },
  { product: 'Iodised Salt 1 kg', sku: 'STP-1KG-IS', category: 'Staples' },
  { product: 'Sugar 5 kg', sku: 'STP-5KG-SG', category: 'Staples' },
]

const statusPattern: InventoryStatus[] = [
  'stockout', 'healthy', 'healthy', 'excess', 'healthy', 'expiry',
  'healthy', 'excess', 'healthy', 'stockout', 'healthy', 'healthy',
  'healthy', 'healthy', 'excess', 'expiry', 'healthy', 'healthy',
  'excess', 'healthy', 'stockout', 'healthy', 'healthy', 'expiry',
]

const actions: Record<InventoryStatus, string[]> = {
  healthy: ['Maintain current reorder cycle', 'No action — cover within target band'],
  excess: [
    'Offer surplus to nearby participating distributors',
    'Pause next purchase order; list on network exchange',
  ],
  stockout: [
    'Request network transfer before raising a fresh PO',
    'Check nearby distributors for transferable excess',
  ],
  expiry: [
    'Prioritise FEFO dispatch; propose transfer to faster-moving locality',
    'Bundle with high-velocity SKUs before expiry window',
  ],
}

function pad(n: number) {
  return n.toString().padStart(2, '0')
}

export const RACKS: Rack[] = rackCatalog.map((item, i) => {
  const status = statusPattern[i]
  const capacity = 480
  const quantity =
    status === 'stockout' ? 18 + (i % 4) * 9 : status === 'excess' ? 430 + (i % 3) * 15 : status === 'expiry' ? 210 + (i % 5) * 10 : 220 + (i % 6) * 28
  const coverDays =
    status === 'stockout' ? 1 + (i % 3) : status === 'excess' ? 48 + (i % 4) * 6 : status === 'expiry' ? 34 + (i % 3) * 4 : 12 + (i % 5) * 2
  const month = status === 'expiry' ? 1 + (i % 2) : 4 + (i % 8)
  return {
    id: `R-${String.fromCharCode(65 + Math.floor(i / 6))}${pad((i % 6) + 1)}`,
    aisle: Math.floor(i / 6),
    slot: i % 6,
    ...item,
    quantity,
    capacity,
    batch: `B${2026}${pad((i * 7) % 12 + 1)}-${(4100 + i * 37).toString(36).toUpperCase()}`,
    coverDays,
    expiry: `${pad(((i * 5) % 27) + 1)} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][(month - 1) % 12]} 2027`,
    status,
    action: actions[status][i % 2],
  }
})

// Ahmedabad cluster layout (local disc coordinates, radius ≈ 2.4)
export const CLUSTER_NODES: NetworkNode[] = [
  { id: 'ss-ahd', name: 'Ahmedabad Super-Stockist', role: 'super-stockist', locality: 'Navrangpura', position: [0, 0], stockNote: 'Regional buffer · 12 SKUs' },
  { id: 'dist-a', name: 'Distributor A', role: 'distributor', locality: 'Naroda', position: [1.75, -0.55], stockNote: '300 excess units · Beverage 500 ml' },
  { id: 'dist-b', name: 'Distributor B', role: 'distributor', locality: 'Satellite', position: [-1.75, 0.45], stockNote: '200 unit shortage · Beverage 500 ml' },
  { id: 'dist-c', name: 'Distributor C', role: 'distributor', locality: 'Chandkheda', position: [0.2, -1.85], stockNote: 'Balanced cover · 14 days' },
  { id: 'dist-d', name: 'Distributor D', role: 'distributor', locality: 'Maninagar', position: [0.55, 1.8], stockNote: 'Slow-moving detergent · 41 days' },
  { id: 'wh-1', name: 'Gota Wholesale', role: 'wholesaler', locality: 'Gota', position: [-0.95, -1.45] },
  { id: 'wh-2', name: 'Bopal Wholesale', role: 'wholesaler', locality: 'Bopal', position: [-2.05, 1.35] },
  { id: 'wh-3', name: 'Vastrapur Wholesale', role: 'wholesaler', locality: 'Vastrapur', position: [-0.8, 0.95] },
  { id: 'rt-1', name: 'Retailer · Naroda GIDC', role: 'retailer', locality: 'Naroda', position: [2.25, -1.15] },
  { id: 'rt-2', name: 'Retailer · Krishnanagar', role: 'retailer', locality: 'Naroda', position: [2.15, 0.15] },
  { id: 'rt-3', name: 'Retailer · Jodhpur Gam', role: 'retailer', locality: 'Satellite', position: [-2.25, -0.25] },
  { id: 'rt-4', name: 'Retailer · Prahlad Nagar', role: 'retailer', locality: 'Satellite', position: [-1.45, 1.05] },
  { id: 'rt-5', name: 'Retailer · Motera', role: 'retailer', locality: 'Chandkheda', position: [0.85, -2.05] },
  { id: 'rt-6', name: 'Retailer · Isanpur', role: 'retailer', locality: 'Maninagar', position: [1.15, 1.95] },
  { id: 'rt-7', name: 'Retailer · Shilaj', role: 'retailer', locality: 'Bopal', position: [-2.3, 1.85] },
  { id: 'rt-8', name: 'Retailer · Science City', role: 'retailer', locality: 'Gota', position: [-1.35, -1.95] },
]

export const CLUSTER_EDGES: [string, string][] = [
  ['ss-ahd', 'dist-a'], ['ss-ahd', 'dist-b'], ['ss-ahd', 'dist-c'], ['ss-ahd', 'dist-d'],
  ['dist-c', 'wh-1'], ['dist-b', 'wh-2'], ['dist-b', 'wh-3'],
  ['dist-a', 'rt-1'], ['dist-a', 'rt-2'], ['dist-b', 'rt-3'], ['wh-3', 'rt-4'],
  ['dist-c', 'rt-5'], ['dist-d', 'rt-6'], ['wh-2', 'rt-7'], ['wh-1', 'rt-8'],
]

export const NATIONAL_SOURCES = [
  { city: 'Mumbai', role: 'manufacturer' as const, label: 'Beverage plant · Mumbai' },
  { city: 'Pune', role: 'manufacturer' as const, label: 'Snacks plant · Pune' },
  { city: 'Delhi', role: 'manufacturer' as const, label: 'Home care plant · Delhi NCR' },
  { city: 'Indore', role: 'manufacturer' as const, label: 'Staples mill · Indore' },
  { city: 'Vadodara', role: 'super-stockist' as const, label: 'Super-stockist · Vadodara' },
  { city: 'Jaipur', role: 'super-stockist' as const, label: 'Super-stockist · Jaipur' },
]

export const ROLE_COLORS: Record<string, string> = {
  manufacturer: '#78B6E5',
  'super-stockist': '#42E8DC',
  distributor: '#20C7B7',
  wholesaler: '#94A3B8',
  retailer: '#94A3B8',
}

export const PRIMARY_TRANSFER: TransferRecommendation = {
  id: 'TR-2026-0418',
  product: 'Beverage 500 ml',
  sourceId: 'dist-a',
  source: 'Distributor A · Naroda',
  destinationId: 'dist-b',
  destination: 'Distributor B · Satellite',
  availableExcess: 300,
  required: 200,
  transferQty: 200,
  distanceKm: 22.4,
  transportCost: 1450,
  etaHours: 3.5,
  reserveAfterTransfer: 100,
  reserveCoverDays: 9,
  reservePolicyDays: 7,
  purchaseAvoided: 6800,
  status: 'awaiting',
  source_type: 'illustrative',
}

export const RISK_SIGNALS: RiskSignal[] = [
  { id: 'rk-1', sku: 'BEV-500-CL', product: 'Beverage 500 ml', location: 'Distributor B · Satellite', category: 'stockout', evidence: ['Cover fell from 9 to 2 days in a week', 'Heatwave forecast: 43°C for 5 days', 'Replenishment lead time 4 days'], confidence: 0.87, impact: 58000, action: 'Request 200 units from Distributor A before raising a PO', angle: 0.4, radius: 0.72 },
  { id: 'rk-2', sku: 'SNK-070-ND', product: 'Instant Noodles 70 g', location: 'Gota Wholesale', category: 'stockout', evidence: ['Sell-through up 31% vs. 4-week average', 'Open PO delayed at supplier'], confidence: 0.74, impact: 21500, action: 'Split order: 60% network transfer, 40% fresh PO', angle: 1.35, radius: 0.48 },
  { id: 'rk-3', sku: 'STP-1KG-TD', product: 'Toor Dal 1 kg', location: 'Distributor C · Chandkheda', category: 'stockout', evidence: ['Price-driven demand spike in Chandkheda', 'Safety stock below policy'], confidence: 0.69, impact: 34200, action: 'Raise priority replenishment; check super-stockist buffer', angle: 2.15, radius: 0.85 },
  { id: 'rk-4', sku: 'HC-1KG-DP', product: 'Detergent Powder 1 kg', location: 'Distributor D · Maninagar', category: 'overstock', evidence: ['41 days of cover vs. 18-day target', 'Promotion ended; velocity down 22%'], confidence: 0.91, impact: 186000, action: 'List 420 units on network exchange for Bopal & Gota', angle: 2.9, radius: 0.62 },
  { id: 'rk-5', sku: 'STP-1L-SO', product: 'Sunflower Oil 1 L', location: 'Distributor A · Naroda', category: 'overstock', evidence: ['Bulk purchase ahead of price increase', '52 days of cover'], confidence: 0.83, impact: 241000, action: 'Hold next two POs; offer transfer to Satellite cluster', angle: 3.7, radius: 0.36 },
  { id: 'rk-6', sku: 'BEV-500-CL', product: 'Beverage 500 ml', location: 'Distributor A · Naroda', category: 'overstock', evidence: ['300 units above 9-day target cover', 'Nearby shortage detected at Distributor B'], confidence: 0.88, impact: 10200, action: 'Approve transfer TR-2026-0418 to Distributor B', angle: 4.25, radius: 0.8 },
  { id: 'rk-7', sku: 'BEV-200-BM', product: 'Buttermilk 200 ml', location: 'Bopal Wholesale', category: 'expiry', evidence: ['Shelf life 11 days remaining', 'Velocity in Bopal 0.6× of Naroda'], confidence: 0.79, impact: 14800, action: 'Transfer to Naroda retailers with FEFO dispatch', angle: 4.95, radius: 0.55 },
  { id: 'rk-8', sku: 'HC-500-TC', product: 'Toilet Cleaner 500 ml', location: 'Vastrapur Wholesale', category: 'expiry', evidence: ['Batch B202601 nearing 60-day expiry window', 'Slow-moving for 6 weeks'], confidence: 0.66, impact: 9600, action: 'Bundle with fast movers; propose retailer promotion', angle: 5.6, radius: 0.74 },
  { id: 'rk-9', sku: 'SNK-150-CW', product: 'Cream Wafers 150 g', location: 'Distributor C · Chandkheda', category: 'expiry', evidence: ['Humidity exposure flagged at warehouse', '28 days to best-before'], confidence: 0.61, impact: 7400, action: 'Prioritise dispatch to Motera retailers', angle: 6.05, radius: 0.3 },
]

export const RISK_META = {
  stockout: { label: 'Stockout risk', color: '#EF6868', description: 'Products may run out before replenishment arrives.' },
  overstock: { label: 'Overstock risk', color: '#F5A623', description: 'Excess inventory blocks working capital.' },
  expiry: { label: 'Expiry risk', color: '#78B6E5', description: 'Slow-moving inventory may expire before being sold.' },
} as const

export const FINANCIAL_CARDS = [
  { label: 'Capital blocked in excess stock', value: '₹18.4 L', delta: '+6.2% MoM', tone: 'amber' },
  { label: 'Estimated lost-sales exposure', value: '₹4.6 L', delta: 'next 14 days', tone: 'coral' },
  { label: 'Expiry-related inventory risk', value: '₹1.9 L', delta: '3 batches < 30 days', tone: 'ice' },
  { label: 'Potential savings from transfers', value: '₹2.7 L', delta: '11 feasible transfers', tone: 'teal' },
  { label: 'Expected purchase expenditure', value: '₹32.1 L', delta: 'next 30 days', tone: 'neutral' },
  { label: 'Working capital required', value: '₹27.5 L', delta: 'after transfers', tone: 'neutral' },
] as const

export const TWIN_WAREHOUSES = [
  { id: 'w-naroda', name: 'Naroda DC', position: [2.6, 0, -0.6] as [number, number, number], level: 0.82 },
  { id: 'w-satellite', name: 'Satellite DC', position: [-2.6, 0, -0.4] as [number, number, number], level: 0.34 },
  { id: 'w-chandkheda', name: 'Chandkheda DC', position: [0.2, 0, -2.6] as [number, number, number], level: 0.6 },
  { id: 'w-maninagar', name: 'Maninagar DC', position: [0.8, 0, 2.4] as [number, number, number], level: 0.71 },
  { id: 'w-supplier', name: 'Supplier · Vadodara', position: [-1.6, 0, 2.6] as [number, number, number], level: 0.9 },
]

export const TWIN_LINKS: [string, string][] = [
  ['w-supplier', 'w-satellite'],
  ['w-supplier', 'w-maninagar'],
  ['w-supplier', 'w-chandkheda'],
  ['w-naroda', 'w-chandkheda'],
  ['w-maninagar', 'w-naroda'],
  ['w-chandkheda', 'w-satellite'],
]

export const SCENARIOS: Scenario[] = [
  {
    id: 'demand-40',
    title: 'Demand increases by 40%',
    short: '+40% demand',
    affected: ['w-satellite', 'w-chandkheda'],
    flowFactor: 1.8,
    narrative: 'A heatwave-driven 40% demand surge drains Satellite and Chandkheda first. Network transfers from Naroda absorb 62% of the gap before fresh procurement is needed.',
    metrics: [
      { label: 'Fill rate', baseline: '96.2%', simulated: '88.4%', tone: 'bad' },
      { label: 'SKUs at stockout risk', baseline: '3', simulated: '11', tone: 'bad' },
      { label: 'Avg. delivery time', baseline: '18 h', simulated: '22 h', tone: 'bad' },
      { label: 'Working capital', baseline: '₹27.5 L', simulated: '₹31.2 L', tone: 'neutral' },
    ],
  },
  {
    id: 'delay-5',
    title: 'Supplier delivery delayed by five days',
    short: 'Supplier +5 days',
    affected: ['w-supplier', 'w-maninagar', 'w-satellite'],
    flowFactor: 0.35,
    narrative: 'Inbound flow from Vadodara slows sharply. Maninagar and Satellite fall below safety cover on day 3; rebalancing from Naroda delays the first stockout by four days.',
    metrics: [
      { label: 'Fill rate', baseline: '96.2%', simulated: '91.0%', tone: 'bad' },
      { label: 'SKUs at stockout risk', baseline: '3', simulated: '8', tone: 'bad' },
      { label: 'Avg. delivery time', baseline: '18 h', simulated: '29 h', tone: 'bad' },
      { label: 'Working capital', baseline: '₹27.5 L', simulated: '₹25.9 L', tone: 'good' },
    ],
  },
  {
    id: 'critical-out',
    title: 'A warehouse runs out of a critical product',
    short: 'Critical stockout',
    affected: ['w-chandkheda'],
    flowFactor: 1.2,
    narrative: 'Chandkheda runs out of Toor Dal 1 kg. Two neighbouring DCs hold transferable excess; a 140-unit transfer restores 11 days of cover within 5 hours.',
    metrics: [
      { label: 'Fill rate', baseline: '96.2%', simulated: '93.7%', tone: 'bad' },
      { label: 'SKUs at stockout risk', baseline: '3', simulated: '4', tone: 'neutral' },
      { label: 'Avg. delivery time', baseline: '18 h', simulated: '19 h', tone: 'neutral' },
      { label: 'Working capital', baseline: '₹27.5 L', simulated: '₹27.6 L', tone: 'neutral' },
    ],
  },
  {
    id: 'transfer',
    title: 'Stock is transferred to another location',
    short: 'Naroda → Satellite',
    affected: ['w-naroda', 'w-satellite'],
    flowFactor: 1.4,
    narrative: 'Moving 200 units of Beverage 500 ml from Naroda to Satellite avoids a ₹6,800 purchase order and lifts Satellite’s cover from 2 to 8 days while Naroda keeps a 9-day reserve.',
    metrics: [
      { label: 'Fill rate', baseline: '96.2%', simulated: '97.8%', tone: 'good' },
      { label: 'SKUs at stockout risk', baseline: '3', simulated: '2', tone: 'good' },
      { label: 'Avg. delivery time', baseline: '18 h', simulated: '17 h', tone: 'good' },
      { label: 'Working capital', baseline: '₹27.5 L', simulated: '₹26.8 L', tone: 'good' },
    ],
  },
    {
    id: 'reorder',
    title: 'Increase stock through reorder',
    short: 'Reorder stock',
    affected: ['w-naroda'],
    flowFactor: 1.2,
    narrative: 'Simulate a fresh purchase order to cover projected demand and maintain safety stock.',
    metrics: [
      { label: 'Fill rate', baseline: '0%', simulated: '100%', tone: 'good' },
      { label: 'Projected shortage', baseline: '168 u', simulated: '0 u', tone: 'good' },
      { label: 'Procurement cost', baseline: '₹0', simulated: '₹32,000', tone: 'neutral' },
      { label: 'Excess stock', baseline: '0 u', simulated: '48 u', tone: 'neutral' },
    ],
  },
]

export function formatINR(value: number) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(value)
}

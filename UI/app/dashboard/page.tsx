import type { Metadata } from 'next'
import { DashboardShell } from '@/components/dashboard/dashboard-shell'

export const metadata: Metadata = {
  title: 'Dashboard — STOCKPULSE AI',
  description: 'Distributor intelligence dashboard: inventory health, demand forecasts, risk alerts and network transfers.',
}

export default function DashboardPage() {
  return <DashboardShell />
}

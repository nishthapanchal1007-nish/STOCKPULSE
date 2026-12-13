import { SiteNav } from '@/components/site/site-nav'
import { Hero } from '@/components/site/hero'
import { Pillars } from '@/components/site/pillars'
import { WarehouseSection } from '@/components/site/warehouse-section'
import { NetworkSection } from '@/components/site/network-section'
import { ForecastingSection } from '@/components/site/forecasting-section'
import { RiskRadarSection } from '@/components/site/risk-radar-section'
import { SimulatorSection } from '@/components/site/simulator-section'
import { RecommendationSection } from '@/components/site/recommendation-section'
import { SiteFooter } from '@/components/site/site-footer'

export default function HomePage() {
  return (
    <>
      <SiteNav />
      <main>
        <Hero />
        <Pillars />
        <WarehouseSection />
        <NetworkSection />
        <ForecastingSection />
        <RiskRadarSection />
        <SimulatorSection />
        <RecommendationSection />
      </main>
      <SiteFooter />
    </>
  )
}

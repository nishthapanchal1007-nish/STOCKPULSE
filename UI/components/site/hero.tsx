'use client'

import dynamic from 'next/dynamic'
import Link from 'next/link'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowRight, Boxes, Cpu, ShieldAlert, Shuffle, TrendingUp } from 'lucide-react'
import { useEffect, useState } from 'react'
import { SceneFrame } from '@/components/shared/scene-frame'

const DistributionNetworkHero = dynamic(() => import('@/components/three/distribution-network-hero'), { ssr: false })

const PILLARS = [
  { icon: TrendingUp, title: 'Predict', text: 'Demand intelligence.' },
  { icon: ShieldAlert, title: 'Prevent', text: 'Inventory risk detection.' },
  { icon: Shuffle, title: 'Rebalance', text: 'Intelligent stock redistribution.' },
]

function DistributionFallback() {
  return (
    <div className="flex size-full items-center justify-center p-4">
      <div className="glass glow-border flex w-full max-w-md flex-col gap-4 rounded-xl p-5">
        <div className="flex items-center justify-between">
          <span className="eyebrow flex items-center gap-2">
            <Cpu className="size-3.5 text-cyan" aria-hidden="true" />
            StockPulse AI Distribution Network
          </span>
          <span className="rounded-full border border-teal/40 bg-teal/15 px-2 py-0.5 font-heading text-[10px] uppercase tracking-[0.16em] text-cyan">
            200 Units Match
          </span>
        </div>
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3">
          <div className="rounded-lg border border-amber/35 bg-card/80 p-3">
            <p className="font-heading text-[10px] uppercase tracking-[0.16em] text-amber">Distributor A · Naroda</p>
            <p className="mt-1 font-heading text-sm font-semibold text-foreground">300 excess units</p>
          </div>
          <div className="flex flex-col items-center gap-1 text-teal">
            <ArrowRight className="size-5" aria-hidden="true" />
            <span className="font-heading text-[9px] uppercase tracking-[0.16em] text-cyan">200 units</span>
          </div>
          <div className="rounded-lg border border-coral/35 bg-card/80 p-3">
            <p className="font-heading text-[10px] uppercase tracking-[0.16em] text-coral">Distributor B · Satellite</p>
            <p className="mt-1 font-heading text-sm font-semibold text-foreground">200 units shortage</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="rounded-lg border border-border bg-background/60 p-2.5">
            <span className="font-heading text-[10px] uppercase tracking-[0.16em] text-teal">Distributor C · Chandkheda</span>
            <p className="mt-0.5 text-muted-foreground">Balanced stock</p>
          </div>
          <div className="rounded-lg border border-border bg-background/60 p-2.5">
            <span className="font-heading text-[10px] uppercase tracking-[0.16em] text-ice">Distributor D · Maninagar</span>
            <p className="mt-0.5 text-muted-foreground">Slow-moving stock</p>
          </div>
        </div>
        <div className="flex items-center justify-between border-t border-border pt-3 text-xs text-muted-foreground">
          <span className="flex items-center gap-1.5">
            <Boxes className="size-3.5 text-teal" aria-hidden="true" />
            AI Recommended Transfer
          </span>
          <span className="font-heading font-semibold text-foreground tabular">₹6,800 avoided</span>
        </div>
      </div>
    </div>
  )
}

export function Hero() {
  const reduce = useReducedMotion() ?? false
  const [compact, setCompact] = useState(false)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 767px)')
    const update = () => setCompact(mq.matches)
    update()
    mq.addEventListener('change', update)
    return () => mq.removeEventListener('change', update)
  }, [])

  const item = {
    hidden: reduce ? {} : { opacity: 0, y: 24 },
    show: { opacity: 1, y: 0, transition: { duration: 0.8, ease: [0.22, 1, 0.36, 1] as const } },
  }

  return (
    <section id="home" className="relative isolate overflow-hidden">
      <div className="grid-bg absolute inset-0 -z-10 [mask-image:radial-gradient(ellipse_at_60%_45%,black_20%,transparent_75%)]" aria-hidden="true" />
      <div className="mx-auto grid min-h-svh max-w-7xl items-center gap-6 px-5 pt-28 pb-16 md:px-8 lg:grid-cols-[1fr_1.1fr] lg:pt-20 lg:pb-0">
        <motion.div
          initial="hidden"
          animate="show"
          variants={{ show: { transition: { staggerChildren: 0.12, delayChildren: 0.15 } } }}
          className="relative z-10 flex flex-col gap-7"
        >
          <motion.span variants={item} className="eyebrow">
            AI × Supply Chain × Distribution
          </motion.span>
          <motion.h1 variants={item} className="text-balance text-4xl font-semibold leading-[1.05] text-foreground sm:text-5xl xl:text-[4.25rem]">
            The <span className="text-cyan">Intelligence Network</span> for India&apos;s Supply Chain.
          </motion.h1>
          <motion.p variants={item} className="max-w-xl text-pretty text-lg leading-relaxed text-muted-foreground">
            Predict hyperlocal demand. Anticipate inventory disruptions. Connect distributors to move existing stock smarter.
          </motion.p>
          <motion.ul variants={item} className="grid max-w-xl grid-cols-3 gap-px overflow-hidden rounded-lg border border-border bg-border">
            {PILLARS.map((p) => (
              <li key={p.title} className="flex flex-col gap-2 bg-background/80 p-4">
                <p.icon className="size-4 text-teal" aria-hidden="true" />
                <span className="font-heading text-sm font-semibold uppercase tracking-[0.16em] text-foreground">{p.title}</span>
                <span className="text-xs leading-relaxed text-muted-foreground">{p.text}</span>
              </li>
            ))}
          </motion.ul>
          <motion.div variants={item} className="flex flex-wrap items-center gap-3">
            <a
              href="#intelligence"
              className="group inline-flex items-center gap-2 rounded-md bg-teal px-5 py-3 text-sm font-medium text-primary-foreground shadow-[0_0_30px_-8px_var(--teal)] transition-all hover:bg-cyan"
            >
              Explore Intelligence
              <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
            </a>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-md border border-border bg-card/60 px-5 py-3 text-sm font-medium text-foreground transition-colors hover:border-teal/50"
            >
              Launch Dashboard
            </Link>
          </motion.div>
        </motion.div>

        <motion.div
          initial={reduce ? false : { opacity: 0, scale: 0.94 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 1.4, ease: [0.22, 1, 0.36, 1] }}
          className="relative -mx-5 h-[440px] sm:h-[540px] lg:mx-0 lg:h-[720px]"
        >
          <SceneFrame label="Interactive 3D smart distribution network showing AI stock transfer between warehouses" className="size-full" fallback={<DistributionFallback />}>
            {(active) => <DistributionNetworkHero active={active} reduced={reduce} compact={compact} />}
          </SceneFrame>
        </motion.div>
      </div>
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-32 bg-gradient-to-b from-transparent to-background" aria-hidden="true" />
    </section>
  )
}

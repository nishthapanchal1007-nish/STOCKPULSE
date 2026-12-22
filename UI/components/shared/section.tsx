'use client'

import { motion, useReducedMotion } from 'framer-motion'
import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

export function SectionHeading({
  eyebrow,
  title,
  description,
  align = 'left',
  className,
}: {
  eyebrow: string
  title: ReactNode
  description?: ReactNode
  align?: 'left' | 'center'
  className?: string
}) {
  const reduce = useReducedMotion()
  return (
    <motion.div
      initial={reduce ? false : { opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-80px' }}
      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
      className={cn('flex max-w-3xl flex-col gap-4', align === 'center' && 'mx-auto items-center text-center', className)}
    >
      <span className="eyebrow">{eyebrow}</span>
      <h2 className="text-balance text-3xl font-semibold leading-tight text-foreground md:text-5xl">{title}</h2>
      {description && <p className="text-pretty text-base leading-relaxed text-muted-foreground md:text-lg">{description}</p>}
    </motion.div>
  )
}

export function IllustrativeBadge({ className, children = 'Illustrative demo data' }: { className?: string; children?: ReactNode }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-sm border border-amber/30 bg-amber/10 px-2 py-0.5 font-heading text-[10px] font-medium uppercase tracking-[0.16em] text-amber',
        className,
      )}
    >
      <span className="size-1.5 rounded-full bg-amber" aria-hidden="true" />
      {children}
    </span>
  )
}

export function Reveal({ children, delay = 0, className }: { children: ReactNode; delay?: number; className?: string }) {
  const reduce = useReducedMotion()
  return (
    <motion.div
      initial={reduce ? false : { opacity: 0, y: 28 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function StaticSceneFallback({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="grid-bg flex size-full flex-col items-center justify-center gap-3 rounded-lg border border-border bg-surface/60 p-6 text-center">
      <span className="eyebrow">3D view unavailable</span>
      <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">
        {title} needs WebGL. Showing a simplified view instead.
      </p>
      {children}
    </div>
  )
}

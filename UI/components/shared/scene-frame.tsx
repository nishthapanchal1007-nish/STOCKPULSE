'use client'

import { useEffect, useRef, useState, type ReactNode } from 'react'
import { cn } from '@/lib/utils'

function detectWebGL() {
  try {
    const canvas = document.createElement('canvas')
    return Boolean(canvas.getContext('webgl2') || canvas.getContext('webgl'))
  } catch {
    return false
  }
}

interface SceneFrameProps {
  className?: string
  children: (active: boolean) => ReactNode
  fallback: ReactNode
  label: string
}

/**
 * Mounts a WebGL scene only once it approaches the viewport, pauses its render loop
 * when it scrolls away, and renders a static fallback when WebGL is unavailable.
 */
export function SceneFrame({ className, children, fallback, label }: SceneFrameProps) {
  const ref = useRef<HTMLDivElement>(null)
  const [mounted, setMounted] = useState(false)
  const [active, setActive] = useState(false)
  const [webgl, setWebgl] = useState<boolean | null>(null)

  useEffect(() => {
    setWebgl(detectWebGL())
    const el = ref.current
    if (!el) return
    const observer = new IntersectionObserver(
      ([entry]) => {
        setActive(entry.isIntersecting)
        if (entry.isIntersecting) setMounted(true)
      },
      { rootMargin: '200px 0px' },
    )
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  return (
    <div ref={ref} className={cn('relative', className)} role="img" aria-label={label}>
      {webgl === false ? fallback : mounted ? children(active) : fallback}
    </div>
  )
}

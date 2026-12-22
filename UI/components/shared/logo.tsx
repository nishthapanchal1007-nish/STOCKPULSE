import Link from 'next/link'
import { cn } from '@/lib/utils'

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cn('size-7', className)} aria-hidden="true">
      <circle cx="16" cy="16" r="14.5" fill="none" stroke="var(--teal)" strokeOpacity="0.35" />
      <circle cx="16" cy="16" r="14.5" fill="none" stroke="var(--cyan)" strokeWidth="1.2" strokeDasharray="6 85" className="origin-center animate-[spin_6s_linear_infinite]" />
      <path d="M5 17h5l2.5-6 4 11 3-8 1.8 3H27" fill="none" stroke="var(--cyan)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="12.5" cy="11" r="1.4" fill="var(--teal)" />
      <circle cx="19.5" cy="14" r="1.4" fill="var(--amber)" />
    </svg>
  )
}

export function Logo({ href = '/', className }: { href?: string; className?: string }) {
  return (
    <Link href={href} className={cn('flex items-center gap-2.5', className)} aria-label="STOCKPULSE AI home">
      <LogoMark />
      <span className="font-heading text-[15px] font-semibold tracking-[0.14em] text-foreground">
        STOCKPULSE<span className="text-teal"> AI</span>
      </span>
    </Link>
  )
}

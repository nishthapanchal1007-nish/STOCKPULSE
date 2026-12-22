import Link from 'next/link'
import { Logo } from '@/components/shared/logo'

const LINKS = [
  { label: 'Platform', href: '/dashboard' },
  { label: 'Intelligence', href: '/#intelligence' },
  { label: '3D Warehouse', href: '/#warehouse' },
  { label: 'Network Exchange', href: '/#network' },
  { label: 'About Us', href: '/#about' },
  { label: 'Contact', href: 'mailto:hello@stockpulse.ai' },
  { label: 'Privacy Policy', href: '/#privacy' },
]

export function SiteFooter() {
  return (
    <footer id="about" className="relative border-t border-border bg-surface/40">
      <div className="mx-auto flex max-w-7xl flex-col gap-12 px-5 py-16 md:px-8">
        <div className="flex flex-col justify-between gap-10 md:flex-row">
          <div className="flex max-w-sm flex-col gap-4">
            <Logo />
            <p className="text-pretty text-sm leading-relaxed text-muted-foreground">&ldquo;The Intelligence Network for India&apos;s Supply Chain.&rdquo;</p>
          </div>
          <nav aria-label="Footer">
            <ul className="grid grid-cols-2 gap-x-12 gap-y-3 sm:grid-cols-3">
              {LINKS.map((l) => (
                <li key={l.label}>
                  <Link href={l.href} className="text-sm text-muted-foreground transition-colors hover:text-foreground">
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </div>
        <p className="font-heading text-2xl font-semibold leading-tight text-foreground md:text-4xl">
          Predict Demand. <span className="text-muted-foreground">Prevent Losses.</span> <span className="text-cyan">Rebalance Inventory.</span>
        </p>
        <div id="privacy" className="flex flex-col justify-between gap-3 border-t border-border pt-6 text-xs text-muted-foreground md:flex-row">
          <span>© 2026 StockPulse AI. Built in Ahmedabad.</span>
          <span>All figures on this site are illustrative demo data, not live predictions.</span>
        </div>
      </div>
    </footer>
  )
}

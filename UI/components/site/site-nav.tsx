'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { Menu } from 'lucide-react'
import { Logo } from '@/components/shared/logo'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { useAuth } from '@/lib/auth'
import { cn } from '@/lib/utils'

export const NAV_LINKS = [
  { href: '#home', label: 'Home' },
  { href: '#intelligence', label: 'Intelligence' },
  { href: '#warehouse', label: '3D Warehouse' },
  { href: '#network', label: 'Network' },
  { href: '#forecasting', label: 'Forecasting' },
  { href: '#risk-radar', label: 'Risk Radar' },
]

export function SiteNav() {
  const { user, logout } = useAuth()
  const [scrolled, setScrolled] = useState(false)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  return (
    <header
      className={cn(
        'fixed inset-x-0 top-0 z-50 transition-all duration-300',
        scrolled ? 'glass border-x-0 border-t-0 py-3' : 'border-b border-transparent py-5',
      )}
    >
      <nav className="mx-auto flex max-w-7xl items-center justify-between gap-6 px-5 md:px-8" aria-label="Main">
        <Logo />
        <ul className="hidden items-center gap-1 lg:flex">
          {NAV_LINKS.map((l) => (
            <li key={l.href}>
              <a
                href={l.href}
                className="rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:text-foreground"
              >
                {l.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="hidden items-center gap-2 lg:flex">
          {user ? (
            <button
              type="button"
              onClick={() => void logout()}
              className="rounded-md px-3 py-2 text-sm text-foreground/90 transition-colors hover:text-cyan"
            >
              Sign Out ({user.full_name.split(' ')[0]})
            </button>
          ) : (
            <Link href="/login" className="rounded-md px-3 py-2 text-sm text-foreground/90 transition-colors hover:text-cyan">
              Sign In
            </Link>
          )}
          <Link
            href="/dashboard"
            className="rounded-md bg-teal px-4 py-2 text-sm font-medium text-primary-foreground shadow-[0_0_24px_-6px_var(--teal)] transition-all hover:bg-cyan hover:shadow-[0_0_32px_-4px_var(--cyan)]"
          >
            Launch Dashboard
          </Link>
        </div>
        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger className="rounded-md border border-border p-2 text-foreground lg:hidden" aria-label="Open menu">
            <Menu className="size-5" />
          </SheetTrigger>
          <SheetContent side="right" className="w-72 border-border bg-background">
            <SheetHeader>
              <SheetTitle className="font-heading tracking-[0.14em]">STOCKPULSE AI</SheetTitle>
            </SheetHeader>
            <ul className="flex flex-col gap-1 px-4">
              {NAV_LINKS.map((l) => (
                <li key={l.href}>
                  <a href={l.href} onClick={() => setOpen(false)} className="block rounded-md px-3 py-3 text-base text-foreground/90 hover:bg-muted">
                    {l.label}
                  </a>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex flex-col gap-2 px-4">
              {user ? (
                <button
                  type="button"
                  onClick={() => {
                    void logout()
                    setOpen(false)
                  }}
                  className="rounded-md border border-border px-4 py-3 text-center text-sm"
                >
                  Sign Out ({user.full_name.split(' ')[0]})
                </button>
              ) : (
                <Link href="/login" onClick={() => setOpen(false)} className="rounded-md border border-border px-4 py-3 text-center text-sm">
                  Sign In
                </Link>
              )}
              <Link href="/dashboard" onClick={() => setOpen(false)} className="rounded-md bg-teal px-4 py-3 text-center text-sm font-medium text-primary-foreground">
                Launch Dashboard
              </Link>
            </div>
          </SheetContent>
        </Sheet>
      </nav>
    </header>
  )
}

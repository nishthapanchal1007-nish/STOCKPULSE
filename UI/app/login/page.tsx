'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { ArrowLeft, KeyRound, Loader2, LogIn, ShieldCheck, UserPlus } from 'lucide-react'
import { toast } from 'sonner'
import { Logo } from '@/components/shared/logo'
import { authApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { cn } from '@/lib/utils'

type Mode = 'login' | 'register' | 'reset'

const DEMO_ACCOUNTS = [
  { label: 'Distributor A · Naroda', email: 'dist-a@stockpulse.ai', pass: 'Demo@1234', badge: '300 Excess' },
  { label: 'Distributor B · Satellite', email: 'dist-b@stockpulse.ai', pass: 'Demo@1234', badge: '200 Shortage' },
  { label: 'Admin (All Tenants)', email: 'admin@stockpulse.ai', pass: 'Admin@1234', badge: 'Admin' },
]

export default function LoginPage() {
  const router = useRouter()
  const { login, register } = useAuth()
  const [mode, setMode] = useState<Mode>('login')
  const [busy, setBusy] = useState(false)

  // Login state
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  // Register state
  const [fullName, setFullName] = useState('')
<<<<<<< HEAD
  const [distributorName, setDistributorName] = useState('')
  const [locality, setLocality] = useState('Naroda')
=======
  const [role, setRole] = useState<'distributor' | 'warehouse_manager'>('distributor')
  const [distributorName, setDistributorName] = useState('')
  const [locality, setLocality] = useState('Naroda')
  const [distributorId, setDistributorId] = useState('1')
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

  // Reset password state
  const [resetEmail, setResetEmail] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [devTokenNotice, setDevTokenNotice] = useState<string | null>(null)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      const user = await login(email.trim(), password)
      toast.success(`Welcome back, ${user.full_name}`)
      router.push('/dashboard')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  const handleQuickDemo = async (demoEmail: string, demoPass: string) => {
    setBusy(true)
    try {
      const user = await login(demoEmail, demoPass)
      toast.success(`Signed in as ${user.full_name}`)
      router.push('/dashboard')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Unable to connect to backend API')
    } finally {
      setBusy(false)
    }
  }

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    if (password.length < 8) {
      toast.error('Password must be at least 8 characters.')
      return
    }
    setBusy(true)
    try {
      const user = await register({
        email: email.trim(),
        password,
        full_name: fullName.trim(),
<<<<<<< HEAD
        role: 'distributor',
        distributor_name: distributorName.trim() || undefined,
        locality,
=======
        role,
        distributor_name: role === 'distributor' ? distributorName.trim() || undefined : undefined,
        locality,
        distributor_id: role === 'warehouse_manager' ? Number(distributorId) || 1 : undefined,
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
      })
      toast.success(`Account created for ${user.full_name}`)
      router.push('/dashboard')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setBusy(false)
    }
  }

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      const res = await authApi.forgotPassword(resetEmail.trim())
      toast.success(res.message)
      if (res.dev_reset_token) {
        setDevTokenNotice(res.dev_reset_token)
        setResetToken(res.dev_reset_token)
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to request reset token')
    } finally {
      setBusy(false)
    }
  }

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault()
    if (newPassword.length < 8) {
      toast.error('New password must be at least 8 characters.')
      return
    }
    setBusy(true)
    try {
      const res = await authApi.resetPassword(resetToken.trim(), newPassword)
      toast.success(res.message)
      setDevTokenNotice(null)
      setMode('login')
      setEmail(resetEmail)
      setPassword('')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Password reset failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="relative flex min-h-dvh flex-col justify-center bg-background px-5 py-12">
      <div className="grid-bg pointer-events-none absolute inset-0 -z-10 opacity-40" aria-hidden="true" />
      <div className="mx-auto flex w-full max-w-md flex-col gap-6">
        <div className="flex items-center justify-between">
          <Logo />
          <Link href="/" className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground">
            <ArrowLeft className="size-3.5" aria-hidden="true" /> Back to website
          </Link>
        </div>

        <div className="glass glow-border flex flex-col gap-5 rounded-xl p-6">
          <div className="grid grid-cols-3 gap-1 rounded-lg border border-border bg-background/60 p-1">
            {[
              { id: 'login' as const, label: 'Sign In', icon: LogIn },
              { id: 'register' as const, label: 'Register', icon: UserPlus },
              { id: 'reset' as const, label: 'Reset', icon: KeyRound },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setMode(tab.id)}
                className={cn(
                  'flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-medium transition-colors',
                  mode === tab.id ? 'bg-teal text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <tab.icon className="size-3.5" aria-hidden="true" />
                {tab.label}
              </button>
            ))}
          </div>

          {mode === 'login' && (
            <form onSubmit={handleLogin} className="flex flex-col gap-4">
              <div>
                <h1 className="font-heading text-xl font-semibold text-foreground">Access your distributor workspace</h1>
                <p className="mt-1 text-xs text-muted-foreground">Tenant-isolated inventory, AI forecasts, and redistribution approvals.</p>
              </div>
              <label className="flex flex-col gap-1.5 text-xs">
                <span className="text-muted-foreground">Email</span>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="dist-a@stockpulse.ai"
                  className="rounded-md border border-border bg-background/70 px-3 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-teal focus:outline-none"
                />
              </label>
              <label className="flex flex-col gap-1.5 text-xs">
                <span className="text-muted-foreground">Password</span>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="rounded-md border border-border bg-background/70 px-3 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-teal focus:outline-none"
                />
              </label>
              <button
                type="submit"
                disabled={busy}
                className="inline-flex items-center justify-center gap-2 rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-cyan disabled:opacity-60"
              >
                {busy && <Loader2 className="size-4 animate-spin" />}
                Sign In
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form onSubmit={handleRegister} className="flex flex-col gap-3.5">
              <div>
                <h1 className="font-heading text-xl font-semibold text-foreground">Create distributor account</h1>
<<<<<<< HEAD
                <p className="mt-1 text-xs text-muted-foreground">Register a new isolated distributor workspace.</p>
=======
                <p className="mt-1 text-xs text-muted-foreground">Register a new distributor tenant or warehouse manager.</p>
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
              </div>
              <label className="flex flex-col gap-1 text-xs">
                <span className="text-muted-foreground">Full name</span>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarav Shah"
                  className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs">
                <span className="text-muted-foreground">Email</span>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ops@company.in"
                  className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                />
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label className="flex flex-col gap-1 text-xs">
<<<<<<< HEAD
                  <span className="text-muted-foreground">Distributor business name</span>
                  <input
                    type="text"
                    value={distributorName}
                    onChange={(e) => setDistributorName(e.target.value)}
                    placeholder="e.g. Navrangpura Supply Co."
                    className="rounded-md border border-border bg-background/70 px-2.5 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
=======
                  <span className="text-muted-foreground">Role</span>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as 'distributor' | 'warehouse_manager')}
                    className="rounded-md border border-border bg-background/70 px-2.5 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  >
                    <option value="distributor">Distributor</option>
                    <option value="warehouse_manager">Warehouse Manager</option>
                  </select>
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
                </label>
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">Locality</span>
                  <input
                    type="text"
                    value={locality}
                    onChange={(e) => setLocality(e.target.value)}
                    className="rounded-md border border-border bg-background/70 px-2.5 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
              </div>
<<<<<<< HEAD
=======
              {role === 'distributor' ? (
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">Distributor business name</span>
                  <input
                    type="text"
                    value={distributorName}
                    onChange={(e) => setDistributorName(e.target.value)}
                    placeholder="e.g. Navrangpura Supply Co."
                    className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
              ) : (
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">Distributor ID</span>
                  <input
                    type="number"
                    min={1}
                    value={distributorId}
                    onChange={(e) => setDistributorId(e.target.value)}
                    className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
              )}
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
              <label className="flex flex-col gap-1 text-xs">
                <span className="text-muted-foreground">Password (min 8 chars)</span>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                />
              </label>
              <button
                type="submit"
                disabled={busy}
                className="inline-flex items-center justify-center gap-2 rounded-md bg-teal px-4 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-cyan disabled:opacity-60"
              >
                {busy && <Loader2 className="size-4 animate-spin" />}
                Create Account
              </button>
            </form>
          )}

          {mode === 'reset' && (
            <div className="flex flex-col gap-4">
              <form onSubmit={handleRequestReset} className="flex flex-col gap-3">
                <h1 className="font-heading text-xl font-semibold text-foreground">Forgot / Reset Password</h1>
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">Account email</span>
                  <input
                    type="email"
                    required
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                    placeholder="dist-a@stockpulse.ai"
                    className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-md border border-teal/50 bg-teal/15 px-4 py-2 text-xs font-medium text-cyan hover:bg-teal/25"
                >
                  Generate Reset Token
                </button>
              </form>

              {devTokenNotice && (
                <div className="rounded-md border border-amber/30 bg-amber/10 p-2.5 text-[11px] text-amber">
                  Dev mode reset token generated and auto-filled below.
                </div>
              )}

              <form onSubmit={handleConfirmReset} className="flex flex-col gap-3 border-t border-border pt-3">
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">Reset token</span>
                  <input
                    type="text"
                    required
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="rounded-md border border-border bg-background/70 px-3 py-2 text-xs text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
                <label className="flex flex-col gap-1 text-xs">
                  <span className="text-muted-foreground">New password (min 8 chars)</span>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="rounded-md border border-border bg-background/70 px-3 py-2 text-sm text-foreground focus:border-teal focus:outline-none"
                  />
                </label>
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-md bg-teal px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-cyan"
                >
                  Update Password
                </button>
              </form>
            </div>
          )}

          <div className="border-t border-border pt-4">
            <p className="mb-2 flex items-center gap-1.5 font-heading text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              <ShieldCheck className="size-3.5 text-teal" aria-hidden="true" /> Instant Hackathon Demo Accounts
            </p>
            <div className="flex flex-col gap-1.5">
              {DEMO_ACCOUNTS.map((d) => (
                <button
                  key={d.email}
                  type="button"
                  disabled={busy}
                  onClick={() => handleQuickDemo(d.email, d.pass)}
                  className="flex items-center justify-between rounded-md border border-border bg-background/60 px-3 py-2 text-left text-xs transition-colors hover:border-teal/50 hover:bg-muted/40"
                >
                  <span className="font-medium text-foreground">{d.label}</span>
                  <span className="rounded border border-cyan/30 bg-cyan/10 px-1.5 py-0.5 font-heading text-[10px] text-cyan">
                    {d.badge}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

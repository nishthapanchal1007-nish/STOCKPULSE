import Link from 'next/link'
import { ArrowRight, ShieldCheck } from 'lucide-react'
import { SectionHeading } from '@/components/shared/section'
import { RecommendationPanel } from '@/components/shared/recommendation-panel'

export function RecommendationSection() {
  return (
    <section id="recommendations" className="relative py-24 md:py-32">
      <div className="mx-auto grid max-w-7xl items-start gap-12 px-5 md:px-8 lg:grid-cols-[1fr_1.25fr]">
        <div className="flex flex-col gap-8 lg:sticky lg:top-28">
          <SectionHeading
            eyebrow="AI recommendations"
            title="Explainable advice. Human decisions."
            description="Every recommendation shows its evidence, its confidence and the financial comparison against fresh procurement — then waits for you."
          />
          <ul className="flex flex-col gap-3">
            {['Evidence you can audit, not a black box', 'Network stock checked before any purchase order', 'Explicit approval for every commercial action'].map((t) => (
              <li key={t} className="flex items-center gap-3 text-sm text-foreground/85">
                <ShieldCheck className="size-4 shrink-0 text-teal" aria-hidden="true" /> {t}
              </li>
            ))}
          </ul>
          <Link href="/dashboard" className="inline-flex items-center gap-2 self-start rounded-md bg-teal px-5 py-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-cyan">
            Launch Dashboard <ArrowRight className="size-4" aria-hidden="true" />
          </Link>
        </div>
        <RecommendationPanel />
      </div>
    </section>
  )
}

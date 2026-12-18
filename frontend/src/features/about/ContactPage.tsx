import { KeyRound, Mail, ShieldAlert } from "lucide-react"
import { Link } from "react-router"
import { usePageTitle } from "@/hooks/usePageTitle"

const contactEmail = "ocaentity@gmail.com"

export function ContactPage() {
  usePageTitle("Contact ANDIKA")

  return (
    <main className="mx-auto max-w-4xl px-4 py-16 sm:py-24">
      <section className="max-w-2xl">
        <p className="text-sm font-semibold tracking-[0.18em] text-accent uppercase">
          Get in touch
        </p>
        <h1 className="mt-5 font-display text-5xl leading-tight sm:text-6xl">
          Contact ANDIKA
        </h1>
        <p className="mt-6 text-lg leading-8 text-ink-soft">
          Questions, feedback, or ideas about publishing on ANDIKA? Send us an
          email and our team will be glad to hear from you.
        </p>
        <a
          href={`mailto:${contactEmail}?subject=Contact%20ANDIKA`}
          className="mt-8 inline-flex items-center gap-3 rounded-full bg-accent px-6 py-3 font-medium text-white"
        >
          <Mail size={18} aria-hidden="true" />
          {contactEmail}
        </a>
      </section>

      <section className="mt-16 grid gap-5 md:grid-cols-2" aria-label="Contact guidance">
        <article className="rounded-3xl border border-line bg-paper-raised p-6">
          <ShieldAlert size={22} className="text-accent" aria-hidden="true" />
          <h2 className="mt-5 font-display text-2xl">Report content</h2>
          <p className="mt-3 leading-7 text-ink-soft">
            For a concern about an article or comment, use its report option so
            moderators receive the relevant context.
          </p>
          <Link to="/articles" className="mt-4 inline-block text-sm font-medium text-brand">
            Browse articles
          </Link>
        </article>
        <article className="rounded-3xl border border-line bg-paper-raised p-6">
          <KeyRound size={22} className="text-accent" aria-hidden="true" />
          <h2 className="mt-5 font-display text-2xl">Account access</h2>
          <p className="mt-3 leading-7 text-ink-soft">
            If you cannot sign in, you can request a password reset from the
            secure account recovery page.
          </p>
          <Link to="/forgot-password" className="mt-4 inline-block text-sm font-medium text-brand">
            Reset your password
          </Link>
        </article>
      </section>
    </main>
  )
}

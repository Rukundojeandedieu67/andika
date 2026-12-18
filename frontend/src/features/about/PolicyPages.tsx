import { Link } from "react-router"
import { usePageTitle } from "@/hooks/usePageTitle"

type PolicyKey = "terms" | "privacy" | "community"

const policies: Record<
  PolicyKey,
  { title: string; introduction: string; sections: Array<{ title: string; body: string }> }
> = {
  terms: {
    title: "Terms of Use",
    introduction:
      "These terms explain the basic rules for using ANDIKA to write, publish, and read articles.",
    sections: [
      {
        title: "Accounts",
        body:
          "Keep your account information accurate and protect your sign-in credentials. You are responsible for activity carried out through your account. Contact ANDIKA if you believe it has been used without your permission.",
      },
      {
        title: "Your writing",
        body:
          "You keep ownership of the writing and other material you submit. You give ANDIKA permission to store, display, and distribute that material as needed to operate the service and show your publication choices. Publishing makes an article available to readers; drafts are intended to remain private to you and authorized staff.",
      },
      {
        title: "Acceptable use",
        body:
          "Do not use ANDIKA to break the law, infringe another person's rights, interfere with the service, or abuse other people. Do not attempt to access private drafts, accounts, or administrative tools without authorization.",
      },
      {
        title: "Moderation and availability",
        body:
          "ANDIKA may review reports and restrict content or accounts that violate these terms or the Community Guidelines. We work to keep the service available, but cannot promise uninterrupted access or that every published article will remain available indefinitely.",
      },
      {
        title: "Questions",
        body:
          "For questions about these terms, contact the ANDIKA team. We may update this page when the service or its rules change.",
      },
    ],
  },
  privacy: {
    title: "Privacy",
    introduction:
      "This page summarizes the information ANDIKA uses to provide its publishing and reading features.",
    sections: [
      {
        title: "Information you provide",
        body:
          "ANDIKA stores account and profile information, articles and drafts, comments, reports, bookmarks, follows, and any author-access request you submit. Published articles and public profile details are visible according to your publication settings.",
      },
      {
        title: "Service and security data",
        body:
          "The application records operational and security information needed to authenticate accounts, protect the service, deliver notifications, and understand publishing activity. Article read events and search activity may be used for aggregate product and author analytics; read events are not a count of unique people.",
      },
      {
        title: "Authentication and providers",
        body:
          "ANDIKA uses Supabase Authentication for supported sign-in flows and may use configured infrastructure providers to host the application, database, and media. The providers and data flows depend on the deployment configuration. Authentication cookies or browser storage may be used to keep your session secure.",
      },
      {
        title: "Your choices",
        body:
          "You can update profile information in your account and manage your bookmarks and follows. To ask about access, correction, or deletion of account information, contact ANDIKA. Some records may need to be retained for security, moderation, or legal reasons.",
      },
      {
        title: "Contact and updates",
        body:
          "For privacy questions, email ocaentity@gmail.com. This page is a product-level summary and should be reviewed for the laws and actual data flows applicable to each deployment.",
      },
    ],
  },
  community: {
    title: "Community Guidelines",
    introduction:
      "ANDIKA is for thoughtful writing and comfortable reading. These guidelines apply to articles, comments, profiles, and publication spaces.",
    sections: [
      {
        title: "Treat people with respect",
        body:
          "Do not use ANDIKA to threaten, harass, intimidate, or target people with hateful or discriminatory abuse. Critique ideas and writing without attacking a person's dignity or safety.",
      },
      {
        title: "Publish responsibly",
        body:
          "Share work you have the right to publish. Credit sources, respect privacy, and do not impersonate others or deliberately mislead readers about authorship.",
      },
      {
        title: "Keep publishing useful",
        body:
          "Do not flood the platform with spam, deceptive promotions, or repetitive low-quality material. Keep comments relevant to the article and avoid sharing personal information without permission.",
      },
      {
        title: "Report concerns",
        body:
          "Use the report controls on an article or comment when something appears to violate these guidelines. Include enough context for moderators to review it. Do not abuse reporting to silence disagreement.",
      },
      {
        title: "Review and enforcement",
        body:
          "Moderators and administrators may review reports and take proportionate action, including hiding content or restricting an account. Decisions are made in the context of the report and the platform's publishing rules.",
      },
    ],
  },
}

export function PolicyPage({ policy }: { policy: PolicyKey }) {
  const content = policies[policy]
  usePageTitle(content.title)

  return (
    <main className="mx-auto max-w-3xl px-4 py-12 sm:py-16">
      <p className="text-sm font-semibold tracking-[0.16em] text-accent uppercase">
        ANDIKA policies · Last updated December 18, 2026
      </p>
      <h1 className="mt-4 font-display text-5xl">{content.title}</h1>
      <p className="mt-5 text-lg leading-8 text-ink-soft">{content.introduction}</p>
      <div className="mt-10 grid gap-8">
        {content.sections.map((section) => (
          <section key={section.title}>
            <h2 className="font-display text-2xl">{section.title}</h2>
            <p className="mt-3 leading-7 text-ink-soft">{section.body}</p>
          </section>
        ))}
      </div>
      <p className="mt-12 border-t border-line pt-6 text-sm text-ink-soft">
        Questions? <Link to="/contact" className="text-brand underline">Contact ANDIKA</Link>.
      </p>
    </main>
  )
}

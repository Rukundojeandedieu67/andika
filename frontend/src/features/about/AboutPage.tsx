import { ArrowRight, BookOpenText, PenLine, UsersRound } from "lucide-react"
import { Link } from "react-router"
import { usePageTitle } from "@/hooks/usePageTitle"

const principles = [
  {
    icon: PenLine,
    title: "Made for writing",
    description: "A focused space to shape an idea, save a draft, and publish when your story is ready.",
  },
  {
    icon: BookOpenText,
    title: "Built for reading",
    description: "Thoughtful typography and a calm, comfortable place to spend time with good writing.",
  },
  {
    icon: UsersRound,
    title: "Powered by people",
    description: "Discover the writers behind each article and join the discussion with care.",
  },
]

export function AboutPage() {
  usePageTitle("About ANDIKA")

  return (
    <main className="mx-auto max-w-5xl px-4 py-16 sm:py-24">
      <section className="max-w-3xl">
        <p className="text-sm font-semibold tracking-[0.18em] text-accent uppercase">
          Write. Publish. Inspire.
        </p>
        <h1 className="mt-5 font-display text-5xl leading-tight sm:text-6xl">
          A home for ideas worth sharing.
        </h1>
        <p className="mt-6 text-lg leading-8 text-ink-soft">
          ANDIKA is a blog publishing platform where writers can create and publish
          their work, and readers can discover articles, meet their authors, and
          take part in the conversation.
        </p>
      </section>

      <section className="mt-16 grid gap-5 md:grid-cols-3" aria-label="What ANDIKA is for">
        {principles.map(({ icon: Icon, title, description }) => (
          <article key={title} className="rounded-3xl border border-line bg-paper-raised p-6">
            <Icon size={22} className="text-accent" aria-hidden="true" />
            <h2 className="mt-5 font-display text-2xl">{title}</h2>
            <p className="mt-3 leading-7 text-ink-soft">{description}</p>
          </article>
        ))}
      </section>

      <section className="mt-16 flex flex-wrap items-center justify-between gap-5 rounded-3xl bg-forest p-8 text-white sm:p-10">
        <div>
          <h2 className="font-display text-3xl">Have a story to tell?</h2>
          <p className="mt-2 text-white/75">Start a draft and publish when it is ready.</p>
        </div>
        <Link
          to="/workspace/articles/new"
          className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-3 font-medium text-forest"
        >
          Start writing <ArrowRight size={17} />
        </Link>
      </section>
    </main>
  )
}

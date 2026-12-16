import { useState, type FormEvent } from "react"
import { ArrowRight, Search } from "lucide-react"
import { Link, useSearchParams } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { ArticleCardView } from "@/components/shared/ArticleCardView"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { Pagination } from "@/components/ui/Pagination"
import { usePageTitle } from "@/hooks/usePageTitle"
import { toApiError } from "@/lib/errors"
import { publicationBySlug, publicationPosts } from "@/services/publications"
import { categoryTree } from "@/services/taxonomy"

const journalSlug = "andika-journal"
const tagline = "Ideas Worth Sharing. Knowledge Worth Building."

export function JournalPage() {
  const [params, setParams] = useSearchParams()
  const [search, setSearch] = useState(params.get("q") || "")
  const page = Number(params.get("page") || 1)
  const category = params.get("category") || ""
  const query = params.get("q") || ""
  const publication = useQuery({
    queryKey: ["publication", journalSlug],
    queryFn: () => publicationBySlug(journalSlug),
  })
  const posts = useQuery({
    queryKey: ["publication-posts", journalSlug, page, query, category],
    queryFn: () => publicationPosts(journalSlug, page, { search: query, category }),
    enabled: publication.isSuccess,
  })
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: categoryTree,
    enabled: publication.isSuccess,
  })
  const publicationNotFound =
    publication.error !== null && toApiError(publication.error).status === 404
  const postsNotFound = posts.error !== null && toApiError(posts.error).status === 404
  usePageTitle("ANDIKA Journal")

  function submitSearch(event: FormEvent) {
    event.preventDefault()
    setParams({ q: search.trim(), category, page: "1" })
  }

  return (
    <main>
      <header className="bg-forest text-[#f4efe6]">
        <div className="mx-auto max-w-6xl px-4 py-16 md:py-24">
          <p className="text-sm tracking-[0.2em] text-white/65 uppercase">ANDIKA Journal</p>
          <h1 className="mt-4 max-w-3xl font-display text-5xl leading-tight md:text-7xl">
            Ideas Worth Sharing.<br />Knowledge Worth Building.
          </h1>
          <p className="mt-6 max-w-2xl text-lg text-white/75">
            A home for thoughtful writing on technology, education, research,
            innovation, entrepreneurship, and the stories that move us forward.
          </p>
          {publication.data ? (
            <Link
              to={`/publications/${publication.data.slug}`}
              className="mt-7 inline-flex items-center gap-2 text-sm text-white underline underline-offset-4"
            >
              About the Journal <ArrowRight size={16} />
            </Link>
          ) : null}
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-4 py-12">
        <div className="flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="text-xs tracking-[0.18em] text-brand uppercase">The Journal</p>
            <h2 className="mt-2 font-display text-4xl">Stories & perspectives</h2>
            <p className="mt-2 text-ink-soft">{tagline}</p>
          </div>
          <form onSubmit={submitSearch} className="flex w-full flex-wrap gap-2 md:w-auto">
            <label className="relative min-w-56 flex-1 md:flex-none">
              <span className="sr-only">Search Journal articles</span>
              <Search size={16} className="absolute top-3 left-3 text-ink-soft" />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search stories"
                className="h-11 w-full rounded-full border border-line bg-paper-raised pr-4 pl-9"
              />
            </label>
            <label>
              <span className="sr-only">Filter by category</span>
              <select
                value={category}
                onChange={(event) =>
                  setParams({ q: query, category: event.target.value, page: "1" })
                }
                className="h-11 rounded-full border border-line bg-paper-raised px-4"
              >
                <option value="">All topics</option>
                {(categories.data ?? []).map((item) => (
                  <option key={item.id} value={item.slug}>{item.name}</option>
                ))}
              </select>
            </label>
          </form>
        </div>

        {publication.error && !publicationNotFound ? (
          <div className="mt-8"><ErrorState error={publication.error} /></div>
        ) : null}
        {posts.error && !postsNotFound ? (
          <div className="mt-8"><ErrorState error={posts.error} onRetry={() => void posts.refetch()} /></div>
        ) : null}
        {publicationNotFound || postsNotFound ? (
          <div className="mt-8">
            <EmptyState
              title="Journal not found"
              body="The ANDIKA Journal is not available right now. Please check back soon."
            />
          </div>
        ) : null}
        {publication.isLoading || (publication.isSuccess && posts.isLoading) ? (
          <div className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3" aria-label="Loading Journal articles">
            {Array.from({ length: 6 }, (_, index) => (
              <div key={index} className="h-72 animate-pulse rounded-3xl bg-line" />
            ))}
          </div>
        ) : publication.isSuccess && !postsNotFound && posts.data?.items.length ? (
          <div className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {posts.data.items.map((article) => <ArticleCardView key={article.id} article={article} />)}
          </div>
        ) : publication.isSuccess && posts.data && !posts.error ? (
          <div className="mt-8">
            <EmptyState
              title={query || category ? "No stories match these filters" : "The first stories are on their way"}
              body={query || category
                ? "Try another search or choose a different topic."
                : "The Journal is ready for its first published articles. Check back soon."}
            />
          </div>
        ) : null}
        {publication.isSuccess && !postsNotFound && posts.data ? (
          <div className="mt-8">
            <Pagination
              page={posts.data.page}
              pageSize={posts.data.page_size}
              total={posts.data.total}
              onPage={(next) => setParams({ q: query, category, page: String(next) })}
            />
          </div>
        ) : null}
      </section>
    </main>
  )
}

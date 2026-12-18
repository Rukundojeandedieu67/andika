import { Link } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { useAuth } from "@/hooks/useAuth"
import { useContentPermissions } from "@/hooks/useContentPermissions"
import { usePageTitle } from "@/hooks/usePageTitle"
import { Badge } from "@/components/ui/Badge"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { StatCard } from "@/components/ui/StatCard"
import { countByStatus, statusTone } from "@/features/editor/article-desk"
import { displayName, formatDateTime, formatNumber } from "@/lib/format"
import { preferredVariant, resolveMediaUrl } from "@/lib/media-url"
import { authorOverview } from "@/services/analytics"
import { notifications } from "@/services/community"
import { collectMine } from "@/services/content"
import { myPublications } from "@/services/publications"

export function WorkspaceHome() {
  usePageTitle("Workspace")
  const { user } = useAuth()
  const permissions = useContentPermissions()
  const canWrite = Boolean(user && permissions.can("posts.create"))
  const articles = useQuery({
    queryKey: ["mine", "overview"],
    queryFn: () => collectMine(),
    enabled: canWrite,
  })
  const analytics = useQuery({
    queryKey: ["author-overview", "desk"],
    queryFn: () => authorOverview({ compare: false }),
    enabled: canWrite,
    retry: false,
  })
  const publications = useQuery({
    queryKey: ["my-publications"],
    queryFn: () => myPublications(1),
    enabled: canWrite,
    retry: false,
  })
  const activity = useQuery({
    queryKey: ["notifications", "desk"],
    queryFn: () => notifications({ page: 1 }),
    enabled: Boolean(user),
  })
  const counts = articles.data?.complete ? countByStatus(articles.data.items) : null
  const recent = (articles.data?.items ?? []).slice(0, 4)
  if (permissions.isLoading) return <p role="status">Loading your writing workspace…</p>
  if (permissions.error) {
    return <ErrorState error={permissions.error} onRetry={() => void permissions.refetch()} />
  }
  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="font-display text-4xl">Welcome back{user ? `, ${displayName(user)}` : ""}!</h2>
          <p className="mt-2 max-w-2xl text-ink-soft">Continue your publishing journey. Saving a draft does not publish it.</p>
        </div>
        {canWrite ? <Link to="/workspace/articles/new" className="rounded-full bg-accent px-4 py-3 text-sm text-white">New Article</Link> : null}
      </div>
      {canWrite ? (
        <>
          <section className="mt-6" aria-label="Publishing statistics">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard
                label="Published articles"
                value={analytics.data ? formatNumber(analytics.data.published_articles) : analytics.isLoading ? "…" : "—"}
                hint="All-time total."
              />
              <StatCard
                label="Drafts"
                value={counts ? formatNumber(counts.draft) : articles.isLoading ? "…" : "—"}
                hint={counts ? "Counted from your full article list." : articles.data?.complete === false ? "Totals are unavailable for lists over 500 articles." : "Draft totals are unavailable."}
              />
              <StatCard
                label="Archived"
                value={counts ? formatNumber(counts.archived) : articles.isLoading ? "…" : "—"}
                hint={counts ? "Archived articles are not public." : articles.data?.complete === false ? "Totals are unavailable for lists over 500 articles." : "Archived total is unavailable."}
              />
              <StatCard
                label="Hidden by moderation"
                value={counts ? formatNumber(counts.hidden) : articles.isLoading ? "…" : "—"}
                hint="Hidden articles are only visible to their author and administrators."
              />
              <StatCard
                label="Recorded views"
                value={analytics.data ? formatNumber(analytics.data.total_views) : analytics.isLoading ? "…" : "—"}
                hint="Read events, not unique readers."
              />
              <StatCard
                label="Public comments"
                value={analytics.data ? formatNumber(analytics.data.total_approved_comments) : analytics.isLoading ? "…" : "—"}
                hint="Hidden and rejected comments are excluded."
              />
              <StatCard
                label="Average views per article"
                value={analytics.data ? formatNumber(analytics.data.average_views_per_article) : analytics.isLoading ? "…" : "—"}
                hint="All-time average."
              />
            </div>
          </section>
          {analytics.error ? <div className="mt-4"><ErrorState error={analytics.error} /></div> : null}
          {articles.error ? <div className="mt-4"><ErrorState error={articles.error} onRetry={() => void articles.refetch()} /></div> : null}
        </>
      ) : (
        <div className="mt-6 rounded-3xl border border-line bg-paper-raised p-5">
          <h3 className="font-display text-2xl">Publishing tools aren’t available yet</h3>
          <p className="mt-2 text-sm text-ink-soft">
            {`Your current role is ${user?.role ?? "reader"}. Ask an administrator about author access to use publishing tools and analytics.`}
          </p>
          <Link to="/account" className="mt-3 inline-block text-sm text-brand">View account</Link>
        </div>
      )}
      {canWrite ? (
        <div className="mt-8 grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_280px]">
          <section>
            <div className="flex items-end justify-between gap-3">
              <h3 className="font-display text-2xl">Recent Articles</h3>
              <Link to="/workspace/articles" className="text-sm text-brand">View all</Link>
            </div>
            <div className="mt-4 grid gap-3">
              {recent.map((article) => {
                const image =
                  preferredVariant(article.featured_image_media?.variants) ||
                  resolveMediaUrl(article.featured_image)
                return (
                  <Link key={article.id} to={`/workspace/articles/${article.id}`} className="flex items-center justify-between gap-3 rounded-2xl border border-line bg-paper-raised px-3 py-2 transition hover:border-brand/50">
                    <div className="flex min-w-0 items-center gap-3">
                      {image ? (
                        <img src={image} alt="" className="h-12 w-16 shrink-0 rounded-lg object-cover" />
                      ) : (
                        <div className="h-12 w-16 shrink-0 rounded-lg bg-gradient-to-br from-brand/20 via-paper to-accent/20" />
                      )}
                      <span className="truncate">{article.title}</span>
                    </div>
                    <Badge tone={statusTone(article.status)}>{article.status}</Badge>
                  </Link>
                )
              })}
            </div>
            {articles.data && recent.length === 0 ? <EmptyState title="No articles yet" body="Start a new article. It stays a draft until you publish it." /> : null}
          </section>
          <aside className="grid gap-4">
            <div className="rounded-[2rem] border border-line bg-paper-raised p-5">
              <h3 className="font-display text-2xl">Quick Actions</h3>
              <div className="mt-3 grid gap-2 text-sm">
                <Link to="/workspace/articles/new">New Article</Link>
                <Link to="/workspace/media">Upload Media</Link>
                <Link to="/workspace/analytics">View Analytics</Link>
                <Link to="/workspace/publications">Manage Publications</Link>
              </div>
            </div>
            <Link to="/" className="block overflow-hidden rounded-[2rem] bg-forest p-5 text-white">
              <p className="font-display text-3xl">Share Knowledge. Build Community.</p>
              <p className="mt-3 text-sm text-white/75">Open the public reading site.</p>
            </Link>
          </aside>
        </div>
      ) : null}
      <section className="mt-8">
        <h3 className="font-display text-2xl">Your Activity</h3>
        <div className="mt-3 grid gap-2">
          {(activity.data?.items ?? []).slice(0, 4).map((item) => (
            <p key={item.id} className="text-sm text-ink-soft">{item.message} · {formatDateTime(item.created_at)}</p>
          ))}
        </div>
        {activity.data && activity.data.items.length === 0 ? <p className="mt-2 text-sm text-ink-soft">No notifications yet.</p> : null}
      </section>
      <section className="mt-8">
        <h3 className="font-display text-2xl">Publications</h3>
        <div className="mt-3 grid gap-2">
          {publications.data?.items.map((item) => (
            <Link key={item.id} to={`/workspace/publications/${item.id}`} className="rounded-2xl border border-line px-4 py-3">
              {item.name} · {item.role} · {item.status}
            </Link>
          ))}
        </div>
        {publications.data && publications.data.items.length === 0 ? <p className="mt-3 text-sm text-ink-soft">You have no publications yet.</p> : null}
      </section>
    </div>
  )
}

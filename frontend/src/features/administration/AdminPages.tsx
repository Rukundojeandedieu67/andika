import { useState, type FormEvent } from "react"
import { Link } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { toast } from "sonner"
import { Button } from "@/components/ui/Button"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { Field } from "@/components/ui/Field"
import { Input } from "@/components/ui/Input"
import { Pagination } from "@/components/ui/Pagination"
import { Select } from "@/components/ui/Select"
import { StatCard } from "@/components/ui/StatCard"
import { formatDateTime, formatNumber, formatRate } from "@/lib/format"
import { toApiError } from "@/lib/errors"
import { adminContent, adminOverview, adminSeries, downloadAdminExport, type AnalyticsQuery } from "@/services/analytics"
import { AnalyticsFilters, AnalyticsNotes } from "@/features/analytics/AuthorAnalyticsPage"
import { listAllPosts } from "@/services/content"
import { adminCategories, createCategory, deleteCategory, setCategoryStatus } from "@/services/taxonomy"
import { adminDeleteMedia, adminMedia } from "@/services/media"
import { adminComments, adminModerate, adminModeratePost, adminPostReports, adminReports, adminReviewPostReport, adminReviewReport, deliveryStats, moderationLogs, postModerationLogs } from "@/services/community"
import { adminTags, deleteTag } from "@/services/taxonomy"
import { searchStats } from "@/services/content"
import { preferredVariant } from "@/lib/media-url"
import { useContentPermissions } from "@/hooks/useContentPermissions"

export function AdminHome() {
  const [query, setQuery] = useState<AnalyticsQuery>({ period: "day", compare: true })
  const overview = useQuery({ queryKey: ["admin-overview", query], queryFn: () => adminOverview(query) })
  return (
    <div>
      <h2 className="font-display text-4xl">Platform overview</h2>
      <p className="mt-2 text-sm text-ink-soft">A snapshot of platform totals and activity for the selected period.</p>
      <div className="mt-4"><AnalyticsFilters query={query} onChange={setQuery} /></div>
      {overview.isLoading ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3" aria-busy="true" aria-label="Loading platform statistics">
          {Array.from({ length: 6 }, (_, index) => <div key={index} className="h-32 animate-pulse rounded-3xl bg-line" />)}
        </div>
      ) : null}
      {overview.error ? <ErrorState error={overview.error} onRetry={() => void overview.refetch()} /> : null}
      {overview.data ? (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <StatCard label="Registered users" value={formatNumber(overview.data.registered_users)} hint="All registered accounts." />
            <StatCard label="Active users" value={formatNumber(overview.data.active_users)} hint="Signed in during the selected period." />
            <StatCard label="Publications" value={formatNumber(overview.data.publications)} hint={`${formatNumber(overview.data.active_public_publications)} active and public.`} />
            <StatCard label="Published articles" value={formatNumber(overview.data.published_articles)} hint="All-time total." />
            <StatCard label="Recorded views" value={formatNumber(overview.data.total_views)} hint="Read events, not unique readers." />
            <StatCard label="Public comments" value={formatNumber(overview.data.total_approved_comments)} hint="Hidden and rejected comments are excluded." />
          </div>
          <section className="mt-8">
            <h3 className="font-display text-2xl">Activity in the selected period</h3>
            <p className="mt-1 text-sm text-ink-soft">
              {overview.data.window.date_from} to {overview.data.window.date_to} (UTC)
            </p>
            <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard label="New registrations" value={formatNumber(overview.data.period_registrations)} />
              <StatCard label="Articles published" value={formatNumber(overview.data.period_articles_published)} />
              <StatCard label="Publications created" value={formatNumber(overview.data.period_publications)} />
            </div>
          </section>
        </>
      ) : null}
      {overview.data ? <p className="mt-4 text-sm text-ink-soft">{overview.data.active_user_definition}</p> : null}
      <AnalyticsNotes limitations={overview.data?.limitations} />
    </div>
  )
}

export function AdminAnalyticsPage() {
  const [query, setQuery] = useState<AnalyticsQuery>({ period: "month" })
  const series = useQuery({ queryKey: ["admin-series", query], queryFn: () => adminSeries(query) })
  const content = useQuery({ queryKey: ["admin-content", query], queryFn: () => adminContent(query) })
  return (
    <div>
      <div className="flex justify-between gap-3"><h2 className="font-display text-4xl">Analytics</h2><Button onClick={() => downloadAdminExport(query).catch((error: unknown) => toast.error(toApiError(error).message))}>Export CSV</Button></div>
      <AnalyticsFilters query={query} onChange={setQuery} />
      <table className="mt-4 w-full text-sm">
        <thead><tr><th>Bucket</th><th>Views</th><th>Registrations</th><th>Publications</th></tr></thead>
        <tbody>
          {series.data?.points.map((point) => (
            <tr key={point.bucket_start}><td>{point.bucket_start}</td><td>{point.views}</td><td>{point.registrations}</td><td>{point.publications_created}</td></tr>
          ))}
        </tbody>
      </table>
      {content.data ? (
        <div className="mt-6 grid gap-2 text-sm">
          <p>Independent: {content.data.independent.published_articles} articles, {formatRate(content.data.independent.engagement_rate)}</p>
          <p>Public publications: {content.data.public_publication.published_articles} articles</p>
          <p>Other publications: {content.data.other_publication.published_articles} articles</p>
          {content.data.top_public_articles.map((article) => (
            <Link key={article.id} to={`/articles/${article.slug}`}>{article.title} · {formatNumber(article.views)} views</Link>
          ))}
          <p>{content.data.engagement_rate_formula}</p>
        </div>
      ) : null}
      <AnalyticsNotes limitations={content.data?.limitations} />
    </div>
  )
}

export function AdminArticlesPage({ moderationOnly = false }: { moderationOnly?: boolean }) {
  const permissions = useContentPermissions()
  const [search, setSearch] = useState("")
  const [status, setStatus] = useState("")
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ["admin-posts", search, status, page],
    queryFn: () => listAllPosts({ page, page_size: 20, search: search || undefined, status: status || undefined }),
  })
  return (
    <div>
      <h2 className="font-display text-4xl">All articles</h2>
      <div className="mt-4 flex gap-2">
        <Input value={search} onChange={(event) => { setSearch(event.target.value); setPage(1) }} placeholder="Search" aria-label="Search articles" />
        <Select aria-label="Status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }}>
          <option value="">Any</option>
          <option value="draft">Draft</option>
          <option value="published">Published</option>
          <option value="archived">Archived</option>
          <option value="hidden">Hidden (moderation)</option>
        </Select>
      </div>
      <div className="mt-4 grid gap-2">
        {query.data?.items.map((post) => (
          <div key={post.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line px-4 py-3">
            {moderationOnly ? (
              <span className="min-w-0 flex-1">
                {post.title} · {post.status} · {post.author.username}
              </span>
            ) : (
              <Link to={`/workspace/articles/${post.id}`} className="min-w-0 flex-1">
              {post.title} · {post.status} · {post.author.username}
              </Link>
            )}
            {permissions.can("posts.moderate") && post.status === "published" ? (
              <Button
                size="sm"
                variant="danger"
                onClick={() => {
                  if (!window.confirm(`Hide “${post.title}” from public readers?`)) return
                  adminModeratePost(post.id, "hide", "Hidden by an administrator.")
                    .then(() => query.refetch())
                    .catch((error: unknown) => toast.error(toApiError(error).message))
                }}
              >
                Hide
              </Button>
            ) : permissions.can("posts.moderate") && post.status === "hidden" ? (
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  adminModeratePost(post.id, "restore")
                    .then(() => query.refetch())
                    .catch((error: unknown) => toast.error(toApiError(error).message))
                }}
              >
                Restore
              </Button>
            ) : null}
          </div>
        ))}
      </div>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      {query.data && query.data.items.length === 0 ? <EmptyState title="No articles" body="The administration list includes drafts, published articles, and archived articles." /> : null}
      {query.data ? <div className="mt-4"><Pagination page={query.data.page} pageSize={query.data.page_size} total={query.data.total} onPage={setPage} /></div> : null}
    </div>
  )
}

export function AdminCategoriesPage() {
  const query = useQuery({ queryKey: ["admin-categories"], queryFn: () => adminCategories(1) })
  const [name, setName] = useState("")
  async function submit(event: FormEvent) {
    event.preventDefault()
    try {
      await createCategory({ name })
      setName("")
      await query.refetch()
    } catch (error) {
      toast.error(toApiError(error).message)
    }
  }
  return (
    <div>
      <h2 className="font-display text-4xl">Categories</h2>
      <form className="mt-4 flex gap-2" onSubmit={submit}>
        <Field label="Name" htmlFor="category-name"><Input id="category-name" value={name} onChange={(event) => setName(event.target.value)} required /></Field>
        <Button type="submit">Create</Button>
      </form>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      <div className="mt-4 grid gap-2 text-sm">
        {query.data?.items.map((category) => (
          <div key={category.id} className="flex items-center justify-between rounded-2xl border border-line px-3 py-2">
            <span>{category.name} · {category.is_active ? "active" : "inactive"}</span>
            <span className="flex gap-2">
              <button type="button" onClick={() => setCategoryStatus(category.id, !category.is_active).then(() => query.refetch())}>{category.is_active ? "Deactivate" : "Activate"}</button>
              <button type="button" onClick={() => { if (!window.confirm(`Delete ${category.name}? A category with children cannot be deleted.`)) return; deleteCategory(category.id).then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message)) }}>Delete</button>
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export function AdminTagsPage() {
  const query = useQuery({ queryKey: ["admin-tags"], queryFn: () => adminTags(1) })
  return (
    <div>
      <h2 className="font-display text-4xl">Tags</h2>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      {query.data?.items.map((tag) => (
        <div key={tag.id} className="mt-2 flex justify-between text-sm">
          <span>{tag.name}</span>
          <button type="button" onClick={() => { if (!window.confirm(`Delete the tag ${tag.name}? Articles keep their text. The tag link is removed.`)) return; deleteTag(tag.id).then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message)) }}>Delete</button>
        </div>
      ))}
    </div>
  )
}

export function AdminCommentsPage() {
  const [status, setStatus] = useState("")
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ["admin-comments", status, page],
    queryFn: () => adminComments({ page, page_size: 20, status: status || undefined }),
  })
  const logs = useQuery({ queryKey: ["moderation-logs"], queryFn: () => moderationLogs(1) })
  return (
    <div>
      <h2 className="font-display text-4xl">Comments</h2>
      <p className="mt-2 text-sm text-ink-soft">New comments publish immediately. Hide or reject comments that violate the community rules.</p>
      <Select className="mt-4 max-w-xs" aria-label="Filter comments by status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }}>
        <option value="">Any</option>
        <option value="pending">Pending (legacy)</option>
        <option value="approved">Published</option>
        <option value="hidden">Hidden</option>
        <option value="rejected">Rejected</option>
      </Select>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      {query.data?.items.map((comment) => (
        <article key={comment.id} className="mt-3 rounded-2xl border border-line bg-paper-raised p-4 text-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-medium">
              {comment.status === "approved"
                ? "Published"
                : comment.status === "pending"
                  ? "Pending (legacy)"
                  : comment.status.charAt(0).toUpperCase() + comment.status.slice(1)}{" "}
              · {comment.author.username}
            </p>
            <time className="text-xs text-ink-soft">{formatDateTime(comment.created_at)}</time>
          </div>
          <p className="mt-2 whitespace-pre-wrap">{comment.deleted_at ? "This comment was removed." : comment.body}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {comment.status !== "approved" ? (
              <Button size="sm" variant="secondary" onClick={() => adminModerate(comment.id, "approved").then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message))}>
                {comment.status === "hidden" ? "Restore" : "Publish"}
              </Button>
            ) : null}
            {comment.status !== "hidden" && comment.status !== "rejected" ? (
              <Button size="sm" variant="secondary" onClick={() => adminModerate(comment.id, "hidden").then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message))}>Hide</Button>
            ) : null}
            {comment.status !== "rejected" ? (
              <Button size="sm" variant="danger" onClick={() => adminModerate(comment.id, "rejected").then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message))}>Reject</Button>
            ) : null}
          </div>
        </article>
      ))}
      {query.data && query.data.items.length === 0 ? <EmptyState title="No comments found" body="Try another status filter or check back when readers have commented." /> : null}
      {query.data && query.data.total > query.data.page_size ? (
        <div className="mt-4">
          <Pagination page={query.data.page} pageSize={query.data.page_size} total={query.data.total} onPage={setPage} />
        </div>
      ) : null}
      <h3 className="mt-8 font-display text-2xl">Audit log</h3>
      {logs.data?.items.map((log) => (
        <p key={log.id} className="text-sm">{formatDateTime(log.created_at)} · {log.action} · {log.previous_status} to {log.new_status}</p>
      ))}
    </div>
  )
}

export function AdminReportsPage() {
  const permissions = useContentPermissions()
  const query = useQuery({ queryKey: ["admin-reports"], queryFn: () => adminReports({ page: 1, page_size: 20, status: "open" }) })
  const postReports = useQuery({
    queryKey: ["admin-post-reports"],
    queryFn: () => adminPostReports({ page: 1, page_size: 20, status: "open" }),
  })
  const postLogs = useQuery({
    queryKey: ["post-moderation-logs"],
    queryFn: () => postModerationLogs(),
    enabled: permissions.can("posts.moderate"),
  })
  return (
    <div>
      <h2 className="font-display text-4xl">Reports</h2>
      <p className="text-sm text-ink-soft">Reporter email addresses are not returned.</p>
      <h3 className="mt-6 font-display text-2xl">Reported posts</h3>
      {postReports.error ? <ErrorState error={postReports.error} onRetry={() => void postReports.refetch()} /> : null}
      {postReports.data?.items.map((report) => (
        <article key={report.id} className="mt-3 rounded-2xl border border-line p-4 text-sm">
          <Link to={`/articles/${report.post.slug}`} className="font-medium">{report.post.title}</Link>
          <p>{report.reason} · {report.status} · reported by {report.reporter.username}</p>
          {report.description ? <p className="mt-1">{report.description}</p> : null}
          {permissions.can("posts.moderate") && report.post.status === "published" ? (
            <Button
              className="mt-2"
              size="sm"
              variant="danger"
              onClick={() => {
                if (!window.confirm(`Hide “${report.post.title}” from public readers?`)) return
                adminModeratePost(report.post_id, "hide", report.reason)
                  .then(() => Promise.all([postReports.refetch(), postLogs.refetch()]))
                  .catch((error: unknown) => toast.error(toApiError(error).message))
              }}
            >
              Hide post
            </Button>
          ) : permissions.can("posts.moderate") && report.post.status === "hidden" ? (
            <Button
              className="mt-2"
              size="sm"
              variant="secondary"
              onClick={() => adminModeratePost(report.post_id, "restore").then(() => Promise.all([postReports.refetch(), postLogs.refetch()])).catch((error: unknown) => toast.error(toApiError(error).message))}
            >
              Restore post
            </Button>
          ) : null}
          {report.status === "open" ? (
            <div className="mt-2 flex gap-2">
              <Button size="sm" onClick={() => adminReviewPostReport(report.id, "resolved").then(() => postReports.refetch()).catch((error: unknown) => toast.error(toApiError(error).message))}>Resolve</Button>
              <Button size="sm" variant="secondary" onClick={() => adminReviewPostReport(report.id, "dismissed").then(() => postReports.refetch()).catch((error: unknown) => toast.error(toApiError(error).message))}>Dismiss</Button>
            </div>
          ) : null}
        </article>
      ))}
      {postReports.data?.items.length === 0 ? <EmptyState title="No reported posts" body="New post reports will appear here for review." /> : null}
      {permissions.can("posts.moderate") ? <h3 className="mt-8 font-display text-2xl">Post moderation history</h3> : null}
      {postLogs.error ? <ErrorState error={postLogs.error} onRetry={() => void postLogs.refetch()} /> : null}
      {postLogs.data?.items.map((log) => (
        <p key={log.id} className="mt-2 text-sm">
          {formatDateTime(log.created_at)} · {log.action} · {log.previous_status} to {log.new_status}
          {log.reason ? ` · ${log.reason}` : ""}
        </p>
      ))}
      {query.data?.items.map((report) => (
        <div key={report.id} className="mt-3 text-sm">
          {report.reason} · {report.status} · {report.reporter.username}
          <button type="button" className="ml-2" onClick={() => adminReviewReport(report.id, "resolved").then(() => query.refetch())}>Resolve</button>
          <button type="button" className="ml-2" onClick={() => adminReviewReport(report.id, "dismissed").then(() => query.refetch())}>Dismiss</button>
        </div>
      ))}
    </div>
  )
}

export function AdminMediaPage() {
  const query = useQuery({ queryKey: ["admin-media"], queryFn: () => adminMedia(1) })
  return (
    <div>
      <h2 className="font-display text-4xl">Media</h2>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {query.data?.items.map((item) => (
          <article key={item.id}>
            <img src={preferredVariant(item.variants, ["thumbnail"]) || ""} alt="" className="h-28 w-full rounded-2xl object-cover" />
            <button type="button" className="text-sm" onClick={() => { if (!window.confirm("Delete this image from the library?")) return; adminDeleteMedia(item.id).then(() => query.refetch()).catch((error: unknown) => toast.error(toApiError(error).message)) }}>Delete</button>
          </article>
        ))}
      </div>
    </div>
  )
}

export function AdminSearchPage() {
  const query = useQuery({ queryKey: ["search-stats"], queryFn: searchStats })
  return (
    <div>
      <h2 className="font-display text-4xl">Search</h2>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      {query.data ? <p className="mt-2">{formatNumber(query.data.total)} searches since {formatDateTime(query.data.since)}. Individual searchers are not identified.</p> : null}
      {query.data?.top_queries.map((item) => <p key={item.query} className="text-sm">{item.query} · {item.count}</p>)}
    </div>
  )
}

export function AdminDeliveryPage() {
  const query = useQuery({ queryKey: ["delivery"], queryFn: deliveryStats })
  return (
    <div>
      <h2 className="font-display text-4xl">Email delivery</h2>
      <p className="text-sm text-ink-soft">Addresses and message bodies are omitted.</p>
      {query.error ? <ErrorState error={query.error} onRetry={() => void query.refetch()} /> : null}
      {query.data ? (
        <p className="mt-3">Pending {query.data.pending} · sending {query.data.sending} · sent {query.data.sent} · failed {query.data.failed} · not configured {query.data.not_configured}</p>
      ) : null}
      {query.data?.failed_jobs.map((job) => (
        <p key={job.id} className="text-sm">{job.notification_type} · attempts {job.attempts} · {job.last_error}</p>
      ))}
    </div>
  )
}

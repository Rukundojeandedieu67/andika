import { useState, type FormEvent } from "react"
import { Link } from "react-router"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"
import { ArticleCardView } from "@/components/shared/ArticleCardView"
import { Button } from "@/components/ui/Button"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { Pagination } from "@/components/ui/Pagination"
import { Textarea } from "@/components/ui/Textarea"
import { useAuth } from "@/hooks/useAuth"
import { usePageTitle } from "@/hooks/usePageTitle"
import { toApiError } from "@/lib/errors"
import {
  followingFeed,
  myAuthorApplication,
  savedArticles,
  submitAuthorApplication,
} from "@/services/reader"

export function BookmarksPage() {
  usePageTitle("Saved articles")
  const [page, setPage] = useState(1)
  const articles = useQuery({
    queryKey: ["reader", "bookmarks", page],
    queryFn: () => savedArticles(page),
  })

  return (
    <main className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="font-display text-5xl">Saved articles</h1>
      <p className="mt-2 text-ink-soft">Articles you have saved to read again.</p>
      {articles.error ? <ErrorState error={articles.error} onRetry={() => void articles.refetch()} /> : null}
      {articles.isLoading ? <div className="mt-8 h-56 animate-pulse rounded-3xl bg-line" /> : null}
      <div className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {articles.data?.items.map((article) => <ArticleCardView key={article.id} article={article} />)}
      </div>
      {articles.data && articles.data.items.length === 0 ? (
        <EmptyState
          title="No saved articles yet"
          body="Save a published article and it will be collected here."
          action={<Link className="text-brand" to="/articles">Browse articles</Link>}
        />
      ) : null}
      {articles.data ? (
        <div className="mt-6">
          <Pagination
            page={articles.data.page}
            pageSize={articles.data.page_size}
            total={articles.data.total}
            onPage={setPage}
          />
        </div>
      ) : null}
    </main>
  )
}

export function FollowingFeedPage() {
  usePageTitle("Following")
  const [page, setPage] = useState(1)
  const feed = useQuery({
    queryKey: ["reader", "following-feed", page],
    queryFn: () => followingFeed(page),
  })

  return (
    <main className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="font-display text-5xl">Following</h1>
      <p className="mt-2 text-ink-soft">New articles from authors you follow.</p>
      {feed.error ? <ErrorState error={feed.error} onRetry={() => void feed.refetch()} /> : null}
      {feed.isLoading ? <div className="mt-8 h-56 animate-pulse rounded-3xl bg-line" /> : null}
      <div className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {feed.data?.items.map((article) => <ArticleCardView key={article.id} article={article} />)}
      </div>
      {feed.data && feed.data.items.length === 0 ? (
        <EmptyState
          title="Your feed is quiet"
          body="Follow an author to see their new articles here."
          action={<Link className="text-brand" to="/authors">Discover authors</Link>}
        />
      ) : null}
      {feed.data ? (
        <div className="mt-6">
          <Pagination
            page={feed.data.page}
            pageSize={feed.data.page_size}
            total={feed.data.total}
            onPage={setPage}
          />
        </div>
      ) : null}
    </main>
  )
}

export function AuthorApplicationPage() {
  usePageTitle("Author access")
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const application = useQuery({
    queryKey: ["author-application", "mine"],
    queryFn: myAuthorApplication,
  })
  const [motivation, setMotivation] = useState("")
  const submit = useMutation({
    mutationFn: () => submitAuthorApplication(motivation.trim()),
    onSuccess: (result) => {
      queryClient.setQueryData(["author-application", "mine"], result)
      setMotivation("")
      toast.success("Your author-access request was submitted.")
    },
    onError: (error) => toast.error(toApiError(error).message),
  })

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    submit.mutate()
  }

  if (!user) return null
  const canRequest = user.role === "reader"
  const activeRequest =
    application.data?.status === "pending" || application.data?.status === "approved"

  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="font-display text-5xl">Author access</h1>
      <p className="mt-3 leading-7 text-ink-soft">
        Tell the ANDIKA team what you would like to write and publish.
      </p>
      {application.error ? <ErrorState error={application.error} onRetry={() => void application.refetch()} /> : null}
      {application.data ? (
        <section className="mt-8 rounded-3xl border border-line bg-paper-raised p-6">
          <p className="font-medium">Request status: {application.data.status}</p>
          <p className="mt-3 whitespace-pre-wrap text-ink-soft">{application.data.motivation}</p>
          {application.data.review_notes ? (
            <p className="mt-4 border-t border-line pt-4 text-sm">
              Reviewer note: {application.data.review_notes}
            </p>
          ) : null}
          {application.data.status === "approved" ? (
            <p className="mt-4 text-sm text-ink-soft">
              An administrator approved your request. A super administrator must activate
              author access; role changes remain restricted to super administrators.
            </p>
          ) : null}
          {application.data.status === "activated" ? (
            <p className="mt-4 text-sm text-ink-soft">
              Author access is active. <Link className="text-brand" to="/workspace">Open your workspace</Link>.
            </p>
          ) : null}
        </section>
      ) : null}
      {application.isLoading ? <div className="mt-8 h-24 animate-pulse rounded-3xl bg-line" /> : null}
      {canRequest && !activeRequest && application.data?.status !== "activated" ? (
        <form className="mt-8 grid gap-4" onSubmit={onSubmit}>
          <label className="grid gap-2 text-sm font-medium">
            What would you like to publish?
            <Textarea
              value={motivation}
              onChange={(event) => setMotivation(event.target.value)}
              minLength={50}
              maxLength={2000}
              required
              rows={7}
              placeholder="Share your topics, experience, and the kind of writing you hope to publish."
            />
          </label>
          <p className="text-xs text-ink-soft">{motivation.trim().length}/2000 characters (minimum 50)</p>
          <Button type="submit" disabled={submit.isPending || motivation.trim().length < 50}>
            {submit.isPending ? "Submitting…" : application.data ? "Submit another request" : "Request author access"}
          </Button>
        </form>
      ) : null}
      {!canRequest && user.role !== "author" ? (
        <p className="mt-6 text-sm text-ink-soft">
          Author access requests are for reader accounts. Your current role is {user.role}.
        </p>
      ) : null}
    </main>
  )
}

import { Bookmark, BookmarkCheck, Share2 } from "lucide-react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Link } from "react-router"
import { toast } from "sonner"
import { Button } from "@/components/ui/Button"
import { useAuth } from "@/hooks/useAuth"
import { toApiError } from "@/lib/errors"
import {
  bookmarkStatus,
  followAuthor,
  followStatus,
  removeSavedArticle,
  saveArticle,
  unfollowAuthor,
} from "@/services/reader"

export function BookmarkButton({ postId }: { postId: string }) {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const key = ["reader", "bookmark-status", postId]
  const status = useQuery({
    queryKey: key,
    queryFn: () => bookmarkStatus(postId),
    enabled: Boolean(user),
  })
  const toggle = useMutation({
    mutationFn: (saved: boolean) =>
      saved ? removeSavedArticle(postId) : saveArticle(postId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: key })
      void queryClient.invalidateQueries({ queryKey: ["reader", "bookmarks"] })
    },
    onError: (error) => toast.error(toApiError(error).message),
  })

  if (!user) {
    return (
      <Link to="/login" className="text-sm text-brand">
        Sign in to bookmark
      </Link>
    )
  }
  const saved = status.data?.bookmarked ?? false
  return (
    <Button
      type="button"
      size="sm"
      variant="secondary"
      aria-pressed={saved}
      disabled={status.isLoading || Boolean(status.error) || toggle.isPending}
      onClick={() => toggle.mutate(saved)}
    >
      {saved ? <BookmarkCheck size={16} aria-hidden="true" /> : <Bookmark size={16} aria-hidden="true" />}
      {status.error ? "Bookmark unavailable" : saved ? "Saved" : "Save article"}
    </Button>
  )
}

export function FollowAuthorButton({ authorId }: { authorId: string }) {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const key = ["reader", "follow-status", authorId]
  const status = useQuery({
    queryKey: key,
    queryFn: () => followStatus(authorId),
    enabled: Boolean(user && user.id !== authorId),
  })
  const toggle = useMutation({
    mutationFn: (following: boolean) =>
      following ? unfollowAuthor(authorId) : followAuthor(authorId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: key })
      void queryClient.invalidateQueries({ queryKey: ["reader", "following-feed"] })
    },
    onError: (error) => toast.error(toApiError(error).message),
  })

  if (!user) {
    return <Link to="/login" className="text-sm text-brand">Sign in to follow</Link>
  }
  if (user.id === authorId) return null
  const following = status.data?.following ?? false
  return (
    <Button
      type="button"
      size="sm"
      variant={following ? "secondary" : "primary"}
      aria-pressed={following}
      disabled={status.isLoading || Boolean(status.error) || toggle.isPending}
      onClick={() => toggle.mutate(following)}
    >
      {status.error ? "Follow unavailable" : following ? "Following" : "Follow author"}
    </Button>
  )
}

export function ShareArticleButton({ title }: { title: string }) {
  async function share() {
    const url = window.location.href
    try {
      if (navigator.share) {
        await navigator.share({ title, text: `Read "${title}" on ANDIKA`, url })
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(url)
        toast.success("Article link copied.")
      } else {
        throw new Error("Sharing is not available in this browser.")
      }
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") return
      toast.error(error instanceof Error ? error.message : "Could not share this article.")
    }
  }

  return (
    <Button type="button" size="sm" variant="secondary" onClick={() => void share()}>
      <Share2 size={16} aria-hidden="true" />
      Share
    </Button>
  )
}

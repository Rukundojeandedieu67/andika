import { api } from "@/lib/api"
import type {
  ArticleCard,
  AuthorApplication,
  AuthorApplicationStatus,
  BookmarkStatus,
  FollowStatus,
  Page,
} from "@/types/api"

export async function savedArticles(page = 1, pageSize = 12) {
  const { data } = await api.get<Page<ArticleCard>>("/reader/bookmarks", {
    params: { page, page_size: pageSize },
  })
  return data
}

export async function bookmarkStatus(postId: string) {
  const { data } = await api.get<BookmarkStatus>(`/reader/bookmarks/${postId}/status`)
  return data
}

export async function saveArticle(postId: string) {
  await api.post(`/reader/bookmarks/${postId}`)
}

export async function removeSavedArticle(postId: string) {
  await api.delete(`/reader/bookmarks/${postId}`)
}

export async function followStatus(authorId: string) {
  const { data } = await api.get<FollowStatus>(`/reader/following/${authorId}`)
  return data
}

export async function followAuthor(authorId: string) {
  await api.put(`/reader/following/${authorId}`)
}

export async function unfollowAuthor(authorId: string) {
  await api.delete(`/reader/following/${authorId}`)
}

export async function followingFeed(page = 1, pageSize = 12) {
  const { data } = await api.get<Page<ArticleCard>>("/reader/following-feed", {
    params: { page, page_size: pageSize },
  })
  return data
}

export async function myAuthorApplication() {
  const { data } = await api.get<AuthorApplication | null>("/author-applications/mine")
  return data
}

export async function submitAuthorApplication(motivation: string) {
  const { data } = await api.post<AuthorApplication>("/author-applications", { motivation })
  return data
}

export async function authorApplications(params: {
  page?: number
  page_size?: number
  status?: AuthorApplicationStatus
}) {
  const { data } = await api.get<Page<AuthorApplication>>("/author-applications", { params })
  return data
}

export async function reviewAuthorApplication(
  applicationId: string,
  decision: "approved" | "rejected",
  reviewNotes?: string,
) {
  const { data } = await api.patch<AuthorApplication>(
    `/author-applications/${applicationId}/review`,
    { decision, review_notes: reviewNotes || null },
  )
  return data
}

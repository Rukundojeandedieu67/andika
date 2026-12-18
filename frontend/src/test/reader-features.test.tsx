import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactNode } from "react"
import { beforeEach, describe, expect, it, vi } from "vitest"
import { BookmarkButton } from "@/components/shared/ArticleActions"
import { AuthorApplicationPage } from "@/features/reader/ReaderPages"
import {
  bookmarkStatus,
  myAuthorApplication,
  saveArticle,
  submitAuthorApplication,
} from "@/services/reader"

vi.mock("@/hooks/useAuth", () => ({
  useAuth: () => ({
    user: {
      id: "reader-1",
      username: "reader",
      email: "reader@example.test",
      full_name: "Reader",
      avatar_url: null,
      bio: null,
      role: "reader",
      is_active: true,
      is_verified: true,
      created_at: "",
      updated_at: "",
      last_login_at: null,
    },
  }),
}))

vi.mock("@/services/reader", () => ({
  authorApplications: vi.fn(),
  bookmarkStatus: vi.fn(),
  followAuthor: vi.fn(),
  followStatus: vi.fn(),
  followingFeed: vi.fn(),
  myAuthorApplication: vi.fn(),
  removeSavedArticle: vi.fn(),
  reviewAuthorApplication: vi.fn(),
  saveArticle: vi.fn(),
  savedArticles: vi.fn(),
  submitAuthorApplication: vi.fn(),
  unfollowAuthor: vi.fn(),
}))

function renderWithQueries(element: ReactNode) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>{element}</QueryClientProvider>,
  )
}

beforeEach(() => {
  vi.mocked(bookmarkStatus).mockReset()
  vi.mocked(saveArticle).mockReset()
  vi.mocked(myAuthorApplication).mockReset()
  vi.mocked(submitAuthorApplication).mockReset()
})

describe("reader features", () => {
  it("saves a published article from the reading page", async () => {
    vi.mocked(bookmarkStatus).mockResolvedValue({ bookmarked: false })
    vi.mocked(saveArticle).mockResolvedValue()
    renderWithQueries(<BookmarkButton postId="post-1" />)

    await userEvent.click(await screen.findByRole("button", { name: /save article/i }))

    await waitFor(() => expect(saveArticle).toHaveBeenCalledWith("post-1"))
  })

  it("submits a reader's author-access request", async () => {
    vi.mocked(myAuthorApplication).mockResolvedValue(null)
    vi.mocked(submitAuthorApplication).mockResolvedValue({
      id: "application-1",
      motivation: "",
      status: "pending",
      review_notes: null,
      reviewed_at: null,
      activated_at: null,
      created_at: "",
      updated_at: "",
      applicant: {
        id: "reader-1",
        username: "reader",
        email: "reader@example.test",
        full_name: "Reader",
        role: "reader",
        is_active: true,
      },
      reviewer: null,
    })
    renderWithQueries(<AuthorApplicationPage />)

    const motivation =
      "I would like to write practical essays about reading and neighborhood libraries."
    await userEvent.type(
      await screen.findByLabelText(/what would you like to publish/i),
      motivation,
    )
    await userEvent.click(screen.getByRole("button", { name: "Request author access" }))

    await waitFor(() =>
      expect(submitAuthorApplication).toHaveBeenCalledWith(motivation),
    )
  })
})

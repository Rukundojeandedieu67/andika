import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import { createMemoryRouter, RouterProvider } from "react-router"
import { beforeEach, describe, expect, it, vi } from "vitest"
import { JournalPage } from "@/features/journal/JournalPage"
import { ApiError } from "@/lib/errors"
import { publicationBySlug, publicationPosts } from "@/services/publications"
import { categoryTree } from "@/services/taxonomy"
import type { PublicationPublic } from "@/types/api"

vi.mock("@/services/publications", () => ({
  publicationBySlug: vi.fn(),
  publicationPosts: vi.fn(),
}))

vi.mock("@/services/taxonomy", () => ({
  categoryTree: vi.fn(),
}))

const publication: PublicationPublic = {
  id: "publication-1",
  name: "ANDIKA Journal",
  slug: "andika-journal",
  description: null,
  website_url: null,
  contact_email: null,
  logo: null,
  cover: null,
  owner: {
    id: "owner-1",
    username: "editor",
    full_name: "Journal Editor",
    avatar_url: null,
    bio: null,
  },
  created_at: "2026-01-01T00:00:00Z",
}

function renderJournal() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const router = createMemoryRouter(
    [{ path: "/journal", element: <JournalPage /> }],
    { initialEntries: ["/journal"] },
  )
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
}

describe("Journal not-found states", () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(categoryTree).mockResolvedValue([])
  })

  it("shows a not-found empty state when the Journal publication is absent", async () => {
    vi.mocked(publicationBySlug).mockRejectedValue(
      new ApiError(404, "not_found", "Publication not found."),
    )

    renderJournal()

    expect(await screen.findByRole("heading", { name: "Journal not found" })).toBeInTheDocument()
    expect(screen.queryByText("This could not be loaded")).not.toBeInTheDocument()
    expect(publicationPosts).not.toHaveBeenCalled()
  })

  it("shows a not-found empty state when the Journal article feed is absent", async () => {
    vi.mocked(publicationBySlug).mockResolvedValue(publication)
    vi.mocked(publicationPosts).mockRejectedValue(
      new ApiError(404, "not_found", "Publication not found."),
    )

    renderJournal()

    expect(await screen.findByRole("heading", { name: "Journal not found" })).toBeInTheDocument()
    expect(screen.queryByText("This could not be loaded")).not.toBeInTheDocument()
  })
})

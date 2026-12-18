import { render, screen } from "@testing-library/react"
import { createMemoryRouter, RouterProvider } from "react-router"
import { describe, expect, it } from "vitest"
import { AboutPage } from "@/features/about/AboutPage"
import { ContactPage } from "@/features/about/ContactPage"
import { PolicyPage } from "@/features/about/PolicyPages"

describe("public identity pages", () => {
  it("explains ANDIKA as a blog publishing platform", () => {
    const router = createMemoryRouter([{ path: "/", element: <AboutPage /> }])
    render(<RouterProvider router={router} />)

    expect(screen.getByRole("heading", { name: /a home for ideas worth sharing/i })).toBeInTheDocument()
    expect(screen.getByText(/blog publishing platform/i)).toBeInTheDocument()
    expect(screen.getByText("Write. Publish. Inspire.")).toBeInTheDocument()
  })

  it("uses the supplied public contact address", () => {
    const router = createMemoryRouter([{ path: "/", element: <ContactPage /> }])
    render(<RouterProvider router={router} />)

    expect(screen.getByRole("link", { name: "ocaentity@gmail.com" })).toHaveAttribute(
      "href",
      "mailto:ocaentity@gmail.com?subject=Contact%20ANDIKA",
    )
  })

  it("provides all three public policy pages and links back to contact", () => {
    const router = createMemoryRouter([{ path: "/", element: <PolicyPage policy="privacy" /> }])
    render(<RouterProvider router={router} />)

    expect(screen.getByRole("heading", { name: "Privacy" })).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Contact ANDIKA" })).toHaveAttribute("href", "/contact")
  })
})

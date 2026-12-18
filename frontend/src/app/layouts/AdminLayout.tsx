import { NavLink, Outlet } from "react-router"
import { AppFooter } from "@/components/shared/AppFooter"
import { BrandLink } from "@/components/shared/BrandLink"
import { useAuth } from "@/hooks/useAuth"
import { useContentPermissions } from "@/hooks/useContentPermissions"

const items = [
  { to: "/admin", label: "Overview", end: true },
  { to: "/admin/analytics", label: "Analytics" },
  { to: "/admin/articles", label: "Articles" },
  { to: "/admin/categories", label: "Categories" },
  { to: "/admin/tags", label: "Tags" },
  { to: "/admin/comments", label: "Comments" },
  { to: "/admin/reports", label: "Reports" },
  { to: "/admin/media", label: "Media" },
  { to: "/admin/search", label: "Search" },
  { to: "/admin/delivery", label: "Delivery" },
  { to: "/admin/author-applications", label: "Author applications" },
]

export function AdminLayout({ moderationOnly = false }: { moderationOnly?: boolean }) {
  const { user } = useAuth()
  const permissions = useContentPermissions()
  const visibleItems = moderationOnly
    ? items.filter((item) =>
        (item.to === "/admin/articles" && permissions.can("posts.moderate")) ||
        (item.to === "/admin/comments" && permissions.canModerate("comments.moderate")) ||
        (item.to === "/admin/reports" && permissions.canModerate("reports.content_review")),
      )
    : items
  return (
    <div className="flex min-h-screen flex-col">
      <div className="grid flex-1 lg:grid-cols-[240px_1fr]">
        <aside className="bg-forest px-4 py-6 text-[#f4efe6]">
          <BrandLink className="text-[#f4efe6]" />
          <p className="text-xs tracking-[0.16em] text-white/60 uppercase">
            {moderationOnly ? "Content moderation" : "Administration"}
          </p>
          <nav className="mt-6 grid gap-1" aria-label="Administration">
            {visibleItems.map((item) => (
              <NavLink
                key={item.to}
                to={moderationOnly ? item.to.replace("/admin", "/moderation") : item.to}
                end={item.end}
                className={({ isActive }) =>
                  `rounded-xl px-3 py-2 text-sm ${isActive ? "bg-white/15 text-white" : "text-white/75 hover:bg-white/10"}`
                }
              >
                {item.label}
              </NavLink>
            ))}
            {!moderationOnly && user?.role === "super_administrator" ? (
              <NavLink
                to="/admin/access-control"
                className={({ isActive }) =>
                  `rounded-xl px-3 py-2 text-sm ${isActive ? "bg-white/15 text-white" : "text-white/75 hover:bg-white/10"}`
                }
              >
                Access control
              </NavLink>
            ) : null}
          </nav>
        </aside>
        <div className="min-w-0 px-4 py-8 lg:px-8">
          <Outlet />
        </div>
      </div>
      <AppFooter />
    </div>
  )
}

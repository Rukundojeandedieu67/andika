import { BarChart3, FileText, Images, LayoutDashboard, LogOut, MessagesSquare, Moon, Newspaper, Settings, Sun } from "lucide-react"
import { NavLink, Outlet, useNavigate } from "react-router"
import { useAuth } from "@/hooks/useAuth"
import { useContentPermissions } from "@/hooks/useContentPermissions"
import { useTheme } from "@/hooks/useTheme"
import { displayName } from "@/lib/format"
import { AppFooter } from "@/components/shared/AppFooter"
import { BrandLink } from "@/components/shared/BrandLink"

const items = [
  { to: "/workspace", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/workspace/articles", label: "Articles", icon: FileText },
  { to: "/workspace/media", label: "Media", icon: Images },
  { to: "/workspace/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/workspace/messages", label: "Messages", icon: MessagesSquare },
  { to: "/workspace/publications", label: "Publications", icon: Newspaper },
]

export function WorkspaceLayout() {
  const { user, logout } = useAuth()
  const permissions = useContentPermissions()
  const { theme, toggle } = useTheme()
  const navigate = useNavigate()
  return (
    <div className="flex min-h-screen flex-col">
      <div className="grid flex-1 lg:grid-cols-[240px_1fr]">
        <aside className="flex flex-col bg-forest text-[#f4efe6]">
          <div className="px-5 py-6">
            <BrandLink className="text-[#f4efe6]" />
            <p className="text-xs tracking-[0.16em] text-white/60 uppercase">Workspace</p>
          </div>
          <nav className="flex gap-1 overflow-x-auto px-3 lg:grid lg:overflow-visible" aria-label="Workspace">
            {items.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-sm ${isActive ? "bg-white/12 text-white" : "text-white/75 hover:bg-white/8 hover:text-white"}`
                }
              >
                <item.icon size={18} />
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-auto grid gap-1 px-3 py-4">
            <button type="button" className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm text-white/75" onClick={toggle}>
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
              {theme === "dark" ? "Light mode" : "Dark mode"}
            </button>
            <button type="button" className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm text-white/75" onClick={() => navigate("/account")}>
              <Settings size={18} />
              {user ? displayName(user) : "Account"}
            </button>
            {user?.role === "administrator" || user?.role === "super_administrator" ? (
              <button type="button" className="rounded-xl px-3 py-2 text-left text-sm text-white/75" onClick={() => navigate("/admin")}>
                Administration
              </button>
            ) : null}
            {permissions.canModerate("comments.moderate") || permissions.canModerate("reports.content_review") || permissions.canModerate("posts.moderate") ? (
              <button type="button" className="rounded-xl px-3 py-2 text-left text-sm text-white/75" onClick={() => navigate(
                permissions.canModerate("comments.moderate")
                  ? "/moderation/comments"
                  : permissions.canModerate("reports.content_review")
                    ? "/moderation/reports"
                    : "/moderation/articles",
              )}>
                Content moderation
              </button>
            ) : null}
            <button type="button" className="flex items-center gap-3 rounded-xl px-3 py-2 text-sm text-white/75" onClick={() => void logout()}>
              <LogOut size={18} />
              Sign out
            </button>
          </div>
        </aside>
        <div className="min-w-0 px-4 py-8 lg:px-8">
          <Outlet />
        </div>
      </div>
      <AppFooter />
    </div>
  )
}

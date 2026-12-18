import { StrictMode, Suspense } from "react"
import { createRoot } from "react-dom/client"
import { RouterProvider } from "react-router"
import { AppProviders } from "@/app/providers/AppProviders"
import { router } from "@/app/router/router"
import "./index.css"

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppProviders>
      <Suspense
        fallback={
          <div
            className="grid min-h-screen place-items-center bg-paper text-sm text-ink-soft"
            role="status"
            aria-live="polite"
          >
            Loading page…
          </div>
        }
      >
        <RouterProvider router={router} />
      </Suspense>
    </AppProviders>
  </StrictMode>,
)

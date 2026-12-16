import { Navigate } from "react-router"
import { useContentPermissions } from "@/hooks/useContentPermissions"

export function ModerationIndex() {
  const permissions = useContentPermissions()
  const destination = permissions.canModerate("comments.moderate")
    ? "/moderation/comments"
    : permissions.canModerate("reports.content_review")
      ? "/moderation/reports"
      : "/moderation/articles"
  return <Navigate to={destination} replace />
}

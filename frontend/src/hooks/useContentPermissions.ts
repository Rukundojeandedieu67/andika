import { useQuery } from "@tanstack/react-query"
import { useAuth } from "@/hooks/useAuth"
import { myContentPermissions } from "@/services/accessControl"

export function useContentPermissions() {
  const { user } = useAuth()
  const query = useQuery({
    queryKey: ["content-permissions", user?.id],
    queryFn: myContentPermissions,
    enabled: Boolean(user),
  })
  return {
    ...query,
    can: (permission: string) => query.data?.permissions.includes(permission) ?? false,
    canModerate: (permission: string) =>
      query.data?.platform_permissions.includes(permission) ?? false,
  }
}

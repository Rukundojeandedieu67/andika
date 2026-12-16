import { api } from "@/lib/api"
import type {
  AccessControlAudit,
  ManagedUser,
  ManagedUserPermissions,
  MyContentPermissions,
  Page,
} from "@/types/api"

export async function myContentPermissions() {
  const { data } = await api.get<MyContentPermissions>("/access-control/me")
  return data
}

export async function managedUsers(search?: string) {
  const { data } = await api.get<Page<ManagedUser>>("/access-control/users", {
    params: { page: 1, page_size: 50, search: search || undefined },
  })
  return data
}

export async function managedUserPermissions(userId: string) {
  const { data } = await api.get<ManagedUserPermissions>(
    `/access-control/users/${userId}/permissions`,
  )
  return data
}

export async function setManagedPermission(
  userId: string,
  permission: string,
  allowed: boolean,
) {
  const { data } = await api.patch<ManagedUserPermissions>(
    `/access-control/users/${userId}/permissions`,
    { permission, allowed },
  )
  return data
}

export async function setManagedRole(userId: string, role: ManagedUser["role"]) {
  const { data } = await api.patch<ManagedUserPermissions>(
    `/access-control/users/${userId}/role`,
    { role },
  )
  return data
}

export async function accessControlAudit() {
  const { data } = await api.get<Page<AccessControlAudit>>("/access-control/audit", {
    params: { page: 1, page_size: 30 },
  })
  return data
}

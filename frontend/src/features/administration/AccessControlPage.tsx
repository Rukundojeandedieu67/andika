import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"
import { Button } from "@/components/ui/Button"
import { ErrorState } from "@/components/ui/ErrorState"
import { Input } from "@/components/ui/Input"
import { Select } from "@/components/ui/Select"
import { formatDateTime } from "@/lib/format"
import { toApiError } from "@/lib/errors"
import {
  accessControlAudit,
  managedUserPermissions,
  managedUsers,
  setManagedPermission,
  setManagedRole,
} from "@/services/accessControl"
import type { UserRole } from "@/types/api"

const assignableRoles: UserRole[] = ["reader", "author", "moderator", "administrator"]

export function AccessControlPage() {
  const [search, setSearch] = useState("")
  const [selectedId, setSelectedId] = useState("")
  const queryClient = useQueryClient()
  const users = useQuery({
    queryKey: ["access-control-users", search],
    queryFn: () => managedUsers(search),
  })
  const selected = users.data?.items.find((user) => user.id === selectedId)?.id
    ?? users.data?.items[0]?.id
    ?? ""
  const details = useQuery({
    queryKey: ["access-control-user", selected],
    queryFn: () => managedUserPermissions(selected),
    enabled: Boolean(selected),
  })
  const audit = useQuery({
    queryKey: ["access-control-audit"],
    queryFn: accessControlAudit,
  })
  const refresh = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["access-control-users"] }),
      queryClient.invalidateQueries({ queryKey: ["access-control-user", selected] }),
      queryClient.invalidateQueries({ queryKey: ["access-control-audit"] }),
    ])
  }
  const permissionMutation = useMutation({
    mutationFn: ({
      permission,
      allowed,
    }: {
      permission: string
      allowed: boolean
    }) => setManagedPermission(selected, permission, allowed),
    onSuccess: refresh,
    onError: (error: unknown) => toast.error(toApiError(error).message),
  })
  const roleMutation = useMutation({
    mutationFn: (role: UserRole) => setManagedRole(selected, role),
    onSuccess: refresh,
    onError: (error: unknown) => toast.error(toApiError(error).message),
  })

  return (
    <div>
      <h2 className="font-display text-4xl">Access control</h2>
      <p className="mt-2 text-sm text-ink-soft">
        Assign platform roles and explicit content permission grants or denials. Every change is audited.
      </p>
      {users.error ? <ErrorState error={users.error} onRetry={() => void users.refetch()} /> : null}
      <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(240px,0.8fr)_minmax(0,2fr)]">
        <section className="rounded-3xl border border-line p-4">
          <label className="text-sm font-medium" htmlFor="access-user-search">Find a user</label>
          <Input
            id="access-user-search"
            className="mt-2"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Name, username, or email"
          />
          <div className="mt-3 grid gap-2">
            {users.data?.items.map((user) => (
              <button
                key={user.id}
                type="button"
                onClick={() => setSelectedId(user.id)}
                aria-pressed={selected === user.id}
                className={`rounded-2xl border px-3 py-2 text-left ${selected === user.id ? "border-brand bg-brand/5" : "border-line"}`}
              >
                <span className="block font-medium">{user.full_name || user.username}</span>
                <span className="block text-xs text-ink-soft">{user.email} · {user.role}</span>
              </button>
            ))}
            {users.data && users.data.items.length === 0 ? (
              <p className="py-4 text-sm text-ink-soft">No users match that search.</p>
            ) : null}
          </div>
        </section>
        <section>
          {details.error ? <ErrorState error={details.error} onRetry={() => void details.refetch()} /> : null}
          {details.data ? (
            <>
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h3 className="font-display text-2xl">{details.data.user.full_name || details.data.user.username}</h3>
                  <p className="text-sm text-ink-soft">{details.data.user.email}</p>
                </div>
                <label className="grid gap-1 text-sm">
                  Platform role
                  <Select
                    value={details.data.user.role}
                    disabled={roleMutation.isPending || details.data.user.role === "super_administrator"}
                    onChange={(event) => roleMutation.mutate(event.target.value as UserRole)}
                  >
                    {assignableRoles.map((role) => <option key={role} value={role}>{role}</option>)}
                  </Select>
                </label>
              </div>
              <div className="mt-5 divide-y divide-line rounded-3xl border border-line">
                {details.data.permissions.map((permission) => (
                  <div key={permission.key} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                    <div>
                      <p className="font-medium">{permission.label}</p>
                      <p className="text-xs text-ink-soft">{permission.key}{permission.overridden ? " · explicitly overridden" : " · role default"}</p>
                    </div>
                    <Button
                      type="button"
                      variant={permission.allowed ? "secondary" : "primary"}
                      disabled={permissionMutation.isPending || details.data.user.role === "super_administrator"}
                      onClick={() => permissionMutation.mutate({
                        permission: permission.key,
                        allowed: !permission.allowed,
                      })}
                    >
                      {permission.allowed ? "Revoke" : "Grant"}
                    </Button>
                  </div>
                ))}
              </div>
            </>
          ) : details.isLoading ? (
            <p className="py-8 text-sm text-ink-soft" aria-busy="true">Loading user permissions…</p>
          ) : null}
        </section>
      </div>
      <section className="mt-10">
        <h3 className="font-display text-2xl">Recent access changes</h3>
        {audit.error ? <ErrorState error={audit.error} onRetry={() => void audit.refetch()} /> : null}
        <div className="mt-3 divide-y divide-line rounded-3xl border border-line">
          {audit.data?.items.map((entry) => (
            <p key={entry.id} className="px-4 py-3 text-sm">
              {entry.action.replaceAll("_", " ")} · {entry.permission || "role"} · {entry.previous_value ?? "default"} → {entry.new_value} · target {entry.target_user_id} · {formatDateTime(entry.created_at)}
            </p>
          ))}
          {audit.data && audit.data.items.length === 0 ? (
            <p className="px-4 py-4 text-sm text-ink-soft">No access changes have been recorded.</p>
          ) : null}
        </div>
      </section>
    </div>
  )
}

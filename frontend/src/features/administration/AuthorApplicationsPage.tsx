import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"
import { Button } from "@/components/ui/Button"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { Pagination } from "@/components/ui/Pagination"
import { Textarea } from "@/components/ui/Textarea"
import { usePageTitle } from "@/hooks/usePageTitle"
import { toApiError } from "@/lib/errors"
import { authorApplications, reviewAuthorApplication } from "@/services/reader"
import type { AuthorApplicationStatus } from "@/types/api"

const statuses: AuthorApplicationStatus[] = ["pending", "approved", "rejected", "activated"]

export function AuthorApplicationsPage() {
  usePageTitle("Author applications")
  const [status, setStatus] = useState<AuthorApplicationStatus>("pending")
  const [page, setPage] = useState(1)
  const queryClient = useQueryClient()
  const applications = useQuery({
    queryKey: ["author-applications", status, page],
    queryFn: () => authorApplications({ status, page, page_size: 20 }),
  })
  const review = useMutation({
    mutationFn: ({
      id,
      decision,
      note,
    }: {
      id: string
      decision: "approved" | "rejected"
      note: string
    }) => reviewAuthorApplication(id, decision, note),
    onSuccess: (result) => {
      toast.success(`Request ${result.status}.`)
      void queryClient.invalidateQueries({ queryKey: ["author-applications"] })
    },
    onError: (error) => toast.error(toApiError(error).message),
  })

  return (
    <section>
      <h1 className="font-display text-4xl">Author applications</h1>
      <p className="mt-2 max-w-3xl text-sm text-ink-soft">
        Review reader requests to publish on ANDIKA. Approval is recorded in the
        access audit log; a super administrator still activates the Author role.
      </p>
      <label className="mt-6 inline-grid gap-2 text-sm">
        Application status
        <select
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as AuthorApplicationStatus)
            setPage(1)
          }}
          className="rounded-xl border border-line bg-paper px-3 py-2"
        >
          {statuses.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </label>
      {applications.error ? (
        <div className="mt-6">
          <ErrorState error={applications.error} onRetry={() => void applications.refetch()} />
        </div>
      ) : null}
      {applications.isLoading ? <div className="mt-6 h-48 animate-pulse rounded-3xl bg-line" /> : null}
      <div className="mt-6 grid gap-4">
        {applications.data?.items.map((application) => (
          <ApplicationCard
            key={application.id}
            application={application}
            busy={review.isPending}
            onDecision={(decision, note) =>
              review.mutate({ id: application.id, decision, note })
            }
          />
        ))}
      </div>
      {applications.data && applications.data.items.length === 0 ? (
        <div className="mt-6">
          <EmptyState title="No applications in this queue" body="There are no requests with this status." />
        </div>
      ) : null}
      {applications.data ? (
        <div className="mt-6">
          <Pagination
            page={applications.data.page}
            pageSize={applications.data.page_size}
            total={applications.data.total}
            onPage={setPage}
          />
        </div>
      ) : null}
    </section>
  )
}

function ApplicationCard({
  application,
  busy,
  onDecision,
}: {
  application: {
    id: string
    motivation: string
    status: AuthorApplicationStatus
    review_notes: string | null
    created_at: string
    applicant: { username: string; email: string; full_name: string | null }
    reviewer: { username: string; full_name: string | null } | null
  }
  busy: boolean
  onDecision: (decision: "approved" | "rejected", note: string) => void
}) {
  const [note, setNote] = useState("")
  const applicantName = application.applicant.full_name || application.applicant.username
  return (
    <article className="rounded-3xl border border-line bg-paper-raised p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl">{applicantName}</h2>
          <p className="text-sm text-ink-soft">
            @{application.applicant.username} · {application.applicant.email}
          </p>
        </div>
        <span className="rounded-full border border-line px-3 py-1 text-xs capitalize">
          {application.status}
        </span>
      </div>
      <p className="mt-4 whitespace-pre-wrap leading-7">{application.motivation}</p>
      {application.review_notes ? (
        <p className="mt-4 border-t border-line pt-3 text-sm text-ink-soft">
          Review note: {application.review_notes}
          {application.reviewer ? ` · reviewed by ${application.reviewer.full_name || application.reviewer.username}` : ""}
        </p>
      ) : null}
      {application.status === "pending" ? (
        <>
          <label className="mt-4 grid gap-2 text-sm">
            Review note (optional)
            <Textarea value={note} maxLength={1000} onChange={(event) => setNote(event.target.value)} />
          </label>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => onDecision("approved", note)}>
              Approve request
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => onDecision("rejected", note)}>
              Reject request
            </Button>
          </div>
        </>
      ) : null}
    </article>
  )
}

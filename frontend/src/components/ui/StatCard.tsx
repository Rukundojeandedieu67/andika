import { Card } from "@/components/ui/Card"

export function StatCard({
  label,
  value,
  hint,
}: {
  label: string
  value: string
  hint?: string
}) {
  return (
    <Card className="h-full min-w-0">
      <p className="text-sm font-medium text-ink-soft">{label}</p>
      <p className="mt-2 break-words font-display text-3xl tabular-nums">{value}</p>
      {hint ? <p className="mt-1 text-xs text-ink-soft">{hint}</p> : null}
    </Card>
  )
}

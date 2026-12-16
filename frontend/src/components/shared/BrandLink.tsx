import { Link } from "react-router"

export function BrandLink({ className = "" }: { className?: string }) {
  return (
    <Link to="/" className={`inline-flex shrink-0 items-center gap-2 ${className}`}>
      <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-white shadow-sm">
        <img src="/andika-mark.png" alt="" className="size-9 object-contain" />
      </span>
      <span className="font-display text-xl leading-none tracking-tight">ANDIKA</span>
    </Link>
  )
}

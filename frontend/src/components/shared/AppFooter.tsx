import { Link } from "react-router"

export function AppFooter() {
  return (
    <footer className="mt-auto bg-forest text-[#f4efe6]">
      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-12 md:grid-cols-4">
        <div>
          <div className="w-fit rounded-lg bg-white px-2 py-1">
            <img
              src="/andikalogo.png"
              alt="ANDIKA — Write. Publish. Inspire."
              className="block w-40"
            />
          </div>
          <p className="mt-2 text-sm text-white/70">Ideas, knowledge, and a more informed world.</p>
        </div>
        <div className="grid gap-2 text-sm">
          <p className="text-xs tracking-[0.16em] text-white/50 uppercase">Explore</p>
          <Link to="/journal">ANDIKA Journal</Link>
          <Link to="/articles">Articles</Link>
          <Link to="/publications">Publications</Link>
          <Link to="/categories">Categories</Link>
        </div>
        <div className="grid gap-2 text-sm">
          <p className="text-xs tracking-[0.16em] text-white/50 uppercase">Community</p>
          <Link to="/authors">Authors</Link>
          <Link to="/tags">Tags</Link>
          <Link to="/search">Search</Link>
        </div>
        <p className="text-sm text-white/70">
          Views are recorded reads. New comments publish immediately and can be reported for review.
        </p>
      </div>
    </footer>
  )
}

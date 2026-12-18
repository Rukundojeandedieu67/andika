import { Link } from "react-router"

export function AppFooter() {
  return (
    <footer className="mt-auto bg-forest text-[#f4efe6]">
      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-12 md:grid-cols-5">
        <div>
          <div className="w-fit rounded-lg bg-white px-2 py-1">
            <img
              src="/andikalogo.png"
              alt="ANDIKA — Write. Publish. Inspire."
              className="block w-40"
            />
          </div>
          <p className="mt-2 text-sm text-white/70">Write. Publish. Inspire. A home for writers and readers.</p>
        </div>
        <div className="grid gap-2 text-sm">
          <p className="text-xs tracking-[0.16em] text-white/50 uppercase">Read</p>
          <Link to="/articles">Articles</Link>
          <Link to="/discover/latest">Latest stories</Link>
          <Link to="/publications">Publications</Link>
          <Link to="/categories">Categories</Link>
        </div>
        <div className="grid gap-2 text-sm">
          <p className="text-xs tracking-[0.16em] text-white/50 uppercase">ANDIKA</p>
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
          <Link to="/journal">ANDIKA Journal</Link>
          <Link to="/authors">Authors</Link>
          <Link to="/tags">Tags</Link>
          <Link to="/search">Search</Link>
        </div>
        <div className="grid gap-2 text-sm">
          <p className="text-xs tracking-[0.16em] text-white/50 uppercase">Policies</p>
          <Link to="/terms">Terms</Link>
          <Link to="/privacy">Privacy</Link>
          <Link to="/community-guidelines">Community guidelines</Link>
        </div>
        <p className="text-sm text-white/70">
          A publishing platform for original writing, excellent reading, and meaningful reader engagement.
        </p>
      </div>
    </footer>
  )
}

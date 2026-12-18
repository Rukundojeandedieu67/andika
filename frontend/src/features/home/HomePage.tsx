import { ArrowRight, ArrowUpRight, Clock3, Sparkles } from "lucide-react"
import { Link } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { usePageTitle } from "@/hooks/usePageTitle"
import { displayName, formatDate, readingLabel } from "@/lib/format"
import { resolveMediaUrl } from "@/lib/media-url"
import { discoverArticles, discoverPublications } from "@/services/content"
import { categoryTree } from "@/services/taxonomy"
import "./home.css"

export function HomePage() {
  usePageTitle("ANDIKA")
  const featured = useQuery({ queryKey: ["discovery", "featured"], queryFn: () => discoverArticles("featured", 1, 1) })
  const latest = useQuery({ queryKey: ["discovery", "latest", "home"], queryFn: () => discoverArticles("latest", 1, 4) })
  const trending = useQuery({ queryKey: ["discovery", "trending", "home"], queryFn: () => discoverArticles("trending", 1, 3) })
  const categories = useQuery({ queryKey: ["categories"], queryFn: categoryTree })
  const publications = useQuery({ queryKey: ["discovery", "publications", "home"], queryFn: () => discoverPublications({ page: 1 }) })
  const lead = featured.data?.items[0] ?? latest.data?.items[0]
  const beside = (latest.data?.items ?? []).find((item) => item.id !== lead?.id)
  const leadImage = lead ? resolveMediaUrl(lead.featured_image) : ""

  return (
    <main className="home-page">
      <section className="home-hero" style={leadImage ? { backgroundImage: `linear-gradient(90deg,rgba(3,14,34,.88),rgba(3,14,34,.3)),url("${leadImage}")` } : undefined}>
        <div className="home-hero__inner">
          <span className="home-eyebrow"><Sparkles size={14} /> WRITE. PUBLISH. INSPIRE.</span>
          <h1>Stories worth<br />writing and reading.</h1>
          <p>ANDIKA is a home for blog writers and readers: publish your ideas, discover thoughtful articles, and join the conversation.</p>
          <Link to="/articles" className="home-cta">Explore articles <ArrowRight size={17} /></Link>
          <div className="home-hero__note"><span /> A home for every writer</div>
        </div>
        <div className="home-hero__scroll">DISCOVER <span /></div>
      </section>

      <div className="home-content">
        <section className="home-feature-section">
          <div className="home-section-heading">
            <div><span className="home-kicker">THE EDITOR'S PICK</span><h2>Featured story</h2></div>
            <Link to="/discover/featured" className="home-text-link">More stories <ArrowUpRight size={15} /></Link>
          </div>
          {featured.error || latest.error ? <ErrorState error={featured.error ?? latest.error} onRetry={() => { void featured.refetch(); void latest.refetch() }} /> : null}
          {lead ? (
            <article className="home-feature-card">
              <Link to={`/articles/${lead.slug}`} className="home-feature-image">
                {leadImage ? <img src={leadImage} alt="" loading="lazy" decoding="async" /> : <div className="home-image-placeholder" />}
                <span className="home-image-label">FEATURED</span>
              </Link>
              <div className="home-feature-copy">
                <span className="home-category-label">{lead.category?.name || "Editor's pick"}</span>
                <h3><Link to={`/articles/${lead.slug}`}>{lead.title}</Link></h3>
                {lead.excerpt ? <p className="home-excerpt">{lead.excerpt}</p> : <p className="home-excerpt">A fresh perspective from the ANDIKA community. Settle in and discover the ideas shaping our world.</p>}
                <div className="home-byline"><span className="home-avatar">{displayName(lead.author).slice(0, 1)}</span><span>By <b>{displayName(lead.author)}</b><small>{formatDate(lead.published_at)}</small></span><span className="home-reading"><Clock3 size={14} />{readingLabel(lead.reading_time)}</span></div>
                <Link to={`/articles/${lead.slug}`} className="home-read-link">Read the story <ArrowRight size={16} /></Link>
              </div>
            </article>
          ) : !featured.isLoading && !latest.isLoading ? <EmptyState title="No published stories yet" body="When writers publish, their latest work will be featured here." /> : <div className="home-feature-skeleton" />}
        </section>

        <section className="home-discover-grid">
          <div className="home-topics">
            <div className="home-section-heading compact"><div><span className="home-kicker">FOLLOW YOUR CURIOSITY</span><h2>Explore topics</h2></div><Link to="/categories" className="home-text-link">All topics <ArrowUpRight size={15} /></Link></div>
            {categories.error ? <ErrorState error={categories.error} /> : null}
            <div className="home-topic-list">{(categories.data ?? []).slice(0, 8).map((category, index) => <Link key={category.id} to={`/categories/${category.slug}`} className="home-topic"><span className={`home-topic-dot tone-${index % 5}`} />{category.name}<ArrowUpRight size={14} /></Link>)}</div>
          </div>
          <div className="home-trending">
            <div className="home-section-heading compact"><div><span className="home-kicker">WHAT READERS LOVE</span><h2>Trending now</h2></div><Link to="/discover/trending" className="home-text-link">See all <ArrowUpRight size={15} /></Link></div>
            {trending.error ? <ErrorState error={trending.error} onRetry={() => void trending.refetch()} /> : null}
            <ol className="home-trending-list">{(trending.data?.items ?? []).map((article, index) => <li key={article.id}><span className="home-trend-number">0{index + 1}</span><div><Link to={`/articles/${article.slug}`}>{article.title}</Link><small>{displayName(article.author)} <i>·</i> {readingLabel(article.reading_time)}</small></div><ArrowUpRight className="home-trend-arrow" size={16} /></li>)}</ol>
            {!trending.isLoading && !trending.error && !(trending.data?.items.length) ? <p className="home-muted">Popular stories will appear here.</p> : null}
          </div>
        </section>

        <section className="home-latest-section">
          <div className="home-section-heading"><div><span className="home-kicker">FROM OUR COMMUNITY</span><h2>More to discover</h2></div><Link to="/discover/latest" className="home-text-link">All articles <ArrowUpRight size={15} /></Link></div>
          {beside ? <div className="home-latest-card"><Link to={`/articles/${beside.slug}`} className="home-latest-image">{beside.featured_image ? <img src={resolveMediaUrl(beside.featured_image) ?? undefined} alt="" loading="lazy" decoding="async" /> : <div className="home-image-placeholder" />}</Link><div><span className="home-category-label">{beside.category?.name || "LATEST"}</span><h3><Link to={`/articles/${beside.slug}`}>{beside.title}</Link></h3><p>{beside.excerpt || "A new story from the ANDIKA community."}</p><span className="home-muted">{displayName(beside.author)} <i>·</i> {formatDate(beside.published_at)}</span></div></div> : null}
        </section>

        <section className="home-publications-section">
          <div className="home-section-heading"><div><span className="home-kicker">INDEPENDENT VOICES, TOGETHER</span><h2>Featured publications</h2></div><Link to="/publications" className="home-text-link">Explore publications <ArrowUpRight size={15} /></Link></div>
          {publications.error ? <ErrorState error={publications.error} onRetry={() => void publications.refetch()} /> : null}
          <div className="home-publication-grid">{(publications.data?.items ?? []).slice(0, 3).map((publication, index) => {
            return <Link key={publication.id} to={`/publications/${publication.slug}`} className={`home-publication-card publication-tone-${index % 3}`}>
              <div className="home-publication-art"><span>ANDIKA<br />JOURNAL</span></div>
              <span className="home-publication-open"><ArrowUpRight size={16} /></span><div className="home-publication-copy"><span>{publication.article_count} STORIES</span><h3>{publication.name}</h3></div>
            </Link>
          })}</div>
          {!publications.isLoading && !publications.error && !(publications.data?.items.length) ? <EmptyState title="A place for every voice" body="Featured publications will appear here as the community grows." /> : null}
        </section>
      </div>
    </main>
  )
}

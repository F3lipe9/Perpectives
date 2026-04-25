import { Link, useParams } from 'react-router-dom'
import { useStory } from '../hooks/useStory'
import BiasBar from '../components/BiasBar'
import SourcePanel from '../components/SourcePanel'
import SummaryBox from '../components/SummaryBox'
import PerspectiveSplit from '../components/PerspectiveSplit'

const CATEGORIES = ['Politics', 'Economy', 'World', 'Tech', 'Science']

// ── Shared skeleton atom ─────────────────────────────────────────────
function Skeleton({ className }) {
  return <div className={`bg-surface-highest animate-pulse rounded ${className}`} />
}

// ── Navbar ────────────────────────────────────────────────────────────
function Navbar() {
  return (
    <header className="sticky top-0 z-50 bg-surface border-b border-border">
      <div className="max-w-container mx-auto px-margin-edge flex items-center h-14 gap-6 sm:gap-8">
        <Link to="/" className="font-headline text-[18px] font-semibold shrink-0 text-on-surface">
          Perspectives
        </Link>
        <nav className="flex gap-4 sm:gap-6 overflow-x-auto scrollbar-none">
          {CATEGORIES.map(c => (
            <Link
              key={c}
              to={`/?category=${c}`}
              className="text-metadata text-on-surface-variant hover:text-on-surface transition-colors"
            >
              {c}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  )
}

// ── Story header — renders on step 1 ─────────────────────────────────
function CategoryPill({ category }) {
  return (
    <Link
      to={`/?category=${category}`}
      className="inline-block text-label-sm uppercase tracking-widest text-on-surface-variant bg-surface-container px-3 py-1 rounded hover:bg-surface-highest transition-colors"
    >
      ← {category}
    </Link>
  )
}

function StoryHeader({ story }) {
  const date = new Date(story.created_at).toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  })

  return (
    <div className="mb-10">
      <div className="mb-4">
        <CategoryPill category={story.category} />
      </div>
      <h1 className="font-headline text-h1 text-on-surface leading-tight mb-4">
        {story.title}
      </h1>
      <div className="flex items-center gap-3 text-metadata text-on-surface-variant">
        <span>Published {date}</span>
        <span aria-hidden>·</span>
        <span>{story.source_count} {story.source_count === 1 ? 'source' : 'sources'}</span>
      </div>
    </div>
  )
}

// ── Header skeleton — shown only before step 1 completes ─────────────
function HeaderSkeleton() {
  return (
    <div className="mb-10">
      <Skeleton className="h-6 w-24 mb-5" />
      <Skeleton className="h-12 w-full mb-2" />
      <Skeleton className="h-12 w-5/6 mb-2" />
      <Skeleton className="h-12 w-3/4 mb-5" />
      <Skeleton className="h-4 w-48" />
    </div>
  )
}

// ── Right sidebar ─────────────────────────────────────────────────────
function parseStakeholders(raw) {
  if (!raw) return []
  try { return typeof raw === 'string' ? JSON.parse(raw) : raw } catch { return [] }
}

function Sidebar({ articles, articlesStatus, summary, summaryStatus }) {
  const stakeholders = parseStakeholders(summary?.stakeholders)

  return (
    <aside className="w-full md:w-72 shrink-0 space-y-5">
      {/* BiasBar — step 2 */}
      {articlesStatus === 'ready' && articles.length > 0 && (
        <BiasBar articles={articles} />
      )}
      {articlesStatus === 'loading' && (
        <div className="border border-border rounded p-4 bg-surface-lowest space-y-2">
          <Skeleton className="h-3 w-28" />
          <Skeleton className="h-2 w-full rounded" />
          <div className="flex justify-between">
            <Skeleton className="h-3 w-10" />
            <Skeleton className="h-3 w-10" />
            <Skeleton className="h-3 w-10" />
          </div>
        </div>
      )}

      {/* Stakeholders sidebar panel — step 3 */}
      {(summaryStatus === 'loading' || summaryStatus === 'idle') && (
        <div className="border border-border rounded p-4 bg-surface-lowest space-y-3">
          <Skeleton className="h-3 w-32" />
          {[0, 1, 2].map(i => (
            <div key={i} className="space-y-1.5">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-4 w-36" />
              <Skeleton className="h-3 w-full" />
            </div>
          ))}
        </div>
      )}
      {summaryStatus === 'ready' && stakeholders.length > 0 && (
        <div className="border border-border rounded p-4 bg-surface-lowest">
          <p className="text-label-sm uppercase tracking-widest text-on-surface-variant mb-3">
            Key Stakeholders
          </p>
          <div className="space-y-4">
            {stakeholders.map((s, i) => (
              <div key={i}>
                <p className="text-label-sm uppercase tracking-wide text-on-surface-variant">
                  {s.role}
                </p>
                <p className="text-metadata font-medium text-on-surface mt-0.5">{s.name}</p>
                {s.position && (
                  <p className="text-metadata text-on-surface-variant leading-snug mt-0.5">
                    {s.position}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Newsletter widget */}
      <div className="border border-border rounded p-4 bg-surface-container">
        <p className="text-label-sm uppercase tracking-widest text-on-surface-variant mb-2">
          Stay Informed
        </p>
        <p className="text-metadata text-on-surface-variant mb-3 leading-relaxed">
          The full picture on stories that matter — without the spin.
        </p>
        <input
          type="email"
          placeholder="Your email"
          className="w-full border border-border rounded px-3 py-2 text-metadata bg-surface-lowest focus:outline-none focus:border-outline mb-2"
        />
        <button className="w-full bg-on-surface text-inverse-on-surface text-label-sm py-2 rounded hover:opacity-90 transition-opacity">
          Subscribe
        </button>
      </div>
    </aside>
  )
}

// ── Footer ────────────────────────────────────────────────────────────
function Footer() {
  return (
    <footer className="border-t border-border mt-20 py-8">
      <div className="max-w-container mx-auto px-margin-edge flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-metadata text-on-surface-variant">
        <span className="font-headline text-[16px] text-on-surface">Perspectives</span>
        <span>© 2025 Perspectives News Intelligence Platform</span>
        <nav className="flex gap-5">
          <a href="#" className="hover:text-on-surface transition-colors">Methodology</a>
          <a href="#" className="hover:text-on-surface transition-colors">About</a>
          <a href="#" className="hover:text-on-surface transition-colors">Terms</a>
        </nav>
      </div>
    </footer>
  )
}

// ── Page ──────────────────────────────────────────────────────────────
export default function Story() {
  const { storyId } = useParams()
  const {
    story,     storyStatus,
    articles,  articlesStatus,
    summary,   summaryStatus,
  } = useStory(storyId)

  return (
    <>
      <Navbar />

      <main className="max-w-container mx-auto px-margin-edge py-10">
        {/* Step 1: headline + metadata render as soon as story data arrives */}
        {storyStatus === 'loading' && <HeaderSkeleton />}
        {storyStatus === 'error' && (
          <div className="py-20 text-center">
            <p className="text-body-md text-on-surface-variant mb-4">
              Could not load this story.
            </p>
            <Link to="/" className="text-label-sm text-lean-left underline">
              Back to Home
            </Link>
          </div>
        )}

        {storyStatus === 'ready' && (
          <>
            <StoryHeader story={story} />

            <div className="flex flex-col lg:flex-row gap-10 items-start">
              {/* Main column */}
              <div className="flex-1 min-w-0">
                {/* Step 3: summary (only appears after articles have loaded) */}
                {(articlesStatus === 'ready' || summaryStatus !== 'idle') && (
                  <SummaryBox summary={summary} status={summaryStatus} />
                )}

                {/* Step 3: framing — hidden until ready, never renders empty */}
                {summaryStatus === 'ready' && summary && (
                  <PerspectiveSplit summary={summary} />
                )}

                {/* Step 2: comparative coverage — loads after articles arrive */}
                <SourcePanel articles={articles} status={articlesStatus} />
              </div>

              {/* Sidebar */}
              <Sidebar
                articles={articles}
                articlesStatus={articlesStatus}
                summary={summary}
                summaryStatus={summaryStatus}
              />
            </div>
          </>
        )}
      </main>

      <Footer />
    </>
  )
}

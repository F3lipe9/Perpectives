import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useStories } from '../hooks/useStories'
import StoryCard, { CategoryBadge, formatAge } from '../components/StoryCard'
import heroImg from '../assets/hero.png'

const CATEGORIES = ['Politics', 'Economy', 'World', 'Tech', 'Science']
const ALL_CATEGORIES = ['All', ...CATEGORIES]

// ─── Skeletons ───────────────────────────────────────────────────────────────

function StoryCardSkeleton() {
  return (
    <div className="border border-border rounded bg-surface-lowest p-4 animate-pulse">
      <div className="h-3 bg-surface-container rounded w-16 mb-3" />
      <div className="h-4 bg-surface-container rounded w-full mb-2" />
      <div className="h-4 bg-surface-container rounded w-4/5 mb-2" />
      <div className="h-4 bg-surface-container rounded w-3/5 mb-4" />
      <div className="flex justify-between pt-1 border-t border-border">
        <div className="h-3 bg-surface-container rounded w-20" />
        <div className="h-3 bg-surface-container rounded w-10" />
      </div>
    </div>
  )
}

function HeroSkeleton() {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-[1fr_300px] gap-4 mb-12 animate-pulse">
      <div className="bg-surface-container rounded min-h-[260px] sm:min-h-[340px]" />
      <div className="flex flex-col gap-4 lg:min-h-[340px]">
        {[1, 2, 3].map(i => (
          <div key={i} className="flex-1 bg-surface-container rounded" />
        ))}
      </div>
    </div>
  )
}

// ─── Hero cards ──────────────────────────────────────────────────────────────

function HeroCard({ story }) {
  return (
    <Link
      to={`/stories/${story.story_id}`}
      className="relative flex flex-col justify-end rounded overflow-hidden min-h-[260px] sm:min-h-[340px] group"
    >
      <img
        src={heroImg}
        alt=""
        className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-[1.02]"
      />
      <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/40 to-transparent" />
      <div className="relative p-6">
        <CategoryBadge category={story.category} />
        <h2 className="font-headline text-h2 text-white mt-2 leading-tight">
          {story.title}
        </h2>
        <p className="text-metadata text-white/60 mt-3">
          {story.source_count} {story.source_count === 1 ? 'source' : 'sources'} · {formatAge(story.created_at)}
        </p>
      </div>
    </Link>
  )
}

function SidebarCard({ story }) {
  return (
    <Link
      to={`/stories/${story.story_id}`}
      className="flex flex-col justify-between border border-border rounded bg-surface-lowest hover:bg-surface-low transition-colors p-4 flex-1"
    >
      <div>
        <CategoryBadge category={story.category} />
        <h3 className="font-headline text-[16px] leading-snug font-semibold text-on-surface mt-2 line-clamp-3">
          {story.title}
        </h3>
      </div>
      <p className="text-metadata text-on-surface-variant mt-2">
        {story.source_count} {story.source_count === 1 ? 'source' : 'sources'} · {formatAge(story.created_at)}
      </p>
    </Link>
  )
}

// ─── Empty & Error states ────────────────────────────────────────────────────

function EmptyState({ category, onClearFilter }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="w-12 h-12 rounded bg-surface-container flex items-center justify-center mb-4">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-on-surface-variant">
          <path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v2" />
          <path d="M2 8h10v14H4a2 2 0 0 1-2-2V8Z" />
          <path d="M6 12h2M6 16h2" />
        </svg>
      </div>
      <p className="font-sans text-body-md font-medium text-on-surface mb-1">
        No stories yet
      </p>
      <p className="text-metadata text-on-surface-variant max-w-xs">
        {category
          ? `No ${category} stories have been clustered yet. Check back after the next ingest cycle.`
          : 'No stories have been clustered yet. Trigger an ingest cycle to populate the feed.'}
      </p>
      {category && (
        <button
          onClick={onClearFilter}
          className="mt-4 text-metadata font-medium text-lean-left border border-lean-left rounded px-4 py-1.5 hover:bg-blue-50 transition-colors"
        >
          Show all stories
        </button>
      )}
    </div>
  )
}

function ErrorState({ onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="w-12 h-12 rounded bg-error-container flex items-center justify-center mb-4">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-error">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4M12 16h.01" />
        </svg>
      </div>
      <p className="font-sans text-body-md font-medium text-on-surface mb-1">
        Failed to load stories
      </p>
      <p className="text-metadata text-on-surface-variant mb-4">
        The backend may be unavailable. Check that the server is running.
      </p>
      <button
        onClick={onRetry}
        className="text-metadata font-medium text-lean-left border border-lean-left rounded px-4 py-1.5 hover:bg-blue-50 transition-colors"
      >
        Retry
      </button>
    </div>
  )
}

// ─── Home page ───────────────────────────────────────────────────────────────

export default function Home() {
  const [activeCategory, setActiveCategory] = useState('All')
  const [reloadTick, setReloadTick] = useState(0)
  const { status, stories, error } = useStories({
    category: activeCategory === 'All' ? undefined : activeCategory,
    limit: 20,
    refreshKey: reloadTick,
  })

  const [featured, ...rest] = stories
  const sidebarStories = rest.slice(0, 3)
  const gridStories = rest.slice(3)

  function handleRetry() {
    setReloadTick(tick => tick + 1)
  }

  function clearCategoryFilter() {
    setActiveCategory('All')
  }

  return (
    <div className="min-h-screen bg-surface flex flex-col">
      {/* ── Nav ── */}
      <header className="sticky top-0 z-10 border-b border-border bg-surface-lowest">
        <div className="max-w-container mx-auto px-margin-edge flex items-center h-14 gap-8">
          <span className="font-headline text-[22px] font-semibold text-on-surface shrink-0 select-none">
            Perspectives
          </span>

          <nav className="flex items-center gap-0.5 flex-1 overflow-x-auto scrollbar-none">
            {ALL_CATEGORIES.map(cat => (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                className={`shrink-0 px-3 py-1.5 rounded text-metadata font-medium transition-colors ${
                  activeCategory === cat
                    ? 'bg-surface-container text-on-surface'
                    : 'text-on-surface-variant hover:text-on-surface hover:bg-surface-low'
                }`}
              >
                {cat}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-1 text-on-surface-variant shrink-0">
            <button className="p-1.5 rounded hover:bg-surface-low transition-colors" aria-label="Search">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8" />
                <path d="m21 21-4.35-4.35" />
              </svg>
            </button>
            <button className="p-1.5 rounded hover:bg-surface-low transition-colors" aria-label="Settings">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="3" />
                <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
              </svg>
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-container mx-auto px-margin-edge py-8 flex-1 w-full">

        {/* ── Hero ── */}
        {status === 'loading' && <HeroSkeleton />}

        {status === 'ready' && featured && activeCategory === 'All' && (
          <section className="grid grid-cols-1 lg:grid-cols-[1fr_300px] gap-4 mb-12">
            <HeroCard story={featured} />
            <div className="flex flex-col gap-4">
              {sidebarStories.map(s => (
                <SidebarCard key={s.story_id} story={s} />
              ))}
            </div>
          </section>
        )}

        {/* ── Story grid ── */}
        {status === 'error' ? (
          <ErrorState onRetry={handleRetry} />
        ) : status === 'ready' && gridStories.length === 0 && stories.length === 0 ? (
          <EmptyState
            category={activeCategory === 'All' ? null : activeCategory}
            onClearFilter={clearCategoryFilter}
          />
        ) : (
          <section>
            <div className="flex items-baseline justify-between mb-5">
              <div>
                <h2 className="font-headline text-h4 font-semibold text-on-surface">
                  {activeCategory === 'All' ? 'Top Clustered News' : activeCategory}
                </h2>
                <p className="text-metadata text-on-surface-variant mt-0.5">
                  Most covered stories across the spectrum
                </p>
              </div>
            </div>

            {status === 'loading' ? (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                {Array.from({ length: 6 }).map((_, i) => (
                  <StoryCardSkeleton key={i} />
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                {(activeCategory === 'All' ? gridStories : stories).map(s => (
                  <StoryCard key={s.story_id} story={s} />
                ))}
              </div>
            )}
          </section>
        )}
      </main>

      {/* ── Footer ── */}
      <footer className="border-t border-border py-5 mt-16">
        <div className="max-w-container mx-auto px-margin-edge flex items-center justify-between">
          <span className="font-headline text-[18px] text-on-surface-variant select-none">Perspectives</span>
          <p className="text-metadata text-on-surface-variant">
            AI-synthesized news intelligence · Not a news source
          </p>
        </div>
      </footer>
    </div>
  )
}

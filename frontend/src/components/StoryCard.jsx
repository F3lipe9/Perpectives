import { Link } from 'react-router-dom'

const CATEGORY_STYLES = {
  Politics: 'bg-blue-50 text-blue-700',
  Economy: 'bg-emerald-50 text-emerald-700',
  World: 'bg-violet-50 text-violet-700',
  Tech: 'bg-orange-50 text-orange-700',
  Science: 'bg-teal-50 text-teal-700',
}

function CategoryBadge({ category }) {
  const style = CATEGORY_STYLES[category] ?? 'bg-surface-container text-on-surface-variant'
  return (
    <span className={`inline-block text-label-sm px-2 py-0.5 rounded ${style}`}>
      {category?.toUpperCase()}
    </span>
  )
}

function formatAge(isoDate) {
  const hours = Math.floor((Date.now() - new Date(isoDate)) / 3_600_000)
  if (hours < 1) return 'Just now'
  if (hours < 24) return `${hours}h ago`
  return `${Math.floor(hours / 24)}d ago`
}

export { CategoryBadge, formatAge }

export default function StoryCard({ story }) {
  return (
    <Link
      to={`/stories/${story.story_id}`}
      className="flex flex-col border border-border rounded bg-surface-lowest hover:bg-surface-low transition-colors p-4 gap-2 min-h-[180px]"
    >
      <div className="flex items-start justify-between gap-3">
        <CategoryBadge category={story.category} />
        <span className="text-label-sm font-medium text-on-surface-variant whitespace-nowrap">
          ↑ {story.trending_score}
        </span>
      </div>

      <h3 className="font-headline text-[17px] leading-snug font-semibold text-on-surface line-clamp-3 flex-1">
        {story.title}
      </h3>

      <div className="flex items-center justify-between text-metadata text-on-surface-variant pt-1 border-t border-border">
        <span>{story.source_count} {story.source_count === 1 ? 'source' : 'sources'}</span>
        <span>{formatAge(story.created_at)}</span>
      </div>
    </Link>
  )
}

function Skeleton({ className }) {
  return <div className={`bg-surface-highest animate-pulse rounded ${className}`} />
}

function SourcePanelSkeleton() {
  return (
    <section className="mt-10">
      <Skeleton className="h-5 w-48 mb-5" />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[0, 1, 2].map(col => (
          <div key={col} className="space-y-3">
            <Skeleton className="h-4 w-28" />
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        ))}
      </div>
    </section>
  )
}

const BIAS_CONFIG = {
  LEFT:   { label: 'Left Leaning',  accent: 'border-lean-left',   text: 'text-lean-left' },
  CENTER: { label: 'Center',        accent: 'border-lean-center',  text: 'text-lean-center' },
  RIGHT:  { label: 'Right Leaning', accent: 'border-lean-right',   text: 'text-lean-right' },
}

function ArticleCard({ article, biasText }) {
  const date = article.published_at
    ? new Date(article.published_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    : null

  return (
    <a
      href={article.url}
      target="_blank"
      rel="noopener noreferrer"
      className="block border border-border rounded p-3 bg-surface-lowest hover:bg-surface-low transition-colors group"
    >
      {article.source_name && (
        <p className={`text-label-sm uppercase tracking-wide ${biasText} mb-1`}>
          {article.source_name}
        </p>
      )}
      <p className="text-metadata font-medium text-on-surface leading-snug group-hover:underline line-clamp-3">
        {article.headline}
      </p>
      {date && (
        <p className="text-metadata text-on-surface-variant mt-2">{date}</p>
      )}
    </a>
  )
}

export default function SourcePanel({ articles, status }) {
  if (status === 'loading' || status === 'idle') return <SourcePanelSkeleton />
  if (status === 'error' || articles.length === 0) return null

  const grouped = { LEFT: [], CENTER: [], RIGHT: [] }
  articles.forEach(a => grouped[a.bias_label]?.push(a))
  const visibleGroups = Object.entries(BIAS_CONFIG).filter(([bias]) => grouped[bias].length > 0)

  return (
    <section className="mt-10">
      <h2 className="text-h4 font-headline text-on-surface mb-5">Comparative Coverage</h2>
      <div
        className="grid grid-cols-1 gap-4 md:[grid-template-columns:repeat(var(--columns),minmax(0,1fr))]"
        style={{ '--columns': visibleGroups.length }}
      >
        {visibleGroups.map(([bias, cfg]) => (
          <div key={bias}>
            <p className={`text-label-sm uppercase tracking-widest mb-3 ${cfg.text}`}>
              {cfg.label}
            </p>
            <div className="space-y-3">
              {grouped[bias].map(article => (
                <ArticleCard
                  key={article.article_id}
                  article={article}
                  biasText={cfg.text}
                />
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}

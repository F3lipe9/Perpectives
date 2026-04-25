function Skeleton({ className }) {
  return <div className={`bg-surface-highest animate-pulse rounded ${className}`} />
}

function SummarySkeleton() {
  return (
    <div className="space-y-4 mb-8">
      {/* What happened skeleton */}
      <div className="border border-border rounded p-6 bg-surface-lowest">
        <div className="flex justify-between items-start mb-5">
          <Skeleton className="h-3 w-28" />
          <Skeleton className="h-6 w-44" />
        </div>
        <div className="space-y-2">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-11/12" />
          <Skeleton className="h-4 w-4/5" />
        </div>
      </div>
      {/* Why it matters skeleton */}
      <div className="border border-border rounded p-6 bg-surface-lowest">
        <Skeleton className="h-3 w-32 mb-5" />
        <div className="space-y-2">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-3/4" />
        </div>
      </div>
      {/* Stakeholders skeleton */}
      <div className="border border-border rounded p-6 bg-surface-lowest">
        <Skeleton className="h-3 w-36 mb-4" />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {[0, 1, 2, 3].map(i => (
            <div key={i} className="border border-border rounded p-3 space-y-1.5">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-3 w-full" />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function AISynthesizedBadge() {
  return (
    <span className="inline-flex items-center gap-1.5 text-label-sm text-on-surface-variant border border-border rounded px-2.5 py-1 bg-surface-container whitespace-nowrap">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" className="w-3 h-3 shrink-0">
        <path d="M7.657 6.247c.11-.33.576-.33.686 0l.645 1.937a2.89 2.89 0 0 0 1.829 1.828l1.936.645c.33.11.33.576 0 .686l-1.937.645a2.89 2.89 0 0 0-1.828 1.829l-.645 1.936a.361.361 0 0 1-.686 0l-.645-1.937a2.89 2.89 0 0 0-1.828-1.828l-1.937-.645a.361.361 0 0 1 0-.686l1.937-.645a2.89 2.89 0 0 0 1.828-1.828l.645-1.937zM3.794 1.148a.217.217 0 0 1 .412 0l.387 1.162c.173.518.579.924 1.097 1.097l1.162.387a.217.217 0 0 1 0 .412l-1.162.387A1.734 1.734 0 0 0 4.593 5.69l-.387 1.162a.217.217 0 0 1-.412 0L3.407 5.69A1.734 1.734 0 0 0 2.31 4.593l-1.162-.387a.217.217 0 0 1 0-.412l1.162-.387A1.734 1.734 0 0 0 3.407 2.31l.387-1.162zM10.863.099a.145.145 0 0 1 .274 0l.258.774c.115.346.386.617.732.732l.774.258a.145.145 0 0 1 0 .274l-.774.258a1.156 1.156 0 0 0-.732.732l-.258.774a.145.145 0 0 1-.274 0l-.258-.774a1.156 1.156 0 0 0-.732-.732L9.1 2.137a.145.145 0 0 1 0-.274l.774-.258c.346-.115.617-.386.732-.732L10.863.1z" />
      </svg>
      AI-Synthesized Context
    </span>
  )
}

function StakeholderCard({ stakeholder }) {
  return (
    <div className="border border-border rounded p-3 bg-surface-lowest">
      <p className="text-label-sm uppercase tracking-wide text-on-surface-variant mb-1">
        {stakeholder.role}
      </p>
      <p className="text-metadata font-medium text-on-surface">{stakeholder.name}</p>
      {stakeholder.position && (
        <p className="text-metadata text-on-surface-variant mt-1 leading-snug">
          {stakeholder.position}
        </p>
      )}
    </div>
  )
}

function parseStakeholders(raw) {
  if (!raw) return []
  try {
    return typeof raw === 'string' ? JSON.parse(raw) : raw
  } catch {
    return []
  }
}

export default function SummaryBox({ summary, status }) {
  if (status === 'loading' || status === 'idle') return <SummarySkeleton />

  if (status === 'error') {
    return (
      <div className="border border-border rounded p-6 mb-8 text-metadata text-on-surface-variant bg-surface-lowest">
        Summary could not be generated. Please try again later.
      </div>
    )
  }

  const stakeholders = parseStakeholders(summary.stakeholders)

  return (
    <div className="mb-8 space-y-4">
      {/* What Happened */}
      <div className="border border-border rounded p-6 bg-surface-lowest">
        <div className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-3 mb-4">
          <h2 className="text-label-sm uppercase tracking-widest text-on-surface-variant">
            What Happened
          </h2>
          <AISynthesizedBadge />
        </div>
        <p className="text-body-md text-on-surface leading-relaxed">{summary.what_happened}</p>
      </div>

      {/* Why It Matters */}
      <div className="border border-border rounded p-6 bg-surface-lowest">
        <h2 className="text-label-sm uppercase tracking-widest text-on-surface-variant mb-4">
          Why It Matters
        </h2>
        <p className="text-body-md text-on-surface leading-relaxed">{summary.why_it_matters}</p>
      </div>

      {/* Key Stakeholders */}
      {stakeholders.length > 0 && (
        <div className="border border-border rounded p-6 bg-surface-lowest">
          <h2 className="text-label-sm uppercase tracking-widest text-on-surface-variant mb-4">
            Key Stakeholders
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {stakeholders.map((s, i) => (
              <StakeholderCard key={i} stakeholder={s} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

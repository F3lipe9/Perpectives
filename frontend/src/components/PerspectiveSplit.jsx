const COLUMN_CONFIG = {
  left: {
    key: 'framing_left',
    label: 'Left Leaning',
    accent: 'border-lean-left',
    text: 'text-lean-left',
    dot: 'bg-lean-left',
  },
  center: {
    key: 'framing_center',
    label: 'Center',
    accent: 'border-lean-center',
    text: 'text-lean-center',
    dot: 'bg-lean-center',
  },
  right: {
    key: 'framing_right',
    label: 'Right Leaning',
    accent: 'border-lean-right',
    text: 'text-lean-right',
    dot: 'bg-lean-right',
  },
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

function FramingColumn({ config, text }) {
  const bullets = text.split('\n').map(b => b.replace(/^[-•*]\s*/, '').trim()).filter(Boolean)

  return (
    <div className={`border-t-2 ${config.accent} pt-4`}>
      <p className={`text-label-sm uppercase tracking-widest ${config.text} mb-4`}>
        {config.label}
      </p>
      <ul className="space-y-3">
        {bullets.map((bullet, i) => (
          <li key={i} className="flex gap-2.5 text-metadata text-on-surface leading-relaxed">
            <span className={`mt-1.5 w-1.5 h-1.5 rounded shrink-0 ${config.dot}`} />
            {bullet}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function PerspectiveSplit({ summary }) {
  const cols = Object.values(COLUMN_CONFIG).filter(
    cfg => summary[cfg.key]?.trim()
  )

  if (cols.length === 0) return null

  return (
    <section className="border border-border rounded p-6 bg-surface-lowest mb-4">
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-3 mb-6">
        <h2 className="text-h4 font-headline text-on-surface">
          How the Story is Being Framed
        </h2>
        <AISynthesizedBadge />
      </div>
      <div
        className="grid grid-cols-1 gap-6 md:[grid-template-columns:repeat(var(--columns),minmax(0,1fr))]"
        style={{ '--columns': cols.length }}
      >
        {cols.map(cfg => (
          <FramingColumn key={cfg.key} config={cfg} text={summary[cfg.key]} />
        ))}
      </div>
    </section>
  )
}

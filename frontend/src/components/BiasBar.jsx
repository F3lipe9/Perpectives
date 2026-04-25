const BIAS = {
  LEFT:   { label: 'Left',   color: 'bg-lean-left',    text: 'text-lean-left' },
  CENTER: { label: 'Center', color: 'bg-lean-center',  text: 'text-lean-center' },
  RIGHT:  { label: 'Right',  color: 'bg-lean-right',   text: 'text-lean-right' },
}

export default function BiasBar({ articles }) {
  const counts = { LEFT: 0, CENTER: 0, RIGHT: 0 }
  articles.forEach(a => { if (counts[a.bias_label] !== undefined) counts[a.bias_label]++ })
  const total = articles.length || 1

  return (
    <div className="border border-border rounded p-4 bg-surface-lowest mb-5">
      <p className="text-label-sm uppercase tracking-widest text-on-surface-variant mb-3">
        Source Breakdown
      </p>
      <div className="flex h-2 rounded overflow-hidden gap-0.5 mb-2">
        {Object.entries(BIAS).map(([key, cfg]) => (
          counts[key] > 0 && (
            <div
              key={key}
              className={`${cfg.color} transition-all`}
              style={{ width: `${(counts[key] / total) * 100}%` }}
            />
          )
        ))}
      </div>
      <div className="flex justify-between text-metadata">
        {Object.entries(BIAS).map(([key, cfg]) => (
          <span key={key} className={`${cfg.text} font-medium`}>
            {counts[key]} {cfg.label}
          </span>
        ))}
      </div>
    </div>
  )
}

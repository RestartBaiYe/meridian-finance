import React from 'react';

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className = '' }) => (
  <div
    className={`rounded-xl border border-slate-200/90 bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-surfaceDark ${className}`}
  >
    {children}
  </div>
);

export const KpiCard: React.FC<{
  label: string;
  value: string;
  sublabel?: string;
  tone?: 'neutral' | 'emerald' | 'amber' | 'crimson' | 'blue';
  icon?: React.ReactNode;
}> = ({ label, value, sublabel, tone = 'neutral', icon }) => {
  const toneClasses = {
    neutral: 'text-slate-900 dark:text-slate-50',
    emerald: 'text-emerald-700 dark:text-emerald-400',
    amber: 'text-amber-700 dark:text-amber-400',
    crimson: 'text-red-700 dark:text-red-400',
    blue: 'text-blue-700 dark:text-blue-400',
  }[tone];

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-[0.08em] text-slate-500 dark:text-slate-400">
          {label}
        </span>
        {icon && <div className="text-slate-400 dark:text-slate-500">{icon}</div>}
      </div>
      <div className={`mt-2 font-mono text-2xl font-semibold tracking-tight tabular-nums ${toneClasses}`}>
        {value}
      </div>
      {sublabel && (
        <p className="mt-1.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">{sublabel}</p>
      )}
    </Card>
  );
};

export const SectionTitle: React.FC<{
  eyebrow?: string;
  title: string;
  description?: string;
  right?: React.ReactNode;
}> = ({ eyebrow, title, description, right }) => (
  <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
    <div>
      {eyebrow && (
        <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700 dark:text-emerald-400">
          {eyebrow}
        </div>
      )}
      <h2 className="mt-1 font-serif text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-50 sm:text-[28px]">
        {title}
      </h2>
      {description && (
        <p className="mt-1.5 max-w-3xl text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          {description}
        </p>
      )}
    </div>
    {right && <div className="shrink-0">{right}</div>}
  </div>
);

export const StatusPill: React.FC<{
  children: React.ReactNode;
  tone?: 'emerald' | 'amber' | 'crimson' | 'blue' | 'slate';
}> = ({ children, tone = 'slate' }) => {
  const styles = {
    emerald:
      'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/50 dark:text-emerald-300',
    amber:
      'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/50 dark:text-amber-300',
    crimson:
      'border-red-200 bg-red-50 text-red-800 dark:border-red-800/60 dark:bg-red-950/50 dark:text-red-300',
    blue:
      'border-blue-200 bg-blue-50 text-blue-800 dark:border-blue-800/60 dark:bg-blue-950/50 dark:text-blue-300',
    slate:
      'border-slate-200 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-300',
  }[tone];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${styles}`}
    >
      {children}
    </span>
  );
};

export const CorrelationHeatmap: React.FC<{
  tickers: string[];
  matrix: number[][] | null;
}> = ({ tickers, matrix }) => {
  if (!matrix || matrix.length === 0) {
    return (
      <div className="flex h-52 items-center justify-center text-sm text-slate-500">
        Insufficient observations in this regime to estimate a correlation matrix.
      </div>
    );
  }

  const cellBg = (v: number, isDiag: boolean): string => {
    if (isDiag) return 'rgba(15, 23, 42, 0.08)';
    if (v >= 0) {
      const a = Math.min(0.88, Math.max(0.08, v * 0.85));
      return v > 0.6
        ? `rgba(185, 28, 28, ${a})`
        : `rgba(217, 119, 6, ${a * 0.78})`;
    }
    const a = Math.min(0.85, Math.max(0.1, Math.abs(v) * 0.9));
    return `rgba(13, 122, 95, ${a})`;
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-1 text-center font-mono text-[11px] tabular-nums">
        <thead>
          <tr>
            <th className="w-12" />
            {tickers.map((t) => (
              <th key={t} className="px-1 py-1 font-semibold text-slate-600 dark:text-slate-300">
                {t}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {tickers.map((rowT, i) => (
            <tr key={rowT}>
              <th className="pr-2 text-right font-semibold text-slate-600 dark:text-slate-300">{rowT}</th>
              {tickers.map((colT, j) => {
                const val = matrix[i]?.[j] ?? 0;
                const isDiag = i === j;
                const highContrast = !isDiag && (val > 0.55 || val < -0.45);
                return (
                  <td
                    key={colT}
                    title={`${rowT} vs ${colT}: ${val.toFixed(2)}`}
                    style={{ backgroundColor: cellBg(val, isDiag) }}
                    className={`rounded-md px-1.5 py-2 transition-transform hover:scale-105 ${
                      isDiag
                        ? 'font-medium text-slate-400 dark:text-slate-500'
                        : highContrast
                          ? 'font-semibold text-white'
                          : 'font-medium text-slate-900 dark:text-slate-100'
                    }`}
                  >
                    {val.toFixed(2)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500 dark:text-slate-400">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-emerald-700/80" /> Negative (Diversifying Hedge)
          </span>
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-amber-600/60" /> Moderate Positive
          </span>
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-red-700/80" /> High Contagion (&gt;0.60)
          </span>
        </div>
        <span>Hover any cell for exact pairwise correlation</span>
      </div>
    </div>
  );
};

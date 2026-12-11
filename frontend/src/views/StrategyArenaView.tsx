import React, { useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  CheckCircle2,
  Download,
  Play,
  RefreshCw,
  ShieldAlert,
  SlidersHorizontal,
} from 'lucide-react';
import { Card, SectionTitle, StatusPill } from '../components/MetricPrimitives';
import type { ArenaPayload, ArenaRequestParams, MetaPayload } from '../types/meridian';
import { fmtDollar, fmtNum, fmtPct, getAssetColor, renderInlineBold } from '../utils/format';

interface StrategyArenaViewProps {
  meta: MetaPayload | null;
  arena: ArenaPayload | null;
  params: ArenaRequestParams;
  loading: boolean;
  onParamsChange: (next: ArenaRequestParams) => void;
  onRun: (next?: ArenaRequestParams) => void;
  onExportDossier: () => void;
}

export const StrategyArenaView: React.FC<StrategyArenaViewProps> = ({
  meta,
  arena,
  params,
  loading,
  onParamsChange,
  onRun,
  onExportDossier,
}) => {
  const [logScale, setLogScale] = useState(true);
  const [secondaryChart, setSecondaryChart] = useState<'drawdown' | 'rolling_sharpe' | 'annual'>('drawdown');
  const [hiddenStrategies, setHiddenStrategies] = useState<Record<string, boolean>>({});

  const toggleStrategy = (sid: string) => {
    setHiddenStrategies((prev) => ({ ...prev, [sid]: !prev[sid] }));
  };

  // Flatten timeseries for Recharts + compute contiguous causal HMM Crisis spans for ReferenceArea shading
  const { chartData, crisisBands } = useMemo(() => {
    if (!arena) return { chartData: [], crisisBands: [] as Array<{ x1: string; x2: string }> };
    const rows = arena.timeseries.map((pt) => {
      const flat: Record<string, any> = {
        date: pt.date,
        regime: pt.regime,
      };
      for (const s of arena.strategies_meta) {
        flat[`eq_${s.id}`] = pt.equity[s.id];
        flat[`dd_${s.id}`] = pt.drawdown_pct[s.id];
        flat[`rs_${s.id}`] = pt.rolling_sharpe[s.id];
      }
      return flat;
    });

    const bands: Array<{ x1: string; x2: string }> = [];
    let bandStart: string | null = null;
    for (let i = 0; i < rows.length; i++) {
      if (rows[i].regime === 2 && bandStart === null) {
        bandStart = rows[i].date;
      } else if (rows[i].regime !== 2 && bandStart !== null) {
        bands.push({ x1: bandStart, x2: rows[i - 1].date });
        bandStart = null;
      }
    }
    if (bandStart !== null && rows.length > 0) {
      bands.push({ x1: bandStart, x2: rows[rows.length - 1].date });
    }
    return { chartData: rows, crisisBands: bands };
  }, [arena]);

  const focusMeta = arena?.strategies_meta.find((s) => s.id === arena.meta.focus_strategy);
  const focusLatestWeights = arena ? arena.latest_weights[arena.meta.focus_strategy] || {} : {};
  const sortedLatestWeights = Object.entries(focusLatestWeights).sort((a, b) => b[1] - a[1]);

  return (
    <div className="space-y-6">
      <SectionTitle
        eyebrow="01 · Portfolios & Walk-Forward Testing"
        title="Multi-Strategy Walk-Forward Arena"
        description="Compare 6 long-only allocation engines strictly out-of-sample with T+1 execution lag, daily weight drift, proportional transaction costs, and time-varying U.S. Treasury risk-free rates."
        right={
          <button
            onClick={onExportDossier}
            disabled={!arena || loading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Export Research Dossier (.md)
          </button>
        }
      />

      {/* Interactive Configuration Deck */}
      <Card className="p-4 sm:p-5">
        <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500 dark:text-slate-400">
          <SlidersHorizontal className="h-3.5 w-3.5" /> Backtest Controls &amp; Realism Parameters
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <label className="block lg:col-span-2">
            <span className="text-[11px] font-medium text-slate-600 dark:text-slate-400">Market Universe</span>
            <select
              value={params.universe_id}
              onChange={(e) => {
                const nextU = e.target.value;
                const nextStart = nextU === 'synthetic_null' ? '2012-01-03' : '2007-06-01';
                onParamsChange({ ...params, universe_id: nextU, start_date: nextStart, end_date: null });
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            >
              {(meta?.universes || []).map((u) => (
                <option key={u.id} value={u.id}>
                  {u.title}
                </option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="text-[11px] font-medium text-slate-600 dark:text-slate-400">Start Date</span>
            <input
              type="date"
              value={params.start_date || '2007-06-01'}
              onChange={(e) => onParamsChange({ ...params, start_date: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
          </label>

          <label className="block">
            <span className="text-[11px] font-medium text-slate-600 dark:text-slate-400">Rebalance Cadence</span>
            <select
              value={params.rebalance_freq}
              onChange={(e) => onParamsChange({ ...params, rebalance_freq: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            >
              <option value="weekly">Weekly (5d)</option>
              <option value="monthly">Monthly (21d)</option>
              <option value="quarterly">Quarterly (63d)</option>
            </select>
          </label>

          <label className="block">
            <span className="text-[11px] font-medium text-slate-600 dark:text-slate-400">
              Cost + Slippage ({params.cost_bps + params.slippage_bps} bps)
            </span>
            <div className="mt-1 flex items-center gap-2">
              <input
                type="range"
                min={0}
                max={75}
                step={5}
                value={params.cost_bps}
                onChange={(e) => onParamsChange({ ...params, cost_bps: Number(e.target.value) })}
                className="w-full"
              />
              <span className="w-12 text-right font-mono text-xs font-semibold text-slate-700 dark:text-slate-200">
                {params.cost_bps}+{params.slippage_bps}
              </span>
            </div>
          </label>

          <div className="flex items-end">
            <button
              onClick={() => onRun()}
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-meridian-600 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-meridian-700 disabled:opacity-60 dark:bg-emerald-600 dark:hover:bg-emerald-500"
            >
              {loading ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              {loading ? 'Running...' : 'Run Backtest'}
            </button>
          </div>
        </div>

        {/* Execution Lag + Focus Strategy quick row */}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs dark:border-slate-800/80">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-slate-500 dark:text-slate-400">Focus Strategy for Attribution:</span>
            {(arena?.strategies_meta || meta?.strategies || []).map((s) => (
              <button
                key={s.id}
                onClick={() => {
                  const next = { ...params, focus_strategy: s.id };
                  onParamsChange(next);
                  onRun(next);
                }}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold transition ${
                  params.focus_strategy === s.id
                    ? 'border-emerald-600 bg-emerald-50 text-emerald-800 dark:border-emerald-500 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'border-slate-200 text-slate-600 hover:border-slate-300 dark:border-slate-700 dark:text-slate-300'
                }`}
              >
                <span className="mr-1.5 inline-block h-2 w-2 rounded-full" style={{ backgroundColor: s.color }} />
                {s.name}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <span className="text-slate-500 dark:text-slate-400">Execution Lag:</span>
            {[1, 2].map((lag) => (
              <button
                key={lag}
                onClick={() => onParamsChange({ ...params, execution_lag_days: lag })}
                className={`rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${
                  params.execution_lag_days === lag
                    ? 'bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900'
                    : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                T+{lag}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {/* Main Equity Curve with Shaded Causal HMM Crisis Bands */}
      {arena && (
        <Card className="p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                Walk-Forward Cumulative Wealth ({fmtDollar(arena.meta.initial_capital)} Initial · Net of Friction)
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Red shaded regions mark periods where the strictly causal Forward-Filtered HMM assigned Crisis regime
                dominance. Click legend pills to toggle strategies.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setLogScale((v) => !v)}
                className="rounded-lg border border-slate-200 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Scale: {logScale ? 'Logarithmic' : 'Linear'}
              </button>
            </div>
          </div>

          <div className="mb-3 flex flex-wrap gap-2">
            {arena.strategies_meta.map((s) => {
              const hidden = !!hiddenStrategies[s.id];
              return (
                <button
                  key={s.id}
                  onClick={() => toggleStrategy(s.id)}
                  className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                    hidden
                      ? 'border-slate-200 bg-slate-50 text-slate-400 line-through dark:border-slate-800 dark:bg-slate-900/50'
                      : 'border-slate-200 bg-white text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100'
                  }`}
                >
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: hidden ? '#94A3B8' : s.color }} />
                  {s.name}
                </button>
              );
            })}
          </div>

          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 10, right: 16, left: 4, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.22} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                <YAxis
                  scale={logScale ? 'log' : 'auto'}
                  domain={['auto', 'auto']}
                  tickFormatter={(v) => `$${Number(v).toLocaleString()}`}
                  tick={{ fontSize: 11 }}
                  width={68}
                  stroke="#94A3B8"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(15, 23, 42, 0.94)',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    color: '#F8FAFC',
                    fontSize: '12px',
                  }}
                  formatter={(value: any, name: string) => [fmtDollar(Number(value), 0), name]}
                />
                {crisisBands.map((b, i) => (
                  <ReferenceArea key={i} x1={b.x1} x2={b.x2} fill="#EF4444" fillOpacity={0.11} />
                ))}
                {arena.strategies_meta.map(
                  (s) =>
                    !hiddenStrategies[s.id] && (
                      <Line
                        key={s.id}
                        type="monotone"
                        dataKey={`eq_${s.id}`}
                        name={s.name}
                        stroke={s.color}
                        strokeWidth={s.id === arena.meta.focus_strategy ? 2.8 : 1.7}
                        strokeDasharray={s.category === 'Baseline' ? '5 4' : undefined}
                        dot={false}
                        isAnimationActive={false}
                      />
                    )
                )}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      {/* Secondary Chart Tabs: Drawdown / Rolling Sharpe / Calendar Year Returns */}
      {arena && (
        <Card className="p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              {secondaryChart === 'drawdown'
                ? 'Underwater Drawdown Profile (%)'
                : secondaryChart === 'rolling_sharpe'
                  ? 'Rolling 12-Month Out-of-Sample Sharpe Ratio'
                  : 'Calendar Year Net Returns (%)'}
            </h3>
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 dark:border-slate-700 dark:bg-slate-900">
              {[
                { id: 'drawdown', label: 'Drawdowns' },
                { id: 'rolling_sharpe', label: 'Rolling 12M Sharpe' },
                { id: 'annual', label: 'Annual Returns' },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setSecondaryChart(t.id as any)}
                  className={`rounded-md px-3 py-1 text-xs font-semibold transition ${
                    secondaryChart === t.id
                      ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-white'
                      : 'text-slate-500 hover:text-slate-800 dark:text-slate-400'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              {secondaryChart === 'annual' ? (
                <BarChart data={arena.annual_returns} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.22} />
                  <XAxis dataKey="year" tick={{ fontSize: 11 }} stroke="#94A3B8" />
                  <YAxis tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} width={46} stroke="#94A3B8" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.94)',
                      border: '1px solid #334155',
                      borderRadius: '10px',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                    formatter={(v: any, name: string) => [`${Number(v).toFixed(1)}%`, name]}
                  />
                  <ReferenceLine y={0} stroke="#64748B" />
                  {['benchmark_60_40', 'hrp', 'meridian_hmm_hrp', 'meridian_conformal_bl'].map((sid) => {
                    const sm = arena.strategies_meta.find((x) => x.id === sid);
                    if (!sm || hiddenStrategies[sid]) return null;
                    return <Bar key={sid} dataKey={sid} name={sm.name} fill={sm.color} radius={[3, 3, 0, 0]} />;
                  })}
                </BarChart>
              ) : (
                <LineChart data={chartData} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.22} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                  <YAxis
                    tickFormatter={(v) => (secondaryChart === 'drawdown' ? `${v}%` : fmtNum(Number(v), 1))}
                    tick={{ fontSize: 11 }}
                    width={54}
                    stroke="#94A3B8"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.94)',
                      border: '1px solid #334155',
                      borderRadius: '10px',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                    formatter={(v: any, name: string) => [
                      secondaryChart === 'drawdown' ? `${Number(v).toFixed(2)}%` : fmtNum(Number(v), 2),
                      name,
                    ]}
                  />
                  <ReferenceLine y={0} stroke="#64748B" strokeDasharray="3 3" />
                  {arena.strategies_meta.map(
                    (s) =>
                      !hiddenStrategies[s.id] && (
                        <Line
                          key={s.id}
                          type="monotone"
                          dataKey={secondaryChart === 'drawdown' ? `dd_${s.id}` : `rs_${s.id}`}
                          name={s.name}
                          stroke={s.color}
                          strokeWidth={s.id === arena.meta.focus_strategy ? 2.5 : 1.5}
                          dot={false}
                          isAnimationActive={false}
                        />
                      )
                  )}
                </LineChart>
              )}
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      {/* Full Quantitative Comparison Table */}
      {arena && (
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200/90 px-5 py-4 dark:border-slate-800">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Empirical Comparison Matrix (with Stationary Block-Bootstrap 95% CIs &amp; DSR)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Click any row to inspect its allocation history and grounded limitations brief.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/90 text-[11px] uppercase tracking-wider text-slate-500 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3 font-semibold">Strategy</th>
                  <th className="px-3 py-3 text-right font-semibold">CAGR</th>
                  <th className="px-3 py-3 text-right font-semibold">Ann. Vol</th>
                  <th className="px-3 py-3 text-right font-semibold">Sharpe (95% CI)</th>
                  <th className="px-3 py-3 text-right font-semibold">Calmar</th>
                  <th className="px-3 py-3 text-right font-semibold">Max DD</th>
                  <th className="px-3 py-3 text-right font-semibold">95% CVaR</th>
                  <th className="px-3 py-3 text-right font-semibold">DSR</th>
                  <th className="px-3 py-3 text-right font-semibold">Turn / yr</th>
                  <th className="px-4 py-3 text-right font-semibold">Cost Drag</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono tabular-nums dark:divide-slate-800/80">
                {arena.strategies_meta.map((s) => {
                  const m = arena.metrics[s.id];
                  const d = arena.dsr[s.id];
                  const b = arena.bootstrap[s.id];
                  const isFocus = s.id === arena.meta.focus_strategy;
                  return (
                    <tr
                      key={s.id}
                      onClick={() => {
                        const next = { ...params, focus_strategy: s.id };
                        onParamsChange(next);
                        onRun(next);
                      }}
                      className={`cursor-pointer transition ${
                        isFocus
                          ? 'bg-emerald-50/70 dark:bg-emerald-950/30'
                          : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
                      }`}
                    >
                      <td className="px-4 py-3 font-sans">
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: s.color }} />
                          <div>
                            <div className="font-semibold text-slate-900 dark:text-slate-100">{s.name}</div>
                            <div className="text-[10px] text-slate-500">{s.category}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-3 py-3 text-right font-semibold text-slate-900 dark:text-slate-100">
                        {fmtPct(m?.cagr)}
                      </td>
                      <td className="px-3 py-3 text-right text-slate-600 dark:text-slate-300">
                        {fmtPct(m?.ann_volatility)}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <div className="font-semibold text-slate-900 dark:text-slate-100">{fmtNum(m?.sharpe)}</div>
                        {b?.sharpe_ci95 && (
                          <div className="text-[10px] text-slate-500">
                            [{b.sharpe_ci95[0].toFixed(2)}, {b.sharpe_ci95[1].toFixed(2)}]
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right text-slate-700 dark:text-slate-300">{fmtNum(m?.calmar)}</td>
                      <td className="px-3 py-3 text-right font-semibold text-red-700 dark:text-red-400">
                        {fmtPct(m?.max_drawdown)}
                      </td>
                      <td className="px-3 py-3 text-right text-slate-700 dark:text-slate-300">
                        {fmtPct(m?.cvar_95_daily)}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <span
                          className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                            (d?.dsr ?? 0) >= 0.8
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                          }`}
                        >
                          {fmtPct(d?.dsr, 1)}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-right text-slate-600 dark:text-slate-300">
                        {fmtPct(m?.annualized_turnover, 0)}
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600 dark:text-slate-300">
                        {fmtPct(m?.cost_drag_ann, 2)}/yr
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Weight Evolution & Latest Allocation */}
      {arena && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Card className="p-5 lg:col-span-2">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Dynamic Asset Allocation Over Time — {focusMeta?.name}
            </h3>
            <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
              Observe how risk capital shifts dynamically across market regimes (100% long-only simplex weights).
            </p>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={arena.weight_timeline} stackOffset="expand">
                  <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                  <YAxis tickFormatter={(v) => `${(Number(v) * 100).toFixed(0)}%`} tick={{ fontSize: 11 }} width={42} stroke="#94A3B8" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.94)',
                      border: '1px solid #334155',
                      borderRadius: '10px',
                      color: '#F8FAFC',
                      fontSize: '11px',
                    }}
                    formatter={(v: any, name: string) => [`${Number(v).toFixed(1)}%`, name]}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  {arena.meta.tickers.map((ticker, idx) => (
                    <Area
                      key={ticker}
                      type="monotone"
                      dataKey={ticker}
                      stackId="1"
                      stroke={getAssetColor(ticker, idx)}
                      fill={getAssetColor(ticker, idx)}
                      fillOpacity={0.85}
                      isAnimationActive={false}
                    />
                  ))}
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card className="p-5">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Latest Rebalance Snapshot
            </h3>
            <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
              End-of-sample educational weights as of {arena.meta.eval_end}.
            </p>
            <div className="space-y-2.5">
              {sortedLatestWeights.map(([ticker, w], idx) => (
                <div key={ticker}>
                  <div className="flex justify-between text-xs">
                    <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">{ticker}</span>
                    <span className="font-mono tabular-nums text-slate-600 dark:text-slate-400">
                      {(w * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div
                      className="h-full rounded-full"
                      style={{ width: `${Math.min(100, w * 100)}%`, backgroundColor: getAssetColor(ticker, idx) }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* Grounded Explanation + Limitations & Verification Checklist */}
      {arena && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card className="p-6">
            <div className="flex items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-emerald-700 dark:text-emerald-400">
                Evidence Synthesis · {arena.explanation.audience.toUpperCase()} VIEW
              </div>
              <StatusPill tone="emerald">{focusMeta?.name}</StatusPill>
            </div>
            <h3 className="mt-2 font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
              {arena.explanation.headline}
            </h3>
            <div className="mt-3 space-y-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
              {arena.explanation.paragraphs.map((p, idx) => (
                <p key={idx}>{renderInlineBold(p)}</p>
              ))}
            </div>

            {arena.explanation.evidence_wins.length > 0 && (
              <div className="mt-5 rounded-lg border border-emerald-200/70 bg-emerald-50/50 p-3.5 dark:border-emerald-900/60 dark:bg-emerald-950/20">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-800 dark:text-emerald-300">
                  <CheckCircle2 className="h-4 w-4" /> Notable Crisis / Regime Wins vs 60/40
                </div>
                <ul className="mt-2 space-y-1 text-xs text-slate-700 dark:text-slate-300">
                  {arena.explanation.evidence_wins.slice(0, 3).map((w, idx) => (
                    <li key={idx}>• {w}</li>
                  ))}
                </ul>
              </div>
            )}
          </Card>

          <Card className="border-amber-200/80 p-6 dark:border-amber-900/60">
            <div className="flex items-center gap-2 text-amber-700 dark:text-amber-400">
              <ShieldAlert className="h-5 w-5" />
              <h3 className="font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
                Failure Modes &amp; Verification Checklist
              </h3>
            </div>
            <div className="mt-4 space-y-3">
              {arena.explanation.failure_modes.map((fm, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-900/50"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-900 dark:text-slate-100">{fm.category}</span>
                    <StatusPill tone="amber">{fm.severity}</StatusPill>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">{fm.detail}</p>
                </div>
              ))}
            </div>

            <div className="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                <AlertCircle className="h-3.5 w-3.5" /> What You Must Independently Verify
              </div>
              <ol className="mt-2 list-decimal space-y-1 pl-4 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                {arena.explanation.verification_checklist.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ol>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};

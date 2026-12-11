import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, Flame, RefreshCw, Shield, Zap } from 'lucide-react';
import { runStressTest } from '../api/client';
import { Card, CorrelationHeatmap, SectionTitle, StatusPill } from '../components/MetricPrimitives';
import type { ArenaPayload } from '../types/meridian';
import { fmtDollar, fmtNum, fmtPct, fmtSignedPct } from '../utils/format';

interface RegimesRiskViewProps {
  arena: ArenaPayload | null;
}

export const RegimesRiskView: React.FC<RegimesRiskViewProps> = ({ arena }) => {
  const [selectedRegime, setSelectedRegime] = useState<'0' | '1' | '2'>('2');
  const [eqShock, setEqShock] = useState(-25);
  const [rateShock, setRateShock] = useState(150);
  const [infShock, setInfShock] = useState(4.0);
  const [corrStress, setCorrStress] = useState(0.55);
  const [stressResult, setStressResult] = useState<any>(null);
  const [stressLoading, setStressLoading] = useState(false);

  const runLiveStress = async (
    eq = eqShock,
    rate = rateShock,
    inf = infShock,
    corr = corrStress
  ) => {
    if (!arena) return;
    setStressLoading(true);
    try {
      const res = await runStressTest({
        strategy_weights: arena.latest_weights,
        equity_shock_pct: eq,
        rate_shock_bps: rate,
        inflation_shock_pct: inf,
        correlation_stress: corr,
      });
      setStressResult(res);
    } catch {
      // handled silently
    } finally {
      setStressLoading(false);
    }
  };

  useEffect(() => {
    if (arena) {
      runLiveStress(eqShock, rateShock, infShock, corrStress);
    }
  }, [arena]);

  if (!arena) {
    return (
      <Card className="p-10 text-center text-sm text-slate-500">
        Loading causal market regime data...
      </Card>
    );
  }

  const regimeMeta = arena.regime_correlations.regimes[selectedRegime];
  const stressBars = stressResult
    ? arena.strategies_meta.map((s) => ({
        id: s.id,
        name: s.name.replace('Meridian ', '').replace(' Benchmark', ''),
        color: s.color,
        impactPct: (stressResult.portfolio_impacts[s.id]?.estimated_return ?? 0) * 100,
        dollars: stressResult.portfolio_impacts[s.id]?.dollar_impact_per_10k ?? 0,
      }))
    : [];

  const applyPresetShock = (eq: number, rate: number, inf: number, corr: number) => {
    setEqShock(eq);
    setRateShock(rate);
    setInfShock(inf);
    setCorrStress(corr);
    runLiveStress(eq, rate, inf, corr);
  };

  return (
    <div className="space-y-6">
      <SectionTitle
        eyebrow="02 · Markets & Risk Anatomy"
        title="Causal Regime Intelligence & Macro Stress Lab"
        description="Inspect how strictly causal Forward-Filtered HMM detects calm, inflationary, and crisis states — why cross-asset correlations spike during crises — and stress-test portfolios against custom macro shocks."
      />

      {/* Causal HMM Posterior Probabilities + Stock-Bond Correlation Flip */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div>
              <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                Causal HMM Regime Posteriors P(Sₜ | X₁:ₜ)
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Expanding-window EM ({arena.meta.hmm_refit_count} refits) + Forward Filter ONLY (zero look-ahead smoothing).
              </p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={arena.timeseries} stackOffset="expand">
                <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                <YAxis tickFormatter={(v) => `${(Number(v) * 100).toFixed(0)}%`} tick={{ fontSize: 11 }} width={42} stroke="#94A3B8" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(15, 23, 42, 0.94)',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    color: '#F8FAFC',
                    fontSize: '12px',
                  }}
                  formatter={(v: any, name: string) => [`${(Number(v) * 100).toFixed(1)}%`, name]}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Area type="monotone" dataKey="p_calm" name="Calm Expansion" stackId="1" stroke="#0D7A5F" fill="#10B981" fillOpacity={0.72} isAnimationActive={false} />
                <Area type="monotone" dataKey="p_transitional" name="Transitional / Inflationary" stackId="1" stroke="#D97706" fill="#F59E0B" fillOpacity={0.75} isAnimationActive={false} />
                <Area type="monotone" dataKey="p_crisis" name="Crisis / Stress" stackId="1" stroke="#B91C1C" fill="#EF4444" fillOpacity={0.82} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <div className="mb-3">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Diversification Contagion &amp; Stock-Bond Correlation Shift
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              When Stock-Bond correlation flips positive (as in 2022 inflation), traditional 60/40 hedges break down simultaneously.
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={arena.timeseries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                <YAxis domain={[-0.85, 0.95]} tick={{ fontSize: 11 }} width={40} stroke="#94A3B8" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(15, 23, 42, 0.94)',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    color: '#F8FAFC',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <ReferenceLine y={0} stroke="#64748B" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="eq_bond_corr_63d" name="63d Stock-Bond Corr" stroke="#2563EB" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="avg_corr_63d" name="63d Avg Cross-Asset Corr" stroke="#D97706" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Regime-Conditional Correlation Matrix Heatmap */}
      <Card className="p-5">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Regime-Conditional Cross-Asset Correlation Matrix
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Switch regimes to compare normal diversification vs. crisis-era correlation spikes across all assets.
            </p>
          </div>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1 dark:border-slate-700 dark:bg-slate-900">
            {[
              { id: '0', label: 'Calm Expansion', dot: '#10B981' },
              { id: '1', label: 'Transitional', dot: '#F59E0B' },
              { id: '2', label: 'Crisis / Stress', dot: '#EF4444' },
            ].map((r) => (
              <button
                key={r.id}
                onClick={() => setSelectedRegime(r.id as any)}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  selectedRegime === r.id
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-white'
                    : 'text-slate-500 hover:text-slate-800 dark:text-slate-400'
                }`}
              >
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: r.dot }} />
                {r.label}
              </button>
            ))}
          </div>
        </div>

        {regimeMeta && (
          <div className="mb-4 flex flex-wrap items-center gap-3 text-xs">
            <StatusPill tone={selectedRegime === '2' ? 'crimson' : selectedRegime === '1' ? 'amber' : 'emerald'}>
              {regimeMeta.name}
            </StatusPill>
            <span className="text-slate-600 dark:text-slate-300">
              Observations: <strong className="font-mono">{regimeMeta.days}</strong> trading days (
              <strong className="font-mono">{fmtPct(regimeMeta.share_pct, 1)}</strong> of sample)
            </span>
            {regimeMeta.avg_pairwise_corr !== null && (
              <span className="text-slate-600 dark:text-slate-300">
                Avg Off-Diagonal Correlation:{' '}
                <strong className="font-mono text-slate-900 dark:text-white">
                  {fmtNum(regimeMeta.avg_pairwise_corr, 3)}
                </strong>
              </span>
            )}
          </div>
        )}

        <CorrelationHeatmap
          tickers={arena.regime_correlations.tickers}
          matrix={regimeMeta?.matrix ?? null}
        />
      </Card>

      {/* Historical Crisis & Expansion Scorecard */}
      {arena.crisis_scorecard.length > 0 && (
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200/90 px-5 py-4 dark:border-slate-800">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Historical Crisis &amp; Expansion Scorecard (Episode Return / Max Drawdown)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Shows transparently both crisis protection (2008, 2020, 2022) AND bull-market concentration lag (2023–2026).
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/90 text-[11px] uppercase tracking-wider text-slate-500 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3 font-semibold">Historical Episode</th>
                  <th className="px-3 py-3 text-right font-semibold">60/40 Baseline</th>
                  <th className="px-3 py-3 text-right font-semibold">Equal Weight</th>
                  <th className="px-3 py-3 text-right font-semibold">Static HRP</th>
                  <th className="px-3 py-3 text-right font-semibold text-emerald-700 dark:text-emerald-400">Meridian HMM-HRP</th>
                  <th className="px-4 py-3 text-right font-semibold text-amber-700 dark:text-amber-400">Conformal BL</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {arena.crisis_scorecard.map((ep) => (
                  <tr key={ep.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900 dark:text-slate-100">{ep.name}</div>
                      <div className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                        {ep.start} → {ep.end} · {ep.note}
                      </div>
                    </td>
                    {['benchmark_60_40', 'equal_weight', 'hrp', 'meridian_hmm_hrp', 'meridian_conformal_bl'].map(
                      (sid) => {
                        const cell = ep.strategies[sid];
                        if (!cell) return <td key={sid} className="px-3 py-3 text-right font-mono">—</td>;
                        return (
                          <td key={sid} className="px-3 py-3 text-right font-mono tabular-nums">
                            <div
                              className={`font-semibold ${
                                cell.total_return >= 0
                                  ? 'text-emerald-700 dark:text-emerald-400'
                                  : 'text-red-700 dark:text-red-400'
                              }`}
                            >
                              {fmtSignedPct(cell.total_return, 1)}
                            </div>
                            <div className="text-[10px] text-slate-500">DD {fmtPct(cell.max_drawdown, 1)}</div>
                          </td>
                        );
                      }
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Interactive Macro Stress-Shock Simulator */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-amber-700 dark:text-amber-400">
              <Zap className="h-3.5 w-3.5" /> Interactive Forward Stress Test
            </div>
            <h3 className="mt-1 font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
              Custom Macro Shock Simulator
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Stress-test every strategy&apos;s latest rebalance weights against hypothetical equity crashes, rate spikes,
              inflation surges, and correlation contagion.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => applyPresetShock(-35, -125, -1.5, 0.4)}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
            >
              <Shield className="mr-1 inline h-3 w-3 text-blue-600" /> 2008 Deflation Crash
            </button>
            <button
              onClick={() => applyPresetShock(-22, 225, 5.5, 0.75)}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
            >
              <Flame className="mr-1 inline h-3 w-3 text-amber-600" /> 2022 Stagflation Shock
            </button>
            <button
              onClick={() => applyPresetShock(-30, 150, 3.0, 0.95)}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
            >
              <AlertTriangle className="mr-1 inline h-3 w-3 text-red-600" /> Correlation-to-1 Panic
            </button>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Sliders */}
          <div className="space-y-4 lg:col-span-5">
            <div>
              <div className="flex justify-between text-xs font-medium">
                <span>Broad Equity Shock</span>
                <span className="font-mono font-semibold text-red-700 dark:text-red-400">{eqShock > 0 ? '+' : ''}{eqShock}%</span>
              </div>
              <input
                type="range"
                min={-55}
                max={20}
                step={1}
                value={eqShock}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setEqShock(v);
                  runLiveStress(v, rateShock, infShock, corrStress);
                }}
                className="mt-1 w-full"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <span>10Y Interest Rate Shock</span>
                <span className="font-mono font-semibold text-amber-700 dark:text-amber-400">{rateShock > 0 ? '+' : ''}{rateShock} bps</span>
              </div>
              <input
                type="range"
                min={-200}
                max={350}
                step={25}
                value={rateShock}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setRateShock(v);
                  runLiveStress(eqShock, v, infShock, corrStress);
                }}
                className="mt-1 w-full"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <span>Inflation Surprise</span>
                <span className="font-mono font-semibold text-orange-700 dark:text-orange-400">{infShock > 0 ? '+' : ''}{infShock.toFixed(1)}%</span>
              </div>
              <input
                type="range"
                min={-3}
                max={10}
                step={0.5}
                value={infShock}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setInfShock(v);
                  runLiveStress(eqShock, rateShock, v, corrStress);
                }}
                className="mt-1 w-full"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <span>Cross-Asset Contagion Stress (Corr → 1)</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">{(corrStress * 100).toFixed(0)}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={corrStress}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setCorrStress(v);
                  runLiveStress(eqShock, rateShock, infShock, v);
                }}
                className="mt-1 w-full"
              />
            </div>

            {stressResult && (
              <div className="rounded-lg border border-amber-200/80 bg-amber-50/50 p-3 text-[11px] leading-relaxed text-slate-600 dark:border-amber-900/50 dark:bg-amber-950/20 dark:text-slate-300">
                <strong className="text-amber-800 dark:text-amber-300">Model Boundary:</strong> {stressResult.model_caveat}
              </div>
            )}
          </div>

          {/* Stress impact chart */}
          <div className="lg:col-span-7">
            <div className="mb-2 flex items-center justify-between text-xs text-slate-500">
              <span>Estimated Portfolio Return Impact (%) per $10,000 invested</span>
              {stressLoading && <RefreshCw className="h-3.5 w-3.5 animate-spin" />}
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stressBars} layout="vertical" margin={{ top: 4, right: 24, left: 10, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.22} />
                  <XAxis type="number" tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} stroke="#94A3B8" />
                  <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={135} stroke="#94A3B8" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.94)',
                      border: '1px solid #334155',
                      borderRadius: '10px',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                    formatter={(v: any, _name: string, props: any) => [
                      `${Number(v).toFixed(2)}% (${fmtDollar(props?.payload?.dollars, 0)} / $10k)`,
                      'Shock Impact',
                    ]}
                  />
                  <ReferenceLine x={0} stroke="#64748B" />
                  <Bar dataKey="impactPct" radius={[0, 4, 4, 0]}>
                    {stressBars.map((entry) => (
                      <Cell key={entry.id} fill={entry.impactPct < 0 ? '#DC2626' : '#0D7A5F'} fillOpacity={0.86} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};

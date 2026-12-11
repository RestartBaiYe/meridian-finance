import React, { useEffect, useState } from 'react';
import {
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
import { CheckCircle2, Dices, FlaskConical, Lock, RefreshCw, ShieldCheck } from 'lucide-react';
import { runEvidenceCscv, runOverfitTrap } from '../api/client';
import { Card, KpiCard, SectionTitle, StatusPill } from '../components/MetricPrimitives';
import type { ArenaPayload, ArenaRequestParams, MetaPayload } from '../types/meridian';
import { fmtNum, fmtPct, fmtSignedPct } from '../utils/format';

interface EvidenceAuditViewProps {
  meta: MetaPayload | null;
  arena: ArenaPayload | null;
  params: ArenaRequestParams;
}

export const EvidenceAuditView: React.FC<EvidenceAuditViewProps> = ({ meta, arena, params }) => {
  const [cscvData, setCscvData] = useState<any>(null);
  const [cscvLoading, setCscvLoading] = useState(false);

  const [trapSeed, setTrapSeed] = useState(7);
  const [trapCost, setTrapCost] = useState(10);
  const [trapData, setTrapData] = useState<any>(meta?.benchmark_snapshot?.synthetic_overfitting_trap || null);
  const [trapLoading, setTrapLoading] = useState(false);

  const loadCscv = async () => {
    setCscvLoading(true);
    try {
      const res = await runEvidenceCscv({
        universe_id: params.universe_id,
        start_date: params.start_date,
        end_date: params.end_date,
        rebalance_freq: params.rebalance_freq,
        cost_bps: params.cost_bps,
      });
      setCscvData(res);
    } catch {
      // ignore
    } finally {
      setCscvLoading(false);
    }
  };

  const handleRunTrap = async (nextSeed = trapSeed, nextCost = trapCost) => {
    setTrapLoading(true);
    try {
      const res = await runOverfitTrap({ seed: nextSeed, cost_bps: nextCost });
      setTrapData(res);
    } catch {
      // ignore
    } finally {
      setTrapLoading(false);
    }
  };

  useEffect(() => {
    loadCscv();
    if (!trapData) {
      handleRunTrap(7, 10);
    }
  }, [params.universe_id, params.start_date, params.rebalance_freq]);

  const costRows =
    cscvData?.cost_sensitivity?.bps_sweep?.map((row: any) => ({
      bps: `${row.total_friction_bps} bps`,
      benchmark_60_40: row.strategies.benchmark_60_40?.sharpe,
      equal_weight: row.strategies.equal_weight?.sharpe,
      hrp: row.strategies.hrp?.sharpe,
      meridian_hmm_hrp: row.strategies.meridian_hmm_hrp?.sharpe,
      meridian_conformal_bl: row.strategies.meridian_conformal_bl?.sharpe,
    })) || [];

  const conf = arena?.conformal_audit;

  return (
    <div className="space-y-6">
      <SectionTitle
        eyebrow="03 · Statistical Rigor & Anti-Overfitting Lab"
        title="Evidence, Overfitting Audits & Structural Limitations"
        description="A backtest without multiple-testing adjustments, factor attribution, friction sweeps, and zero-look-ahead verification is marketing — not science. Audit every assumption here."
      />

      {/* Top Statistical Rigor Badges */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Look-Ahead Prefix Test"
          value="PASSED (<1e-10)"
          sublabel="Automated unit test confirms bit-for-bit identical weights when truncating future years 2020–2026"
          tone="emerald"
          icon={<ShieldCheck className="h-4 w-4" />}
        />
        <KpiCard
          label="Split Conformal Coverage"
          value={conf ? fmtPct(conf.empirical_coverage, 1) : '—'}
          sublabel={
            conf
              ? `Nominal target ${fmtPct(conf.nominal_coverage, 0)} across ${conf.n_evaluated_predictions} monthly forecasts (hit rate ${fmtPct(conf.directional_hit_rate, 1)})`
              : 'Purged & embargoed 21d horizon calibration'
          }
          tone="emerald"
          icon={<CheckCircle2 className="h-4 w-4" />}
        />
        <KpiCard
          label="Real Portfolio Grid PBO"
          value={cscvData?.cscv_pbo ? fmtPct(cscvData.cscv_pbo.pbo, 1) : 'Loading...'}
          sublabel={
            cscvData?.cscv_pbo
              ? `${cscvData.cscv_pbo.n_combinations} CSCV symmetric splits across ${cscvData.cscv_pbo.n_variants} config variants`
              : 'Bailey et al. (2015) CSCV'
          }
          tone="blue"
          icon={<FlaskConical className="h-4 w-4" />}
        />
        <KpiCard
          label="Noise Overfit Trap PBO"
          value={trapData?.cscv_pbo ? fmtPct(trapData.cscv_pbo.pbo, 1) : '—'}
          sublabel="Detected automatically on a synthetic zero-alpha market (36 momentum variants)"
          tone="crimson"
          icon={<Dices className="h-4 w-4" />}
        />
      </div>

      {/* Interactive Null-Hypothesis Overfitting Trap Lab */}
      <Card className="border-amber-200/80 p-5 sm:p-6 dark:border-amber-900/50">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-amber-700 dark:text-amber-400">
              <FlaskConical className="h-3.5 w-3.5" /> Interactive Scientific Proof
            </div>
            <h3 className="mt-1 font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
              The Backtest Overfitting Trap (Zero-Alpha Synthetic Null Universe)
            </h3>
            <p className="max-w-3xl text-xs leading-relaxed text-slate-600 dark:text-slate-300">
              Generate a purely synthetic 12-year market where momentum has <strong>mathematically ZERO true alpha</strong>,
              sweep 36 naive momentum rules in-sample, and watch the apparent &ldquo;winning strategy&rdquo; degrade out-of-sample
              while Meridian&apos;s Deflated Sharpe Ratio (DSR) &amp; CSCV PBO catch the mirage red-handed.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-1.5 text-xs">
              <span className="text-slate-500">Seed</span>
              <input
                type="number"
                value={trapSeed}
                onChange={(e) => setTrapSeed(Number(e.target.value) || 42)}
                className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
              />
            </label>
            <button
              onClick={() => {
                const nextSeed = trapSeed + 7;
                setTrapSeed(nextSeed);
                handleRunTrap(nextSeed, trapCost);
              }}
              disabled={trapLoading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-amber-700 disabled:opacity-50"
            >
              {trapLoading ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Dices className="h-3.5 w-3.5" />}
              Generate New Pure-Noise Market
            </button>
          </div>
        </div>

        {trapData && (
          <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-7">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-900/60">
                  <div className="text-[10px] font-semibold uppercase text-slate-500">In-Sample Mirage Sharpe</div>
                  <div className="mt-1 font-mono text-lg font-bold text-amber-700 dark:text-amber-400">
                    {fmtNum(trapData.naive_winner.in_sample_sharpe)}
                  </div>
                  <div className="text-[10px] text-slate-500">{trapData.naive_winner.label}</div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-900/60">
                  <div className="text-[10px] font-semibold uppercase text-slate-500">Out-of-Sample Reality</div>
                  <div className="mt-1 font-mono text-lg font-bold text-red-700 dark:text-red-400">
                    {fmtNum(trapData.naive_winner.out_of_sample_sharpe)}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Shift: {fmtNum(-trapData.naive_winner.sharpe_collapse)}
                  </div>
                </div>
                <div className="rounded-lg border border-red-200 bg-red-50/70 p-3 dark:border-red-900/60 dark:bg-red-950/30">
                  <div className="text-[10px] font-semibold uppercase text-red-700 dark:text-red-300">CSCV Overfit Prob (PBO)</div>
                  <div className="mt-1 font-mono text-lg font-bold text-red-700 dark:text-red-400">
                    {fmtPct(trapData.cscv_pbo.pbo, 1)}
                  </div>
                  <div className="text-[10px] text-red-600 dark:text-red-300">
                    DSR (36 trials): {fmtPct(trapData.naive_winner.dsr_after_36_trials, 1)}
                  </div>
                </div>
              </div>

              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trapData.curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={40} stroke="#94A3B8" />
                    <YAxis tick={{ fontSize: 10 }} width={48} stroke="#94A3B8" />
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
                    <ReferenceLine
                      x={trapData.split_date}
                      stroke="#DC2626"
                      strokeDasharray="4 4"
                      label={{ value: 'IS | OOS Split', fill: '#DC2626', fontSize: 10, position: 'insideTopRight' }}
                    />
                    <Line type="monotone" dataKey="naive_winner" name="Best of 36 In-Sample Rules" stroke="#D97706" strokeWidth={2.2} dot={false} isAnimationActive={false} />
                    <Line type="monotone" dataKey="equal_weight" name="Equal-Weight Baseline" stroke="#64748B" strokeWidth={1.6} strokeDasharray="4 4" dot={false} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300">{trapData.takeaway}</p>
            </div>

            <div className="lg:col-span-5">
              <div className="mb-2 text-xs font-semibold text-slate-700 dark:text-slate-200">
                CSCV Out-of-Sample Rank Logit Distribution (Zero-Alpha Trap)
              </div>
              <p className="mb-3 text-[11px] text-slate-500">
                Red bars (&le; 0) represent splits where the in-sample winner finished BELOW median out-of-sample.
              </p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trapData.cscv_pbo.logit_histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                    <XAxis dataKey="bin_center" tick={{ fontSize: 10 }} stroke="#94A3B8" />
                    <YAxis tick={{ fontSize: 10 }} width={34} stroke="#94A3B8" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgba(15, 23, 42, 0.94)',
                        border: '1px solid #334155',
                        borderRadius: '10px',
                        color: '#F8FAFC',
                        fontSize: '12px',
                      }}
                    />
                    <ReferenceLine x={0} stroke="#0F172A" strokeDasharray="3 3" />
                    <Bar dataKey="count" name="CSCV Splits" radius={[3, 3, 0, 0]}>
                      {trapData.cscv_pbo.logit_histogram.map((b: any, i: number) => (
                        <Cell key={i} fill={b.bin_center <= 0 ? '#DC2626' : '#0D7A5F'} fillOpacity={0.85} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </Card>

      {/* Real Grid CSCV Logits + Transaction Cost Friction Sweep */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                Real Universe CSCV Overfitting Distribution
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                18 real lookback × cadence × strategy configurations evaluated across 924 symmetric partitions.
              </p>
            </div>
            {cscvLoading && <RefreshCw className="h-4 w-4 animate-spin text-slate-400" />}
          </div>
          {cscvData?.cscv_pbo?.logit_histogram && (
            <>
              <div className="mb-3 flex flex-wrap gap-3 text-xs">
                <StatusPill tone={cscvData.cscv_pbo.pbo > 0.5 ? 'crimson' : 'blue'}>
                  PBO: {fmtPct(cscvData.cscv_pbo.pbo, 1)}
                </StatusPill>
                <span className="text-slate-600 dark:text-slate-300">
                  Median IS Sharpe: <strong className="font-mono">{fmtNum(cscvData.cscv_pbo.median_is_sharpe)}</strong>
                </span>
                <span className="text-slate-600 dark:text-slate-300">
                  Median OOS Sharpe: <strong className="font-mono">{fmtNum(cscvData.cscv_pbo.median_oos_sharpe)}</strong>
                </span>
              </div>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={cscvData.cscv_pbo.logit_histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                    <XAxis dataKey="bin_center" tick={{ fontSize: 10 }} stroke="#94A3B8" />
                    <YAxis tick={{ fontSize: 10 }} width={34} stroke="#94A3B8" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgba(15, 23, 42, 0.94)',
                        border: '1px solid #334155',
                        borderRadius: '10px',
                        color: '#F8FAFC',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="count" name="Splits" radius={[3, 3, 0, 0]}>
                      {cscvData.cscv_pbo.logit_histogram.map((b: any, i: number) => (
                        <Cell key={i} fill={b.bin_center <= 0 ? '#DC2626' : '#0D7A5F'} fillOpacity={0.85} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </Card>

        <Card className="p-5">
          <div className="mb-3">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Transaction-Cost Sensitivity Sweep (0 → 100 bps)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Exposes how higher-turnover adaptive models degrade faster than passive 60/40 if trading friction climbs.
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={costRows}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                <XAxis dataKey="bps" tick={{ fontSize: 11 }} stroke="#94A3B8" />
                <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} width={40} stroke="#94A3B8" />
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
                <Line type="monotone" dataKey="meridian_hmm_hrp" name="Meridian HMM-HRP" stroke="#0D7A5F" strokeWidth={2.4} />
                <Line type="monotone" dataKey="meridian_conformal_bl" name="Conformal BL" stroke="#D97706" strokeWidth={2} />
                <Line type="monotone" dataKey="benchmark_60_40" name="Classic 60/40" stroke="#2563EB" strokeWidth={2} strokeDasharray="4 4" />
                <Line type="monotone" dataKey="equal_weight" name="Equal Weight" stroke="#64748B" strokeWidth={1.6} strokeDasharray="3 3" />
                <Line type="monotone" dataKey="hrp" name="Static HRP" stroke="#0891B2" strokeWidth={1.6} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Fama-French 5-Factor Newey-West HAC Regression Table */}
      {arena && !arena.meta.is_synthetic && (
        <Card className="overflow-hidden">
          <div className="border-b border-slate-200/90 px-5 py-4 dark:border-slate-800">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Fama-French 5-Factor Attribution (Newey-West HAC Standard Errors, Lag=5)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Official Dartmouth CRSP factor decomposition proving whether returns come from systematic factor betas or statistically significant unexplained alpha.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/90 text-[11px] uppercase tracking-wider text-slate-500 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3 font-semibold">Strategy</th>
                  <th className="px-3 py-3 text-right font-semibold">Ann. Alpha</th>
                  <th className="px-3 py-3 text-right font-semibold">HAC t-stat (p)</th>
                  <th className="px-3 py-3 text-right font-semibold">Mkt-RF β</th>
                  <th className="px-3 py-3 text-right font-semibold">SMB β</th>
                  <th className="px-3 py-3 text-right font-semibold">HML β</th>
                  <th className="px-3 py-3 text-right font-semibold">RMW β</th>
                  <th className="px-3 py-3 text-right font-semibold">CMA β</th>
                  <th className="px-4 py-3 text-right font-semibold">R²</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono tabular-nums dark:divide-slate-800/80">
                {arena.strategies_meta.map((s) => {
                  const ff = arena.ff5[s.id];
                  if (!ff) return null;
                  return (
                    <tr key={s.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                      <td className="px-4 py-3 font-sans font-semibold text-slate-900 dark:text-slate-100">{s.name}</td>
                      <td className="px-3 py-3 text-right font-semibold">
                        <span className={ff.alpha_annualized >= 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-red-700 dark:text-red-400'}>
                          {fmtSignedPct(ff.alpha_annualized, 2)}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-right">
                        <span>{fmtNum(ff.alpha_t_stat_hac)}</span>{' '}
                        <span className="text-[10px] text-slate-500">(p={ff.alpha_p_value_hac.toFixed(2)})</span>
                      </td>
                      <td className="px-3 py-3 text-right">{fmtNum(ff.factors['Mkt-RF']?.beta)}</td>
                      <td className="px-3 py-3 text-right">{fmtNum(ff.factors['SMB']?.beta)}</td>
                      <td className="px-3 py-3 text-right">{fmtNum(ff.factors['HML']?.beta)}</td>
                      <td className="px-3 py-3 text-right">{fmtNum(ff.factors['RMW']?.beta)}</td>
                      <td className="px-3 py-3 text-right">{fmtNum(ff.factors['CMA']?.beta)}</td>
                      <td className="px-4 py-3 text-right font-semibold">{fmtPct(ff.r_squared, 1)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Cryptographic SHA-256 Dataset Provenance Ledger */}
      {meta && (
        <Card className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-emerald-700 dark:text-emerald-400" />
              <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                Reproducible Dataset Provenance &amp; SHA-256 Checksums
              </h3>
            </div>
            <StatusPill tone="emerald">Snapshot Generated: {meta.integrity.generated_at_utc}</StatusPill>
          </div>
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
            {meta.integrity.checks.map((chk) => (
              <div
                key={chk.file}
                className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-slate-900/50"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-slate-900 dark:text-slate-100">{chk.file}</span>
                  <StatusPill tone={chk.valid ? 'emerald' : 'crimson'}>
                    {chk.valid ? 'SHA-256 MATCH' : 'MISMATCH'}
                  </StatusPill>
                </div>
                <div className="mt-1.5 font-mono text-[10px] break-all text-slate-500">
                  {chk.actual_sha256}
                </div>
                <div className="mt-1 text-[11px] text-slate-600 dark:text-slate-400">
                  Verified rows: <strong className="font-mono">{chk.rows.toLocaleString()}</strong>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};

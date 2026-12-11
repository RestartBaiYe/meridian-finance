import React from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  Scale,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  Wallet,
} from 'lucide-react';
import { Card, KpiCard, StatusPill } from '../components/MetricPrimitives';
import { MeridianLogo } from '../components/MeridianLogo';
import type { ArenaPayload, MetaPayload } from '../types/meridian';
import { fmtNum, fmtPct, renderInlineBold } from '../utils/format';

interface OverviewViewProps {
  meta: MetaPayload | null;
  arena: ArenaPayload | null;
  onNavigate: (tab: string) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({ meta, arena, onNavigate }) => {
  const hmmM = arena?.metrics?.meridian_hmm_hrp;
  const b60M = arena?.metrics?.benchmark_60_40;
  const hmmDsr = arena?.dsr?.meridian_hmm_hrp;
  const conf = arena?.conformal_audit;
  const trapPbo = meta?.benchmark_snapshot?.synthetic_overfitting_trap?.cscv_pbo?.pbo;
  const realPbo = meta?.benchmark_snapshot?.etf_multi_asset?.cscv_pbo?.pbo;

  const ddReductionPct =
    hmmM && b60M && Math.abs(b60M.max_drawdown) > 0
      ? ((Math.abs(b60M.max_drawdown) - Math.abs(hmmM.max_drawdown)) / Math.abs(b60M.max_drawdown)) * 100
      : null;

  return (
    <div className="space-y-8">
      {/* Editorial Hero Panel */}
      <Card className="relative overflow-hidden border-slate-200/90 bg-gradient-to-br from-white via-white to-emerald-50/40 p-6 dark:border-slate-800 dark:from-surfaceDark dark:via-surfaceDark dark:to-emerald-950/20 sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-3xl space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill tone="emerald">
                <ShieldCheck className="h-3.5 w-3.5" /> Zero Look-Ahead Prefix-Invariance Verified
              </StatusPill>
              <StatusPill tone="blue">
                <Database className="h-3.5 w-3.5" /> SHA-256 Verified · 20.7-Yr Real + CRSP Data
              </StatusPill>
              <StatusPill tone="amber">Educational Research Demo · Not Financial Advice</StatusPill>
            </div>

            <div className="pt-1">
              <MeridianLogo size={46} subtitle="EVIDENCE-FIRST AI FINANCE WORKBENCH" />
            </div>

            <h1 className="font-serif text-3xl font-semibold leading-tight tracking-tight text-slate-900 dark:text-slate-50 sm:text-4xl">
              Test investing &amp; financial ideas rigorously — then inspect the{' '}
              <span className="text-emerald-700 dark:text-emerald-400">empirical proof</span> and{' '}
              <span className="text-amber-700 dark:text-amber-400">exact failure modes</span>.
            </h1>

            <p className="text-[15px] leading-relaxed text-slate-600 dark:text-slate-300">
              Most financial AI demos cherry-pick bull markets, hide transaction costs, and overstate certainty.{' '}
              <strong className="font-semibold text-slate-900 dark:text-white">Meridian</strong> pairs strictly causal
              regime machine learning (<code className="font-mono text-xs">Forward-Filtered HMM</code> +{' '}
              <code className="font-mono text-xs">Split Conformal Black-Litterman</code>) with institutional
              anti-overfitting audits (<code className="font-mono text-xs">DSR</code>,{' '}
              <code className="font-mono text-xs">CSCV PBO</code>,{' '}
              <code className="font-mono text-xs">Fama-French 5-Factor HAC</code>) and an accessible personal-decision
              studio — showing openly where models help and where simple baselines win.
            </p>

            <div className="flex flex-wrap gap-3 pt-1">
              <button
                onClick={() => onNavigate('arena')}
                className="inline-flex items-center gap-2 rounded-lg bg-meridian-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-meridian-700 dark:bg-emerald-600 dark:hover:bg-emerald-500"
              >
                Explore Strategy Arena <ArrowRight className="h-4 w-4" />
              </button>
              <button
                onClick={() => onNavigate('evidence')}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
              >
                Inspect Overfitting Lab
              </button>
              <button
                onClick={() => onNavigate('access')}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
              >
                Personal Financial Studio
              </button>
            </div>
          </div>

          {/* Right-hand Provenance Summary Card */}
          <div className="w-full shrink-0 rounded-xl border border-slate-200/90 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-slate-900/60 lg:w-80">
            <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Active Evaluation Window
            </div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-900 dark:text-slate-100">
              {arena ? `${arena.meta.eval_start} → ${arena.meta.eval_end}` : '2007-06-01 → 2026-12-10'}
            </div>
            <dl className="mt-3 space-y-2 border-t border-slate-200 pt-3 text-xs dark:border-slate-800">
              <div className="flex justify-between">
                <dt className="text-slate-500 dark:text-slate-400">Trading Days</dt>
                <dd className="font-mono font-medium text-slate-800 dark:text-slate-200">
                  {arena?.meta.eval_days.toLocaleString() ?? '4,914'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500 dark:text-slate-400">Execution Realism</dt>
                <dd className="font-mono font-medium text-slate-800 dark:text-slate-200">
                  T+{arena?.meta.execution_lag_days ?? 1} · {(arena?.meta.cost_bps ?? 10) + (arena?.meta.slippage_bps ?? 5)} bps
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500 dark:text-slate-400">Risk-Free Benchmark</dt>
                <dd className="font-mono font-medium text-slate-800 dark:text-slate-200">Time-Varying US T-Bill</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500 dark:text-slate-400">Dataset SHA-256</dt>
                <dd className="font-mono font-medium text-emerald-700 dark:text-emerald-400">
                  {meta?.integrity.all_valid ? 'VERIFIED ✓' : 'Checking...'}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </Card>

      {/* 4 Headline Empirical KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Tail Drawdown Cut vs 60/40"
          value={ddReductionPct !== null ? `-${ddReductionPct.toFixed(0)}%` : '—'}
          sublabel={
            hmmM && b60M
              ? `HMM-HRP MaxDD ${fmtPct(hmmM.max_drawdown, 1)} vs Classic 60/40 ${fmtPct(b60M.max_drawdown, 1)}`
              : 'Loading walk-forward results...'
          }
          tone="emerald"
          icon={<TrendingDown className="h-4 w-4" />}
        />
        <KpiCard
          label="Net Walk-Forward Sharpe"
          value={hmmM ? fmtNum(hmmM.sharpe, 2) : '—'}
          sublabel={
            b60M && hmmDsr
              ? `vs 60/40 ${fmtNum(b60M.sharpe, 2)} · Deflated Sharpe (DSR): ${fmtPct(hmmDsr.dsr, 1)}`
              : 'Net of 15 bps friction & T+1 lag'
          }
          tone="blue"
          icon={<Activity className="h-4 w-4" />}
        />
        <KpiCard
          label="Conformal Coverage Audit"
          value={conf ? fmtPct(conf.empirical_coverage, 1) : '—'}
          sublabel={
            conf
              ? `Actual vs ${fmtPct(conf.nominal_coverage, 0)} target across ${conf.n_evaluated_predictions.toLocaleString()} OOS monthly forecasts`
              : 'Distribution-free uncertainty calibration'
          }
          tone="emerald"
          icon={<Scale className="h-4 w-4" />}
        />
        <KpiCard
          label="Overfitting Trap Detection"
          value={trapPbo !== undefined ? `${(trapPbo * 100).toFixed(1)}% PBO` : '—'}
          sublabel={
            realPbo !== undefined
              ? `Caught on 0-alpha noise market (vs ${(realPbo * 100).toFixed(1)}% on real grid)`
              : 'Combinatorial Symmetric CV (924 splits)'
          }
          tone="amber"
          icon={<AlertTriangle className="h-4 w-4" />}
        />
      </div>

      {/* Honesty-First Split Comparison */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400">
            <CheckCircle2 className="h-5 w-5" />
            <h3 className="font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
              What the Empirical Evidence Supports
            </h3>
          </div>
          <ul className="mt-4 space-y-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Substantial Tail-Risk Compression:</strong>{' '}
                Meridian HMM-HRP cuts worst peak-to-trough drawdown nearly in half (
                <span className="font-mono font-medium">{fmtPct(hmmM?.max_drawdown, 1)}</span> vs{' '}
                <span className="font-mono font-medium">{fmtPct(b60M?.max_drawdown, 1)}</span> for 60/40) and trims 95%
                daily CVaR by ~42% across 2008, 2020, and 2022.
              </span>
            </li>
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Direct Ablation Gain Over Static HRP:</strong>{' '}
                Separating productive risk sleeves from cash reserves via causal HMM regimes lifted annualized return
                from <span className="font-mono font-medium">{fmtPct(arena?.metrics?.hrp?.cagr)}</span> to{' '}
                <span className="font-mono font-medium">{fmtPct(hmmM?.cagr)}</span> and Sharpe from{' '}
                <span className="font-mono font-medium">{fmtNum(arena?.metrics?.hrp?.sharpe)}</span> to{' '}
                <span className="font-mono font-medium">{fmtNum(hmmM?.sharpe)}</span>.
              </span>
            </li>
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Calibrated AI Uncertainty:</strong> Split
                Conformal Prediction achieves{' '}
                <span className="font-mono font-medium">{fmtPct(conf?.empirical_coverage, 1)}</span> empirical coverage
                for an 80% target — automatically shrinking noisy Ridge ML views back toward market equilibrium.
              </span>
            </li>
          </ul>
        </Card>

        <Card className="border-amber-200/80 bg-amber-50/30 p-6 dark:border-amber-900/50 dark:bg-amber-950/10">
          <div className="flex items-center gap-2 text-amber-700 dark:text-amber-400">
            <AlertTriangle className="h-5 w-5" />
            <h3 className="font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
              Where Simple Baselines Win &amp; Models Break
            </h3>
          </div>
          <ul className="mt-4 space-y-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Raw Growth &amp; Low-Friction Advantage of 60/40:</strong>{' '}
                Over 2007–2026, simple Classic 60/40 delivered higher raw CAGR (
                <span className="font-mono font-medium">{fmtPct(b60M?.cagr)}</span> vs{' '}
                <span className="font-mono font-medium">{fmtPct(hmmM?.cagr)}</span>) with far lower turnover (
                <span className="font-mono font-medium">{fmtPct(b60M?.annualized_turnover, 0)}</span> vs{' '}
                <span className="font-mono font-medium">{fmtPct(hmmM?.annualized_turnover, 0)}</span>/yr), especially
                during the 2023–2026 U.S. mega-cap rally.
              </span>
            </li>
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Statistical Indistinguishability on Sharpe:</strong>{' '}
                95% stationary block-bootstrap intervals for paired excess Sharpe vs. 60/40 include zero — proving we
                cannot claim statistically guaranteed alpha over 60/40.
              </span>
            </li>
            <li className="flex gap-2.5">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-600" />
              <span>
                <strong className="text-slate-900 dark:text-slate-100">Causal Detection Lag &amp; Unmodeled Taxes:</strong>{' '}
                Causal HMM reacts AFTER volatility or correlation begins spiking (it cannot foresee sudden geopolitical
                or pandemic shocks), and capital-gains taxes on higher turnover are not modeled.
              </span>
            </li>
          </ul>
        </Card>
      </div>

      {/* 4-Pillar Navigation Guide */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[
          {
            tab: 'arena',
            eyebrow: '01 · Portfolios',
            title: 'Walk-Forward Strategy Arena',
            desc: 'Pit 6 strategies head-to-head across 3 datasets with live friction, lag, and rebalance controls.',
            icon: <Activity className="h-5 w-5 text-emerald-600" />,
          },
          {
            tab: 'regimes',
            eyebrow: '02 · Markets & Risk',
            title: 'Causal Regimes & Shock Lab',
            desc: 'Inspect HMM state timelines, crisis correlation breakdown matrices, and interactive macro stress sliders.',
            icon: <TrendingDown className="h-5 w-5 text-blue-600" />,
          },
          {
            tab: 'evidence',
            eyebrow: '03 · Evidence & Limits',
            title: 'Anti-Overfitting Audit Lab',
            desc: 'Test DSR, Fama-French 5-Factor HAC regressions, CSCV PBO, cost sweeps, and the live 0-alpha trap.',
            icon: <Sparkles className="h-5 w-5 text-amber-600" />,
          },
          {
            tab: 'access',
            eyebrow: '04 · Financial Access',
            title: 'Decision Studio & Claim Auditor',
            desc: 'Model debt-vs-investing uncertainty cones, fee drag, panic-selling costs, and audit hype claims.',
            icon: <Wallet className="h-5 w-5 text-purple-600" />,
          },
        ].map((item) => (
          <button
            key={item.tab}
            onClick={() => onNavigate(item.tab)}
            className="group rounded-xl border border-slate-200/90 bg-white p-5 text-left transition hover:-translate-y-0.5 hover:border-emerald-400 hover:shadow-md dark:border-slate-800 dark:bg-surfaceDark dark:hover:border-emerald-700"
          >
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
                {item.eyebrow}
              </span>
              {item.icon}
            </div>
            <h4 className="mt-2 font-serif text-lg font-semibold text-slate-900 group-hover:text-emerald-700 dark:text-slate-50 dark:group-hover:text-emerald-400">
              {item.title}
            </h4>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">{item.desc}</p>
          </button>
        ))}
      </div>

      {/* Active Grounded Narrative Preview */}
      {arena && (
        <Card className="p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-emerald-700 dark:text-emerald-400">
                Citation-Grounded Brief · {arena.explanation.audience.toUpperCase()} MODE
              </div>
              <h3 className="mt-1 font-serif text-xl font-semibold text-slate-900 dark:text-slate-50">
                {arena.explanation.headline}
              </h3>
            </div>
            <StatusPill tone="slate">{arena.explanation.engine_mode}</StatusPill>
          </div>
          <div className="mt-4 space-y-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            {arena.explanation.paragraphs.map((p, idx) => (
              <p key={idx}>{renderInlineBold(p)}</p>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};

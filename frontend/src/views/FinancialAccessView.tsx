import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertCircle, Calculator, HeartHandshake, Percent, Shield, TrendingDown } from 'lucide-react';
import { runFeeDrag, runFoundations, runPanicSelling } from '../api/client';
import { Card, KpiCard, SectionTitle, StatusPill } from '../components/MetricPrimitives';
import { fmtDollar, fmtPct } from '../utils/format';

export const FinancialAccessView: React.FC = () => {
  const [subTab, setSubTab] = useState<'foundations' | 'fees' | 'panic'>('foundations');

  // Lab 1: Foundations & Debt vs Investing
  const [income, setIncome] = useState(4200);
  const [essentials, setEssentials] = useState(2600);
  const [emergencyCash, setEmergencyCash] = useState(3500);
  const [debtBal, setDebtBal] = useState(6500);
  const [debtApr, setDebtApr] = useState(21.5);
  const [surplus, setSurplus] = useState(650);
  const [horizon, setHorizon] = useState(10);
  const [foundRes, setFoundRes] = useState<any>(null);

  // Lab 2: Fee Drag
  const [feeInit, setFeeInit] = useState(10000);
  const [feeMonthly, setFeeMonthly] = useState(300);
  const [feeGross, setFeeGross] = useState(7.5);
  const [feeYears, setFeeYears] = useState(25);
  const [feeRes, setFeeRes] = useState<any>(null);

  // Lab 3: Behavioral Panic Selling Replay
  const [panicInit, setPanicInit] = useState(10000);
  const [panicMonthly, setPanicMonthly] = useState(250);
  const [panicDrop, setPanicDrop] = useState(20);
  const [panicWait, setPanicWait] = useState(6);
  const [panicAsset, setPanicAsset] = useState('SPY');
  const [panicRes, setPanicRes] = useState<any>(null);

  useEffect(() => {
    runFoundations({
      monthly_income: income,
      monthly_essentials: essentials,
      current_emergency_cash: emergencyCash,
      debt_balance: debtBal,
      debt_apr_pct: debtApr,
      monthly_surplus_to_allocate: surplus,
      horizon_years: horizon,
      seed: 42,
    })
      .then(setFoundRes)
      .catch(() => {});
  }, [income, essentials, emergencyCash, debtBal, debtApr, surplus, horizon]);

  useEffect(() => {
    runFeeDrag({
      initial_amount: feeInit,
      monthly_contribution: feeMonthly,
      gross_annual_return_pct: feeGross,
      horizon_years: feeYears,
    })
      .then(setFeeRes)
      .catch(() => {});
  }, [feeInit, feeMonthly, feeGross, feeYears]);

  useEffect(() => {
    runPanicSelling({
      initial_amount: panicInit,
      monthly_contribution: panicMonthly,
      panic_drawdown_pct: panicDrop,
      reentry_wait_months: panicWait,
      benchmark_asset: panicAsset,
    })
      .then(setPanicRes)
      .catch(() => {});
  }, [panicInit, panicMonthly, panicDrop, panicWait, panicAsset]);

  return (
    <div className="space-y-6">
      <SectionTitle
        eyebrow="04 · Financial Access & Decision Literacy"
        title="Personal Financial Decision Sandbox"
        description="Institutional math made transparent for students and everyday learners. Explore debt-vs-investing uncertainty cones, compounding fee drag, and the real historical cost of panic-selling."
        right={
          <StatusPill tone="emerald">
            <Shield className="h-3.5 w-3.5" /> Zero PII Stored · Strictly Educational
          </StatusPill>
        }
      />

      {/* Sub-lab selector */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'foundations', label: 'Foundations & High-APR Debt vs. Investing', icon: <HeartHandshake className="h-4 w-4" /> },
          { id: 'fees', label: 'Compound Fee-Drag Calculator', icon: <Percent className="h-4 w-4" /> },
          { id: 'panic', label: '2007–2026 Behavioral Panic-Selling Replay', icon: <TrendingDown className="h-4 w-4" /> },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setSubTab(t.id as any)}
            className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-semibold transition ${
              subTab === t.id
                ? 'border-emerald-600 bg-emerald-50 text-emerald-900 shadow-sm dark:border-emerald-500 dark:bg-emerald-950/50 dark:text-emerald-200'
                : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 dark:border-slate-800 dark:bg-surfaceDark dark:text-slate-300'
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {/* LAB 1: FOUNDATIONS */}
      {subTab === 'foundations' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <Card className="space-y-4 p-5 lg:col-span-4">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <Calculator className="h-3.5 w-3.5" /> Illustrative Household Inputs
              </div>
              {[
                { label: 'Monthly Take-Home Income', val: income, set: setIncome, min: 1000, max: 15000, step: 200, fmt: (v: number) => fmtDollar(v) },
                { label: 'Monthly Essential Expenses', val: essentials, set: setEssentials, min: 500, max: 10000, step: 100, fmt: (v: number) => fmtDollar(v) },
                { label: 'Current Emergency Cash', val: emergencyCash, set: setEmergencyCash, min: 0, max: 30000, step: 500, fmt: (v: number) => fmtDollar(v) },
                { label: 'High-Interest Debt Balance', val: debtBal, set: setDebtBal, min: 0, max: 30000, step: 500, fmt: (v: number) => fmtDollar(v) },
                { label: 'Debt Interest Rate (APR)', val: debtApr, set: setDebtApr, min: 3, max: 32, step: 0.5, fmt: (v: number) => `${v.toFixed(1)}%` },
                { label: 'Monthly Surplus to Allocate', val: surplus, set: setSurplus, min: 100, max: 3000, step: 50, fmt: (v: number) => fmtDollar(v) },
                { label: 'Horizon (Years)', val: horizon, set: setHorizon, min: 3, max: 25, step: 1, fmt: (v: number) => `${v} yrs` },
              ].map((ctrl) => (
                <div key={ctrl.label}>
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-600 dark:text-slate-300">{ctrl.label}</span>
                    <span className="font-mono font-semibold text-slate-900 dark:text-white">{ctrl.fmt(ctrl.val)}</span>
                  </div>
                  <input
                    type="range"
                    min={ctrl.min}
                    max={ctrl.max}
                    step={ctrl.step}
                    value={ctrl.val}
                    onChange={(e) => ctrl.set(Number(e.target.value))}
                    className="mt-1 w-full"
                  />
                </div>
              ))}
            </Card>

            <div className="space-y-5 lg:col-span-8">
              {foundRes && (
                <>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <KpiCard
                      label="Emergency Runway"
                      value={`${foundRes.runway_months.toFixed(1)} mo`}
                      sublabel="Target 3–6 months of essentials to prevent forced selling in a crash"
                      tone={foundRes.runway_months >= 6 ? 'emerald' : foundRes.runway_months >= 3 ? 'amber' : 'crimson'}
                    />
                    <KpiCard
                      label="Debt-First Win Rate"
                      value={fmtPct(foundRes.prob_debt_first_beats_invest_first, 0)}
                      sublabel={`Across 400 block-bootstrap market paths (${debtApr.toFixed(1)}% certain APR vs uncertain 60/40)`}
                      tone={foundRes.prob_debt_first_beats_invest_first >= 0.6 ? 'emerald' : 'blue'}
                    />
                    <KpiCard
                      label="Median Net Worth Edge"
                      value={fmtDollar(foundRes.median_net_worth_advantage_debt_first)}
                      sublabel={`Interest saved: ${fmtDollar(Math.max(0, foundRes.total_interest_invest_first - foundRes.total_interest_debt_first))}`}
                      tone={foundRes.median_net_worth_advantage_debt_first >= 0 ? 'emerald' : 'amber'}
                    />
                  </div>

                  <Card className="p-5">
                    <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                      Net Worth Uncertainty Cones (P10 / P50 / P90 Bootstrap Paths)
                    </h3>
                    <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
                      Compares paying high-APR debt aggressively first (then investing) vs. investing immediately while paying debt minimums, bootstrapped from verified 2006–2026 returns.
                    </p>
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={foundRes.trajectory}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                          <XAxis dataKey="year" tickFormatter={(v) => `Yr ${v}`} tick={{ fontSize: 11 }} stroke="#94A3B8" />
                          <YAxis tickFormatter={(v) => fmtDollar(Number(v))} tick={{ fontSize: 11 }} width={72} stroke="#94A3B8" />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: 'rgba(15, 23, 42, 0.94)',
                              border: '1px solid #334155',
                              borderRadius: '10px',
                              color: '#F8FAFC',
                              fontSize: '12px',
                            }}
                            formatter={(v: any, name: string) => [fmtDollar(Number(v)), name]}
                          />
                          <Legend wrapperStyle={{ fontSize: '11px' }} />
                          <Area type="monotone" dataKey="debt_first_p90" name="Debt-First 90th Pct" stroke="none" fill="#10B981" fillOpacity={0.14} isAnimationActive={false} />
                          <Area type="monotone" dataKey="debt_first_p10" name="Debt-First 10th Pct" stroke="#059669" strokeDasharray="3 3" fill="#FFFFFF" fillOpacity={0} isAnimationActive={false} />
                          <Line type="monotone" dataKey="debt_first_p50" name="Debt-First Median (P50)" stroke="#0D7A5F" strokeWidth={2.8} dot={false} isAnimationActive={false} />
                          <Line type="monotone" dataKey="invest_first_p50" name="Invest-First Median (P50)" stroke="#D97706" strokeWidth={2.4} strokeDasharray="5 4" dot={false} isAnimationActive={false} />
                          <Line type="monotone" dataKey="invest_first_p10" name="Invest-First 10th Pct (Downside)" stroke="#DC2626" strokeWidth={1.4} strokeDasharray="2 3" dot={false} isAnimationActive={false} />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                    {foundRes.foundations_checklist.map((item: any) => (
                      <Card key={item.pillar} className="p-4">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-slate-900 dark:text-slate-100">{item.pillar}</span>
                          <StatusPill tone={item.status.includes('Strong') || item.status.includes('Healthy') || item.status === 'None' ? 'emerald' : 'amber'}>
                            {item.status}
                          </StatusPill>
                        </div>
                        <div className="mt-2 font-mono text-sm font-semibold text-slate-800 dark:text-slate-200">{item.metric}</div>
                        <p className="mt-1.5 text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">{item.why_it_matters}</p>
                      </Card>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* LAB 2: FEE DRAG */}
      {subTab === 'fees' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <Card className="space-y-4 p-5 lg:col-span-4">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">Fee-Drag Assumptions</h3>
            {[
              { label: 'Initial Investment', val: feeInit, set: setFeeInit, min: 0, max: 100000, step: 1000, fmt: (v: number) => fmtDollar(v) },
              { label: 'Monthly Contribution', val: feeMonthly, set: setFeeMonthly, min: 0, max: 3000, step: 50, fmt: (v: number) => fmtDollar(v) },
              { label: 'Illustrative Gross Return', val: feeGross, set: setFeeGross, min: 3, max: 11, step: 0.5, fmt: (v: number) => `${v.toFixed(1)}%` },
              { label: 'Compounding Horizon', val: feeYears, set: setFeeYears, min: 5, max: 40, step: 1, fmt: (v: number) => `${v} yrs` },
            ].map((ctrl) => (
              <div key={ctrl.label}>
                <div className="flex justify-between text-xs">
                  <span className="text-slate-600 dark:text-slate-300">{ctrl.label}</span>
                  <span className="font-mono font-semibold text-slate-900 dark:text-white">{ctrl.fmt(ctrl.val)}</span>
                </div>
                <input
                  type="range"
                  min={ctrl.min}
                  max={ctrl.max}
                  step={ctrl.step}
                  value={ctrl.val}
                  onChange={(e) => ctrl.set(Number(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
            ))}
            {feeRes && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-600 dark:border-slate-800 dark:bg-slate-900/50 dark:text-slate-400">
                <AlertCircle className="mr-1 inline h-3.5 w-3.5 text-amber-600" />
                {feeRes.caveat}
              </div>
            )}
          </Card>

          <div className="space-y-5 lg:col-span-8">
            {feeRes && (
              <>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <KpiCard
                    label="0.03% Low-Cost Index"
                    value={fmtDollar(feeRes.summary[0]?.final_value)}
                    sublabel={`Total contributed: ${fmtDollar(feeRes.total_contributed)}`}
                    tone="emerald"
                  />
                  <KpiCard
                    label="1.25% Active / Wrap Fee"
                    value={fmtDollar(feeRes.summary[2]?.final_value)}
                    sublabel={`Lost to fees: ${fmtDollar(feeRes.summary[2]?.dollars_lost_vs_low_fee)} (${fmtPct(feeRes.summary[2]?.pct_of_net_gain_eroded, 1)} of gains)`}
                    tone="amber"
                  />
                  <KpiCard
                    label="2.00% High-Fee Product"
                    value={fmtDollar(feeRes.summary[3]?.final_value)}
                    sublabel={`Lost to fees: ${fmtDollar(feeRes.summary[3]?.dollars_lost_vs_low_fee)} (${fmtPct(feeRes.summary[3]?.pct_of_net_gain_eroded, 1)} of gains)`}
                    tone="crimson"
                  />
                </div>
                <Card className="p-5">
                  <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                    The Quiet Tax of Compounding Expense Ratios
                  </h3>
                  <div className="mt-4 h-72 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={feeRes.trajectory}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                        <XAxis dataKey="year" tickFormatter={(v) => `Yr ${v}`} tick={{ fontSize: 11 }} stroke="#94A3B8" />
                        <YAxis tickFormatter={(v) => fmtDollar(Number(v))} tick={{ fontSize: 11 }} width={76} stroke="#94A3B8" />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: 'rgba(15, 23, 42, 0.94)',
                            border: '1px solid #334155',
                            borderRadius: '10px',
                            color: '#F8FAFC',
                            fontSize: '12px',
                          }}
                          formatter={(v: any, name: string) => [fmtDollar(Number(v)), `${name} fee`]}
                        />
                        <Legend wrapperStyle={{ fontSize: '11px' }} />
                        <Line type="monotone" dataKey="0.03%" name="0.03% Index" stroke="#0D7A5F" strokeWidth={2.8} dot={false} />
                        <Line type="monotone" dataKey="0.50%" name="0.50% Mid-Fee" stroke="#2563EB" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="1.25%" name="1.25% High-Fee" stroke="#D97706" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="2.00%" name="2.00% Very High" stroke="#DC2626" strokeWidth={2} strokeDasharray="4 4" dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </>
            )}
          </div>
        </div>
      )}

      {/* LAB 3: PANIC SELLING REPLAY */}
      {subTab === 'panic' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <Card className="space-y-4 p-5 lg:col-span-4">
            <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
              Behavioral Panic-Selling Parameters
            </h3>
            <label className="block text-xs">
              <span className="text-slate-600 dark:text-slate-300">Historical Market Portfolio</span>
              <select
                value={panicAsset}
                onChange={(e) => setPanicAsset(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="SPY">US Equities (SPY · 2007–2026)</option>
                <option value="60_40">Classic 60/40 Portfolio (2007–2026)</option>
              </select>
            </label>
            {[
              { label: 'Initial Balance', val: panicInit, set: setPanicInit, min: 1000, max: 50000, step: 1000, fmt: (v: number) => fmtDollar(v) },
              { label: 'Monthly Contribution (DCA)', val: panicMonthly, set: setPanicMonthly, min: 0, max: 1500, step: 50, fmt: (v: number) => fmtDollar(v) },
              { label: 'Panic Exit Drawdown Trigger', val: panicDrop, set: setPanicDrop, min: 10, max: 40, step: 2, fmt: (v: number) => `-${v}%` },
              { label: 'Months Waiting in Cash Before Re-Entry', val: panicWait, set: setPanicWait, min: 1, max: 24, step: 1, fmt: (v: number) => `${v} mo` },
            ].map((ctrl) => (
              <div key={ctrl.label}>
                <div className="flex justify-between text-xs">
                  <span className="text-slate-600 dark:text-slate-300">{ctrl.label}</span>
                  <span className="font-mono font-semibold text-slate-900 dark:text-white">{ctrl.fmt(ctrl.val)}</span>
                </div>
                <input
                  type="range"
                  min={ctrl.min}
                  max={ctrl.max}
                  step={ctrl.step}
                  value={ctrl.val}
                  onChange={(e) => ctrl.set(Number(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
            ))}
            {panicRes && (
              <div className="rounded-lg border border-amber-200/80 bg-amber-50/50 p-3 text-[11px] leading-relaxed text-slate-600 dark:border-amber-900/50 dark:bg-amber-950/20 dark:text-slate-300">
                {panicRes.honest_nuance}
              </div>
            )}
          </Card>

          <div className="space-y-5 lg:col-span-8">
            {panicRes && (
              <>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <KpiCard
                    label="Stay Invested (DCA)"
                    value={fmtDollar(panicRes.stay_invested_final)}
                    sublabel={`Contributed ${fmtDollar(panicRes.total_contributed)} (${panicRes.start_date} → ${panicRes.end_date})`}
                    tone="emerald"
                  />
                  <KpiCard
                    label="Panic Seller Outcome"
                    value={fmtDollar(panicRes.panic_seller_final)}
                    sublabel={`Triggered ${panicRes.panic_exit_count} panic cash exits into SHY`}
                    tone="amber"
                  />
                  <KpiCard
                    label="Historical Behavioral Cost"
                    value={fmtDollar(panicRes.behavioral_cost_dollars)}
                    sublabel={`${fmtPct(panicRes.behavioral_cost_pct, 1)} wealth gap vs staying disciplined`}
                    tone={panicRes.behavioral_cost_dollars > 0 ? 'crimson' : 'emerald'}
                  />
                </div>
                <Card className="p-5">
                  <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                    Real Historical Replay (2007–2026): Discipline vs. Capitulating at -{panicDrop}%
                  </h3>
                  <div className="mt-4 h-72 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={panicRes.trajectory}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" strokeOpacity={0.2} />
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={42} stroke="#94A3B8" />
                        <YAxis tickFormatter={(v) => fmtDollar(Number(v))} tick={{ fontSize: 11 }} width={76} stroke="#94A3B8" />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: 'rgba(15, 23, 42, 0.94)',
                            border: '1px solid #334155',
                            borderRadius: '10px',
                            color: '#F8FAFC',
                            fontSize: '12px',
                          }}
                          formatter={(v: any, name: string) => [fmtDollar(Number(v)), name]}
                        />
                        <Legend wrapperStyle={{ fontSize: '11px' }} />
                        <Line type="monotone" dataKey="stay_invested" name="Stay Invested (DCA)" stroke="#0D7A5F" strokeWidth={2.6} dot={false} isAnimationActive={false} />
                        <Line type="monotone" dataKey="panic_seller" name={`Panic Exit @ -${panicDrop}% (Wait ${panicWait}m)`} stroke="#DC2626" strokeWidth={2.2} strokeDasharray="5 4" dot={false} isAnimationActive={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

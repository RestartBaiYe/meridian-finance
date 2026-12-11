import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Search, ShieldAlert, ShieldCheck } from 'lucide-react';
import { auditClaim } from '../api/client';
import { Card, SectionTitle, StatusPill } from '../components/MetricPrimitives';
import type { MetaPayload } from '../types/meridian';

interface ClaimAuditorViewProps {
  meta: MetaPayload | null;
}

export const ClaimAuditorView: React.FC<ClaimAuditorViewProps> = ({ meta }) => {
  const presets = meta?.preset_claims || [];
  const [text, setText] = useState(
    presets[0]?.claim ||
      'Our proprietary AI quantum trading bot delivers a guaranteed 28% annual return with zero drawdown! Backtested from 2023 to 2024 with a 4.6 Sharpe ratio. Act today before spots close.'
  );
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runAudit = async (inputText = text) => {
    if (!inputText.trim()) return;
    setLoading(true);
    try {
      const res = await auditClaim(inputText);
      setResult(res);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runAudit(text);
  }, []);

  const score = result?.red_flag_score ?? 0;
  const gaugeColor = score >= 65 ? '#DC2626' : score >= 35 ? '#D97706' : '#0D7A5F';
  const circumference = 2 * Math.PI * 52;
  const dashOffset = circumference * (1 - score / 100);

  return (
    <div className="space-y-6">
      <SectionTitle
        eyebrow="05 · Risk Literacy & Scam Defense"
        title="Financial Claim & Backtest Hype Auditor"
        description="Paste any investment pitch, social-media 'AI trading bot' boast, or backtest headline to screen for survivorship bias, unrealistic Sharpe ratios, omitted costs, and SEC/FTC fraud red flags."
      />

      {/* Preset Clickable Examples */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {presets.map((p) => (
          <button
            key={p.id}
            onClick={() => {
              setText(p.claim);
              runAudit(p.claim);
            }}
            className="rounded-xl border border-slate-200 bg-white p-3.5 text-left transition hover:border-emerald-500 hover:shadow-sm dark:border-slate-800 dark:bg-surfaceDark"
          >
            <div className="text-xs font-semibold text-slate-900 dark:text-slate-100">{p.title}</div>
            <p className="mt-1 line-clamp-2 text-[11px] text-slate-500 dark:text-slate-400">{p.claim}</p>
          </button>
        ))}
      </div>

      {/* Input & Analyze */}
      <Card className="p-5">
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Claim, Pitch, or Backtest Statement to Audit
        </label>
        <textarea
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste a financial claim, yield promise, or backtest summary..."
          className="mt-2 w-full rounded-xl border border-slate-300 bg-slate-50/50 p-3.5 text-sm text-slate-900 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
        />
        <div className="mt-3 flex items-center justify-between gap-3">
          <span className="text-[11px] text-slate-500">
            Educational heuristic + empirical benchmark screener. Always verify regulated status independently.
          </span>
          <button
            onClick={() => runAudit(text)}
            disabled={loading || text.trim().length < 5}
            className="inline-flex items-center gap-2 rounded-lg bg-meridian-600 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-meridian-700 disabled:opacity-50 dark:bg-emerald-600"
          >
            <Search className="h-3.5 w-3.5" /> {loading ? 'Auditing...' : 'Audit Financial Claim'}
          </button>
        </div>
      </Card>

      {/* Audit Diagnostic Output */}
      {result && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Score Gauge & Empirical Reality Anchors */}
          <div className="space-y-5 lg:col-span-4">
            <Card className="flex flex-col items-center p-6 text-center">
              <div className="relative h-36 w-36">
                <svg className="h-full w-full -rotate-90" viewBox="0 0 120 120">
                  <circle cx="60" cy="60" r="52" stroke="#E2E8F0" strokeWidth="10" fill="none" className="dark:stroke-slate-800" />
                  <circle
                    cx="60"
                    cy="60"
                    r="52"
                    stroke={gaugeColor}
                    strokeWidth="10"
                    strokeLinecap="round"
                    fill="none"
                    strokeDasharray={circumference}
                    strokeDashoffset={dashOffset}
                    style={{ transition: 'stroke-dashoffset 0.5s ease' }}
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="font-mono text-3xl font-bold tabular-nums" style={{ color: gaugeColor }}>
                    {score}
                  </span>
                  <span className="text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                    Red-Flag Score
                  </span>
                </div>
              </div>

              <div className="mt-3">
                <StatusPill tone={score >= 65 ? 'crimson' : score >= 35 ? 'amber' : 'emerald'}>
                  {score >= 65 ? <ShieldAlert className="h-3.5 w-3.5" /> : <ShieldCheck className="h-3.5 w-3.5" />}
                  {result.verdict_level.toUpperCase()}
                </StatusPill>
              </div>
              <p className="mt-2 text-sm font-semibold text-slate-900 dark:text-slate-100">{result.verdict}</p>
            </Card>

            <Card className="p-5">
              <h4 className="font-serif text-base font-semibold text-slate-900 dark:text-slate-50">
                20-Year Empirical Reality Anchors
              </h4>
              <dl className="mt-3 space-y-2.5 text-xs">
                {Object.entries(result.empirical_reality_anchors).map(([k, v]) => (
                  <div key={k} className="border-b border-slate-100 pb-2 last:border-none dark:border-slate-800">
                    <dt className="font-semibold text-slate-800 dark:text-slate-200">{k}</dt>
                    <dd className="mt-0.5 text-slate-500 dark:text-slate-400">{String(v)}</dd>
                  </div>
                ))}
              </dl>
            </Card>
          </div>

          {/* Right Detailed Flags + Verification Questions */}
          <div className="space-y-5 lg:col-span-8">
            <Card className="p-5">
              <h3 className="font-serif text-lg font-semibold text-slate-900 dark:text-slate-50">
                Detected Statistical &amp; Behavioral Red Flags ({result.flags.length})
              </h3>
              {result.flags.length === 0 ? (
                <div className="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/30 dark:text-emerald-300">
                  <CheckCircle2 className="h-5 w-5 shrink-0" />
                  No obvious red-flag hype patterns triggered — still verify primary audited data and fee structures independently.
                </div>
              ) : (
                <div className="mt-4 space-y-3">
                  {result.flags.map((f: any) => (
                    <div
                      key={f.code}
                      className="rounded-xl border border-slate-200/90 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900/50"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 font-semibold text-slate-900 dark:text-slate-100">
                          <AlertTriangle
                            className={`h-4 w-4 ${
                              f.severity === 'Critical'
                                ? 'text-red-600'
                                : f.severity === 'High'
                                  ? 'text-amber-600'
                                  : 'text-slate-500'
                            }`}
                          />
                          <span className="text-sm">{f.title}</span>
                        </div>
                        <StatusPill
                          tone={
                            f.severity === 'Critical' ? 'crimson' : f.severity === 'High' ? 'amber' : 'slate'
                          }
                        >
                          {f.severity}
                        </StatusPill>
                      </div>
                      <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">{f.explanation}</p>
                    </div>
                  ))}
                </div>
              )}

              {result.positive_signals.length > 0 && (
                <div className="mt-4 rounded-xl border border-emerald-200/80 bg-emerald-50/50 p-4 dark:border-emerald-900/50 dark:bg-emerald-950/20">
                  <div className="text-xs font-semibold text-emerald-800 dark:text-emerald-300">
                    Positive Transparency Signals Detected
                  </div>
                  <ul className="mt-1.5 space-y-1 text-xs text-slate-700 dark:text-slate-300">
                    {result.positive_signals.map((s: string, i: number) => (
                      <li key={i}>✓ {s}</li>
                    ))}
                  </ul>
                </div>
              )}
            </Card>

            <Card className="p-5">
              <h4 className="font-serif text-base font-semibold text-slate-900 dark:text-slate-50">
                5 Questions to Ask &amp; Independently Verify
              </h4>
              <ol className="mt-3 list-decimal space-y-2 pl-5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                {result.questions_to_verify.map((q: string, idx: number) => (
                  <li key={idx}>{q}</li>
                ))}
              </ol>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
};

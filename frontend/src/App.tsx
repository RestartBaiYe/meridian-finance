import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  BookOpen,
  Compass,
  FlaskConical,
  Menu,
  Moon,
  SearchCheck,
  ShieldCheck,
  Sun,
  TrendingDown,
  Wallet,
  X,
} from 'lucide-react';
import { downloadEvidenceDossier, fetchMeta, runArena } from './api/client';
import { MeridianLogo } from './components/MeridianLogo';
import type { ArenaPayload, ArenaRequestParams, AudienceLevel, MetaPayload } from './types/meridian';
import { ClaimAuditorView } from './views/ClaimAuditorView';
import { EvidenceAuditView } from './views/EvidenceAuditView';
import { FinancialAccessView } from './views/FinancialAccessView';
import { OverviewView } from './views/OverviewView';
import { RegimesRiskView } from './views/RegimesRiskView';
import { StrategyArenaView } from './views/StrategyArenaView';

const DEFAULT_PARAMS: ArenaRequestParams = {
  universe_id: 'etf_multi_asset',
  start_date: '2007-06-01',
  end_date: null,
  rebalance_freq: 'monthly',
  cost_bps: 10,
  slippage_bps: 5,
  execution_lag_days: 1,
  lookback_days: 126,
  initial_capital: 10000,
  strategies: [
    'equal_weight',
    'benchmark_60_40',
    'min_variance_lw',
    'hrp',
    'meridian_hmm_hrp',
    'meridian_conformal_bl',
  ],
  focus_strategy: 'meridian_hmm_hrp',
  audience: 'beginner',
};

const NAV_ITEMS = [
  { id: 'overview', label: 'Executive Brief', sub: 'Overview & Honesty', icon: Compass },
  { id: 'arena', label: 'Strategy Arena', sub: '6-Engine Portfolios', icon: Activity },
  { id: 'regimes', label: 'Regimes & Stress', sub: 'Causal HMM & Shocks', icon: TrendingDown },
  { id: 'evidence', label: 'Evidence & Limits', sub: 'DSR · PBO · FF5 HAC', icon: FlaskConical },
  { id: 'access', label: 'Financial Access', sub: 'Personal Decision Lab', icon: Wallet },
  { id: 'auditor', label: 'Claim Auditor', sub: 'Hype & Scam Defense', icon: SearchCheck },
];

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<string>('overview');
  const [darkMode, setDarkMode] = useState<boolean>(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);

  const [meta, setMeta] = useState<MetaPayload | null>(null);
  const [params, setParams] = useState<ArenaRequestParams>(DEFAULT_PARAMS);
  const [arena, setArena] = useState<ArenaPayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  const executeArena = async (nextParams: ArenaRequestParams = params) => {
    setLoading(true);
    setError(null);
    try {
      const data = await runArena(nextParams);
      setArena(data);
    } catch (err: any) {
      setError(err?.message || 'Unable to reach Meridian quantitative backend.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMeta()
      .then(setMeta)
      .catch(() => {});
    executeArena(DEFAULT_PARAMS);
  }, []);

  const handleAudienceChange = (nextAudience: AudienceLevel) => {
    const next = { ...params, audience: nextAudience };
    setParams(next);
    executeArena(next);
  };

  const handleExportDossier = async () => {
    try {
      await downloadEvidenceDossier(params);
    } catch {
      setError('Failed to export Markdown research dossier.');
    }
  };

  return (
    <div className="min-h-screen bg-paper text-slate-900 transition-colors dark:bg-obsidian dark:text-slate-100">
      {/* Persistent Educational Compliance Top Strip */}
      <div className="border-b border-emerald-900/15 bg-slate-900 px-4 py-1.5 text-center text-[11px] font-medium text-slate-200 dark:border-slate-800 dark:bg-slate-950">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
          <strong className="font-semibold text-white">Educational Research Demonstration:</strong> Meridian does not
          promise returns, connect to brokerage accounts, store personal financial data, or provide personalized
          investment advice.
        </span>
      </div>

      <div className="mx-auto flex max-w-[1600px]">
        {/* Desktop Sidebar Navigation Rail */}
        <aside className="sticky top-0 hidden h-[calc(100vh-30px)] w-64 shrink-0 flex-col justify-between border-r border-slate-200/90 bg-white/90 px-4 py-5 backdrop-blur dark:border-slate-800 dark:bg-surfaceDark/90 lg:flex">
          <div className="space-y-6">
            <div className="px-1">
              <MeridianLogo size={36} subtitle="AI FINANCE WORKBENCH" />
            </div>

            <nav className="space-y-1" aria-label="Primary Navigation">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveTab(item.id)}
                    className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition ${
                      active
                        ? 'bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-200 dark:ring-emerald-800/70'
                        : 'text-slate-600 hover:bg-slate-100/80 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/60 dark:hover:text-slate-100'
                    }`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${
                        active ? 'text-emerald-700 dark:text-emerald-400' : 'text-slate-400'
                      }`}
                    />
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold">{item.label}</div>
                      <div className="truncate text-[10px] text-slate-500 dark:text-slate-400">{item.sub}</div>
                    </div>
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Sidebar Footer Provenance Badge */}
          <div className="space-y-3 border-t border-slate-200/80 pt-4 text-[11px] dark:border-slate-800">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900/70">
              <div className="font-semibold text-slate-800 dark:text-slate-200">Reproducible Snapshot</div>
              <div className="mt-1 text-[10px] leading-relaxed text-slate-500 dark:text-slate-400">
                9 Public ETFs (2006–2026) + Dartmouth Kenneth French CRSP 10-Industry &amp; 5-Factor Library.
              </div>
              <div className="mt-1.5 font-mono text-[10px] font-semibold text-emerald-700 dark:text-emerald-400">
                {meta?.integrity.all_valid ? '● SHA-256 INTEGRITY OK' : '○ Verifying checksums...'}
              </div>
            </div>
            <div className="flex items-center justify-between px-1 text-[10px] text-slate-400">
              <span>Meridian v{meta?.version || '1.0.0'}</span>
              <span>MIT Open Source</span>
            </div>
          </div>
        </aside>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs" onClick={() => setMobileMenuOpen(false)} />
            <div className="relative z-10 flex w-72 flex-col bg-white p-5 shadow-xl dark:bg-surfaceDark">
              <div className="flex items-center justify-between">
                <MeridianLogo size={32} />
                <button
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
                  aria-label="Close navigation"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="mt-6 space-y-1.5">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => {
                        setActiveTab(item.id);
                        setMobileMenuOpen(false);
                      }}
                      className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left ${
                        active
                          ? 'bg-emerald-50 text-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-200'
                          : 'text-slate-600 dark:text-slate-300'
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      <span className="text-sm font-semibold">{item.label}</span>
                    </button>
                  );
                })}
              </nav>
            </div>
          </div>
        )}

        {/* Main Content Column */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Top Utility Bar */}
          <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 bg-paper/90 px-4 py-3 backdrop-blur dark:border-slate-800 dark:bg-obsidian/90 sm:px-8">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileMenuOpen(true)}
                className="rounded-lg border border-slate-200 bg-white p-2 text-slate-700 lg:hidden dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                aria-label="Open menu"
              >
                <Menu className="h-4 w-4" />
              </button>
              <div className="lg:hidden">
                <MeridianLogo size={28} showWordmark={false} />
              </div>
              <div className="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
                Active Dataset:{' '}
                <strong className="font-semibold text-slate-800 dark:text-slate-200">
                  {arena?.meta.universe_title || 'Multi-Asset Public ETF Universe (9 ETFs)'}
                </strong>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              {/* 3-Level Comprehension Audience Switcher */}
              <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white p-1 text-[11px] dark:border-slate-700 dark:bg-slate-900">
                <BookOpen className="ml-1.5 hidden h-3.5 w-3.5 text-slate-400 sm:block" />
                {(
                  [
                    { id: 'beginner', label: 'Beginner' },
                    { id: 'intermediate', label: 'Investor' },
                    { id: 'quant', label: 'Quant' },
                  ] as Array<{ id: AudienceLevel; label: string }>
                ).map((lvl) => (
                  <button
                    key={lvl.id}
                    onClick={() => handleAudienceChange(lvl.id)}
                    className={`rounded-md px-2.5 py-1 font-semibold transition ${
                      params.audience === lvl.id
                        ? 'bg-slate-900 text-white dark:bg-emerald-600 dark:text-white'
                        : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'
                    }`}
                  >
                    {lvl.label}
                  </button>
                ))}
              </div>

              <button
                onClick={() => setDarkMode((v) => !v)}
                className="rounded-lg border border-slate-200 bg-white p-2 text-slate-600 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
                aria-label="Toggle color theme"
                title={darkMode ? 'Switch to Editorial Light Mode' : 'Switch to Obsidian Dark Mode'}
              >
                {darkMode ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
              </button>
            </div>
          </header>

          {/* Error Banner if API unreachable */}
          {error && (
            <div className="mx-4 mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800 dark:border-red-900 dark:bg-red-950/50 dark:text-red-200 sm:mx-8">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Active Workspace View */}
          <main className="mx-auto w-full max-w-[1340px] flex-1 px-4 py-6 sm:px-8 sm:py-8">
            {activeTab === 'overview' && (
              <OverviewView meta={meta} arena={arena} onNavigate={setActiveTab} />
            )}
            {activeTab === 'arena' && (
              <StrategyArenaView
                meta={meta}
                arena={arena}
                params={params}
                loading={loading}
                onParamsChange={setParams}
                onRun={executeArena}
                onExportDossier={handleExportDossier}
              />
            )}
            {activeTab === 'regimes' && <RegimesRiskView arena={arena} />}
            {activeTab === 'evidence' && (
              <EvidenceAuditView meta={meta} arena={arena} params={params} />
            )}
            {activeTab === 'access' && <FinancialAccessView />}
            {activeTab === 'auditor' && <ClaimAuditorView meta={meta} />}
          </main>

          {/* Grounded Footer */}
          <footer className="border-t border-slate-200/80 px-4 py-4 text-center text-[11px] text-slate-500 dark:border-slate-800 dark:text-slate-400 sm:px-8">
            Meridian · Built for AI in Finance: Investing &amp; Financial Decisions · Public Yahoo Finance &amp; Kenneth R.
            French CRSP Data · Educational Use Only — Independently Verify All Assumptions Before Making Financial
            Decisions.
          </footer>
        </div>
      </div>
    </div>
  );
};

export default App;

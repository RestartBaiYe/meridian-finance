export type AudienceLevel = 'beginner' | 'intermediate' | 'quant';

export interface StrategyMeta {
  id: string;
  name: string;
  category: string;
  color: string;
  short_desc: string;
}

export interface UniverseInfo {
  id: string;
  title: string;
  description: string;
  start: string;
  end: string;
  trading_days: number;
  assets: Array<{
    ticker: string;
    name: string;
    asset_class: string;
    role: string;
    inception?: string;
  }>;
}

export interface IntegrityCheck {
  file: string;
  exists: boolean;
  valid: boolean;
  expected_sha256: string;
  actual_sha256: string;
  rows: number;
}

export interface StrategyMetrics {
  total_return: number;
  cagr: number;
  ann_volatility: number;
  sharpe: number;
  sortino: number;
  calmar: number;
  max_drawdown: number;
  max_drawdown_days: number;
  var_95_daily: number;
  cvar_95_daily: number;
  ulcer_index: number;
  skewness: number;
  excess_kurtosis: number;
  monthly_hit_rate: number;
  best_year: number;
  worst_year: number;
  annualized_turnover: number;
  cost_drag_ann: number;
  information_ratio_vs_60_40: number | null;
  tracking_error_vs_60_40: number | null;
}

export interface DsrMetrics {
  observed_sharpe_ann: number;
  psr_vs_zero: number;
  dsr: number;
  expected_max_null_sharpe_ann: number;
  min_trl_years_95pct: number;
  n_trials: number;
  skewness: number;
  kurtosis_pearson: number;
}

export interface BootstrapCI {
  n_boot: number;
  avg_block_len: number;
  sharpe_ci95: [number, number];
  cagr_ci95: [number, number];
  max_drawdown_ci95: [number, number];
  excess_sharpe_vs_60_40_ci95?: [number, number];
  prob_beats_60_40_sharpe?: number;
  excess_sharpe_p_value?: number;
  statistically_significant_at_5pct?: boolean;
}

export interface FF5Attribution {
  n_obs: number;
  sample_start: string;
  sample_end: string;
  alpha_annualized: number;
  alpha_t_stat_hac: number;
  alpha_p_value_hac: number;
  alpha_significant_5pct: boolean;
  r_squared: number;
  adj_r_squared: number;
  factors: Record<string, { beta: number; t_stat: number; p_value: number }>;
}

export interface ConformalAudit {
  nominal_coverage: number;
  empirical_coverage: number;
  n_evaluated_predictions: number;
  mean_annualized_half_width: number;
  mean_abs_error_ann: number;
  directional_hit_rate: number;
}

export interface CrisisEpisode {
  id: string;
  name: string;
  start: string;
  end: string;
  regime_type: string;
  note: string;
  strategies: Record<
    string,
    { name: string; total_return: number; max_drawdown: number; ann_volatility: number }
  >;
}

export interface RegimeCorrelationData {
  tickers: string[];
  regimes: Record<
    string,
    {
      name: string;
      days: number;
      share_pct: number;
      avg_pairwise_corr: number | null;
      matrix: number[][] | null;
    }
  >;
}

export interface GroundedExplanation {
  audience: AudienceLevel;
  engine_mode: string;
  headline: string;
  paragraphs: string[];
  evidence_wins: string[];
  evidence_losses: string[];
  failure_modes: Array<{ category: string; severity: string; detail: string }>;
  verification_checklist: string[];
  educational_disclaimer: string;
}

export interface TimeseriesPoint {
  date: string;
  regime: number;
  p_calm: number;
  p_transitional: number;
  p_crisis: number;
  vol_21d: number;
  avg_corr_63d: number;
  eq_bond_corr_63d: number;
  equity: Record<string, number>;
  drawdown_pct: Record<string, number>;
  rolling_sharpe: Record<string, number | null>;
}

export interface ArenaPayload {
  meta: {
    universe_id: string;
    universe_title: string;
    source: string;
    is_synthetic: boolean;
    eval_start: string;
    eval_end: string;
    eval_days: number;
    cost_bps: number;
    slippage_bps: number;
    execution_lag_days: number;
    rebalance_freq: string;
    initial_capital: number;
    focus_strategy: string;
    tickers: string[];
    assets: UniverseInfo['assets'];
    caveats: string[];
    hmm_refit_count: number;
    hmm_transition_matrix: number[][];
  };
  strategies_meta: StrategyMeta[];
  metrics: Record<string, StrategyMetrics>;
  dsr: Record<string, DsrMetrics>;
  bootstrap: Record<string, BootstrapCI>;
  ff5: Record<string, FF5Attribution | null>;
  conformal_audit: ConformalAudit | null;
  latest_weights: Record<string, Record<string, number>>;
  avg_weights: Record<string, Record<string, number>>;
  weight_timeline: Array<Record<string, string | number>>;
  timeseries: TimeseriesPoint[];
  annual_returns: Array<Record<string, string | number>>;
  crisis_scorecard: CrisisEpisode[];
  regime_correlations: RegimeCorrelationData;
  explanation: GroundedExplanation;
}

export interface ArenaRequestParams {
  universe_id: string;
  start_date: string | null;
  end_date: string | null;
  rebalance_freq: string;
  cost_bps: number;
  slippage_bps: number;
  execution_lag_days: number;
  lookback_days: number;
  initial_capital: number;
  strategies: string[];
  focus_strategy: string;
  audience: AudienceLevel;
}

export interface MetaPayload {
  version: string;
  strategies: StrategyMeta[];
  universes: UniverseInfo[];
  integrity: {
    all_valid: boolean;
    dataset_name: string;
    generated_at_utc: string;
    checks: IntegrityCheck[];
  };
  caveats: string[];
  preset_claims: Array<{ id: string; title: string; claim: string }>;
  benchmark_snapshot: any;
}

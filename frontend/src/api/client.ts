import type { ArenaPayload, ArenaRequestParams, MetaPayload } from '../types/meridian';

async function postJson<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export async function fetchMeta(): Promise<MetaPayload> {
  const res = await fetch('/api/meta');
  if (!res.ok) throw new Error(`Failed to load metadata (${res.status})`);
  return (await res.json()) as MetaPayload;
}

export async function runArena(params: ArenaRequestParams): Promise<ArenaPayload> {
  return postJson<ArenaPayload>('/api/arena/run', params);
}

export async function runEvidenceCscv(params: {
  universe_id: string;
  start_date: string | null;
  end_date: string | null;
  rebalance_freq: string;
  cost_bps: number;
}): Promise<any> {
  return postJson('/api/evidence/cscv', params);
}

export async function runOverfitTrap(params: { seed: number; cost_bps: number }): Promise<any> {
  return postJson('/api/evidence/overfitting-trap', params);
}

export async function runStressTest(params: {
  strategy_weights: Record<string, Record<string, number>>;
  equity_shock_pct: number;
  rate_shock_bps: number;
  inflation_shock_pct: number;
  correlation_stress: number;
}): Promise<any> {
  return postJson('/api/risk/stress-test', params);
}

export async function runFoundations(params: {
  monthly_income: number;
  monthly_essentials: number;
  current_emergency_cash: number;
  debt_balance: number;
  debt_apr_pct: number;
  monthly_surplus_to_allocate: number;
  horizon_years: number;
  seed: number;
}): Promise<any> {
  return postJson('/api/access/foundations', params);
}

export async function runFeeDrag(params: {
  initial_amount: number;
  monthly_contribution: number;
  gross_annual_return_pct: number;
  horizon_years: number;
}): Promise<any> {
  return postJson('/api/access/fee-drag', params);
}

export async function runPanicSelling(params: {
  initial_amount: number;
  monthly_contribution: number;
  panic_drawdown_pct: number;
  reentry_wait_months: number;
  benchmark_asset: string;
}): Promise<any> {
  return postJson('/api/access/panic-selling', params);
}

export async function auditClaim(claim_text: string): Promise<any> {
  return postJson('/api/audit/claim', { claim_text });
}

export async function downloadEvidenceDossier(params: ArenaRequestParams): Promise<void> {
  const res = await fetch('/api/evidence/export-dossier', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error('Failed to generate dossier');
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `meridian-evidence-dossier-${params.universe_id}.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

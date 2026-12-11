import React from 'react';

export function fmtPct(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return `${(val * 100).toFixed(digits)}%`;
}

export function fmtSignedPct(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  const pct = val * 100;
  return `${pct >= 0 ? '+' : ''}${pct.toFixed(digits)}%`;
}

export function fmtRawPct(val: number | null | undefined, digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return `${val >= 0 ? '+' : ''}${val.toFixed(digits)}%`;
}

export function fmtNum(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return val.toFixed(digits);
}

export function fmtDollar(val: number | null | undefined, digits = 0): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  const absVal = Math.abs(val);
  const formatted = absVal.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  return val < 0 ? `-$${formatted}` : `$${formatted}`;
}

export function renderInlineBold(text: string): React.ReactNode {
  const parts = text.split(/(\*\*.*?\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return React.createElement(
        'strong',
        { key: idx, className: 'font-semibold text-slate-900 dark:text-slate-50' },
        part.slice(2, -2)
      );
    }
    return React.createElement(React.Fragment, { key: idx }, part);
  });
}

export const ASSET_COLORS: Record<string, string> = {
  SPY: '#0D7A5F',
  QQQ: '#10B981',
  EFA: '#0891B2',
  IEF: '#2563EB',
  TLT: '#6366F1',
  GLD: '#D97706',
  VNQ: '#EC4899',
  DBC: '#EA580C',
  SHY: '#64748B',
  // Synthetic & CRSP fallbacks
  EQ_US: '#0D7A5F',
  EQ_INTL: '#0891B2',
  EQ_GROW: '#10B981',
  BOND_MID: '#2563EB',
  BOND_LNG: '#6366F1',
  GOLD_SYN: '#D97706',
  REAL_EST: '#EC4899',
  CASH_SYN: '#64748B',
  NoDur: '#0D7A5F',
  Durbl: '#10B981',
  Manuf: '#0891B2',
  Enrgy: '#EA580C',
  HiTec: '#2563EB',
  Telcm: '#6366F1',
  Shops: '#D97706',
  Hlth: '#14B8A6',
  Utils: '#64748B',
  Other: '#8B5CF6',
};

export function getAssetColor(ticker: string, idx = 0): string {
  if (ASSET_COLORS[ticker]) return ASSET_COLORS[ticker];
  const palette = ['#0D7A5F', '#2563EB', '#D97706', '#0891B2', '#7C3AED', '#EA580C', '#EC4899', '#64748B', '#10B981'];
  return palette[idx % palette.length];
}

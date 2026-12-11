import React from 'react';

interface LogoProps {
  size?: number;
  showWordmark?: boolean;
  subtitle?: string;
}

export const MeridianLogo: React.FC<LogoProps> = ({
  size = 38,
  showWordmark = true,
  subtitle = 'EVIDENCE-FIRST FINANCE LAB',
}) => {
  return (
    <div className="flex items-center gap-3 select-none">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 128 128"
        width={size}
        height={size}
        fill="none"
        className="shrink-0 drop-shadow-sm"
        aria-label="Meridian Logo"
      >
        <defs>
          <linearGradient id="ui-m-bg" x1="12" y1="8" x2="116" y2="120" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#0F172A" />
            <stop offset="100%" stopColor="#1E293B" />
          </linearGradient>
          <linearGradient id="ui-m-em" x1="24" y1="96" x2="104" y2="28" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#059669" />
            <stop offset="55%" stopColor="#10B981" />
            <stop offset="100%" stopColor="#34D399" />
          </linearGradient>
          <linearGradient id="ui-m-am" x1="28" y1="36" x2="100" y2="94" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#F59E0B" />
            <stop offset="100%" stopColor="#D97706" />
          </linearGradient>
        </defs>
        <rect x="6" y="6" width="116" height="116" rx="28" fill="url(#ui-m-bg)" />
        <rect x="7.5" y="7.5" width="113" height="113" rx="26.5" stroke="#334155" strokeOpacity="0.7" strokeWidth="1.5" />
        <circle cx="64" cy="64" r="41" stroke="#475569" strokeWidth="1.5" strokeDasharray="3 4" />
        <line x1="64" y1="17" x2="64" y2="25" stroke="#94A3B8" strokeWidth="2" strokeLinecap="round" />
        <line x1="64" y1="103" x2="64" y2="111" stroke="#94A3B8" strokeWidth="2" strokeLinecap="round" />
        <path
          d="M29 80 C43 52, 54 44, 64 56 C74 68, 85 46, 99 36 L99 54 C85 62, 74 82, 64 70 C54 58, 43 66, 29 90 Z"
          fill="#10B981"
          fillOpacity="0.16"
        />
        <line x1="64" y1="27" x2="64" y2="101" stroke="#334155" strokeWidth="1.4" />
        <path
          d="M31 87 L45 45 L64 68 L83 41 L97 87"
          stroke="url(#ui-m-em)"
          strokeWidth="6.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path d="M28 77 Q64 49 100 51" stroke="url(#ui-m-am)" strokeWidth="2.6" strokeLinecap="round" fill="none" />
        <polygon points="64,25 69,36 64,41 59,36" fill="#F8FAFC" />
        <circle cx="64" cy="68" r="4.5" fill="#F59E0B" stroke="#0F172A" strokeWidth="2" />
        <circle cx="83" cy="41" r="3.8" fill="#34D399" stroke="#0F172A" strokeWidth="1.8" />
      </svg>
      {showWordmark && (
        <div className="leading-none">
          <div className="font-serif text-[20px] font-bold tracking-[0.14em] text-slate-900 dark:text-slate-50">
            MERIDIAN
          </div>
          <div className="mt-1 text-[9.5px] font-semibold tracking-[0.2em] text-slate-500 dark:text-slate-400">
            {subtitle}
          </div>
        </div>
      )}
    </div>
  );
};

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        serif: ['Newsreader', 'Georgia', 'Cambria', 'Times New Roman', 'serif'],
        sans: ['Inter', 'Segoe UI', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      colors: {
        paper: '#F7F6F2',
        obsidian: '#0B101B',
        surfaceDark: '#131B2E',
        meridian: {
          50: '#ECFDF5',
          100: '#D1FAE5',
          500: '#10B981',
          600: '#0D7A5F',
          700: '#065F46',
          900: '#064E3B',
        },
      },
    },
  },
  plugins: [],
};

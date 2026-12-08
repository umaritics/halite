/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        accent: {
          DEFAULT: '#E8650A',
          hover: '#FF7A1A',
          ink: 'rgb(var(--halite-accent-ink) / <alpha-value>)',
        },
        page: 'rgb(var(--halite-page) / <alpha-value>)',
        theme: 'rgb(var(--halite-border) / <alpha-value>)',
        primary: 'rgb(var(--halite-text-primary) / <alpha-value>)',
        secondary: 'rgb(var(--halite-text-secondary) / <alpha-value>)',
        surface: {
          DEFAULT: 'rgb(var(--halite-surface) / <alpha-value>)',
          alt: 'rgb(var(--halite-surface-alt) / <alpha-value>)',
          dark: '#0D0D0D',
          'dark-alt': '#111111',
          light: '#F4F7FC',
          'light-alt': '#E3ECF7',
        },
        border: {
          theme: 'rgb(var(--halite-border) / <alpha-value>)',
          dark: '#1F1F1F',
          light: '#B8C9DF',
          'light-alt': '#C6D4E6',
        },
        text: {
          primary: {
            dark: '#F5F5F5',
            light: '#0F172A',
          },
          secondary: {
            dark: '#888888',
            light: '#475569',
          },
          muted: '#555555',
        },
        section: {
          dark: '#0A0A0A',
          light: '#E3ECF8',
        },
      },
      fontFamily: {
        display: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
        wordmark: ['"Ethnocentric Rg"', '"Ethnocentric"', 'sans-serif'],
      },
      letterSpacing: {
        brand: '-0.03em',
        eyebrow: '0.12em',
      },
    },
  },
  plugins: [],
};

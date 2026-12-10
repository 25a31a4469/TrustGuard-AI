/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        royal: {
          50: '#EFF6FF',
          100: '#DBEAFE',
          200: '#BFDBFE',
          500: '#3B82F6',
          600: '#2563EB',
          700: '#1D4ED8',
          800: '#1E40AF',
          900: '#123B70',
          950: '#0C254B',
        },
        navy: {
          text: '#172B4D',
        },
      },
      fontFamily: {
        display: [
          '"Playfair Display"',
          '"Lora"',
          '"Noto Serif Devanagari"',
          '"Noto Serif Telugu"',
          '"Noto Serif Tamil"',
          '"Noto Serif Kannada"',
          '"Noto Serif Malayalam"',
          '"Noto Serif Bengali"',
          'Georgia',
          'serif',
        ],
        serif: [
          '"Lora"',
          '"Playfair Display"',
          '"Noto Serif Devanagari"',
          '"Noto Serif Telugu"',
          '"Noto Serif Tamil"',
          '"Noto Serif Kannada"',
          '"Noto Serif Malayalam"',
          '"Noto Serif Bengali"',
          'Georgia',
          'serif',
        ],
        sans: ['"Inter"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
      },
      boxShadow: {
        card: '0 2px 12px rgba(18, 59, 112, 0.06)',
        'card-hover': '0 10px 28px rgba(18, 59, 112, 0.11)',
      },
    },
  },
  plugins: [],
}

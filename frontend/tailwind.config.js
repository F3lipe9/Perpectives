/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        surface: '#F7F9FB',
        'surface-lowest': '#FFFFFF',
        'surface-low': '#F2F4F6',
        'surface-container': '#ECEEF0',
        'surface-high': '#E6E8EA',
        'surface-highest': '#E0E3E5',
        'on-surface': '#191C1E',
        'on-surface-variant': '#45464D',
        border: '#E0E3E5',
        outline: '#6B7280',
        'lean-left': '#2563EB',
        'lean-right': '#DC2626',
        'lean-center': '#6B7280',
        error: '#DC2626',
        'error-container': '#FEE2E2',
      },
      fontFamily: {
        headline: ['"Newsreader"', 'Georgia', 'serif'],
        sans: ['"Public Sans"', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        'h1': ['48px', { lineHeight: '1.1', fontWeight: '600' }],
        'h2': ['32px', { lineHeight: '1.2', fontWeight: '600' }],
        'h3': ['24px', { lineHeight: '1.3', fontWeight: '500' }],
        'h4': ['20px', { lineHeight: '1.4', fontWeight: '500' }],
        'body-lg': ['18px', { lineHeight: '1.7', fontWeight: '400' }],
        'body-md': ['16px', { lineHeight: '1.6', fontWeight: '400' }],
        'label-sm': ['12px', { lineHeight: '1.2', fontWeight: '600', letterSpacing: '0.05em' }],
        metadata: ['13px', { lineHeight: '1.4', fontWeight: '400' }],
      },
      borderRadius: {
        DEFAULT: '4px',
        sm: '4px',
        md: '4px',
        lg: '4px',
        xl: '4px',
      },
      maxWidth: {
        container: '1280px',
      },
      spacing: {
        gutter: '24px',
        'margin-edge': '32px',
        'section-gap': '64px',
      },
    },
  },
  plugins: [],
}

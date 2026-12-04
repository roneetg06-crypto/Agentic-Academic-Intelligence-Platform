/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Poppins', 'system-ui', 'sans-serif'],
      },
      colors: {
        canvas: 'var(--bg)',
        surface: 'var(--surface)',
        'surface-tint': 'var(--surface-tint)',
        'navy-900': 'var(--navy-900)',
        primary: {
          DEFAULT: 'var(--primary)',
          hover: 'var(--primary-hover)',
        },
        accent: 'var(--accent)',
        ink: 'var(--text)',
        muted: 'var(--text-muted)',
        border: 'var(--border)',
        success: 'var(--success)',
        warning: 'var(--warning)',
        danger: 'var(--danger)',
      },
      borderRadius: {
        card: '16px',
        control: '10px',
      },
      boxShadow: {
        card: '0 8px 24px rgba(15, 47, 94, 0.06)',
        button: '0 4px 12px rgba(15, 76, 151, 0.25)',
      },
    },
  },
  plugins: [],
}

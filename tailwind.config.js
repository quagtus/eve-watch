/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./templates/**/*.html",
        "./apps/*/templates/**/*.html",
        "./apps/*/views.py",
    ],
    theme: {
        extend: {
            colors: {
                eve: {
                    bg: 'var(--eve-bg)',
                    surface: 'var(--eve-surface)',
                    'surface-solid': 'var(--eve-surface-solid)',
                    panel: 'var(--eve-panel)',
                    border: 'var(--eve-border)',
                    text: 'var(--eve-text)',
                    secondary: 'var(--eve-secondary)',
                    muted: 'var(--eve-muted)',
                    accent: 'var(--eve-accent)',
                    'accent-dim': 'var(--eve-accent-dim)',
                    'accent-hover': 'var(--eve-accent-hover)',
                    gold: 'var(--eve-gold)',
                    'gold-dim': 'var(--eve-gold-dim)',
                    positive: 'var(--eve-positive)',
                    'positive-dim': 'var(--eve-positive-dim)',
                    negative: 'var(--eve-negative)',
                    'negative-dim': 'var(--eve-negative-dim)',
                    warning: 'var(--eve-warning)',
                    'warning-dim': 'var(--eve-warning-dim)',
                    header: 'var(--eve-header)',
                    'header-text': 'var(--eve-header-text)',
                    overlay: 'var(--eve-overlay)',
                    badge: 'var(--eve-badge-bg)',
                }
            },
            fontFamily: {
                sans: ['Roboto', '-apple-system', 'BlinkMacSystemFont', 'system-ui', 'sans-serif'],
                mono: ['Roboto Mono', 'SF Mono', 'Menlo', 'monospace'],
            },
            borderRadius: {
                'eve': '12px',
                'eve-sm': '8px',
                'eve-card': '16px',
            },
            boxShadow: {
                'eve-sm': '0 1px 3px rgba(0,0,0,0.08), 0 1px 2px rgba(0,0,0,0.04)',
                'eve-md': '0 4px 12px rgba(0,0,0,0.12), 0 1px 3px rgba(0,0,0,0.06)',
                'eve-lg': '0 8px 30px rgba(0,0,0,0.16), 0 2px 8px rgba(0,0,0,0.06)',
            },
        }
    },
    plugins: [],
}

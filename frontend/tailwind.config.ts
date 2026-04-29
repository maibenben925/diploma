import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{vue,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        lesson: {
          lecture: '#3b82f6',
          practice: '#10b981',
          laboratory: '#8b5cf6',
        },
      },
    },
  },
  plugins: [],
} satisfies Config

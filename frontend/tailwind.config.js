/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        forest: {
          50: '#f0fdf4',
          100: '#dcfce7',
          200: '#bbf7d0',
          500: '#22c55e',
          700: '#15803d',
          800: '#166534',
          900: '#14532d',
          DEFAULT: '#1b4332',
          light: '#2d6a4f'
        },
        leaf: {
          light: '#74c69d',
          DEFAULT: '#52b788',
          dark: '#40916c'
        },
        harvest: {
          light: '#ffe3a8',
          DEFAULT: '#e9c46a',
          dark: '#e76f51'
        },
        earth: {
          bg: '#fbfbf8',
          surface: '#ffffff',
          border: '#e8e6df',
          subtle: '#f3f1e9',
          muted: '#6c757d'
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      }
    },
  },
  plugins: [],
}

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        gray: {
          50: '#faf9f7',
          100: '#f4f1ec',
          200: '#e9e4dc',
          300: '#d8d0c4',
          400: '#aaa094',
          500: '#7d7367',
          600: '#635a4f',
          700: '#4c443b',
          800: '#352f28',
          900: '#231e19',
          950: '#14110d'
        },
        // Terracota suave: conserva la identidad naranja con menor saturación.
        sunshine: {
          50: '#fffaf6',
          100: '#f9eee6',
          200: '#f1dacb',
          300: '#e5bea4',
          400: '#d49b77',
          500: '#c17d55',
          600: '#a96342',
          700: '#8c5039',
          800: '#704032',
          900: '#573329',
          950: '#2d1c16'
        },
        'sunshine-orange': {
          50: '#fff9f5',
          100: '#f8ece3',
          200: '#efd6c5',
          300: '#dfb499',
          400: '#ca8e6b',
          500: '#b77550',
          600: '#9c5d40',
          700: '#804b36',
          800: '#663d2e',
          900: '#503128',
          950: '#2c1b15'
        },
        border: 'hsl(var(--border))',
        input: 'hsl(var(--input))',
        ring: 'hsl(var(--ring))',
        background: 'hsl(var(--background))',
        foreground: 'hsl(var(--foreground))',
        primary: {
          DEFAULT: 'hsl(var(--primary))',
          foreground: 'hsl(var(--primary-foreground))'
        },
        secondary: {
          DEFAULT: 'hsl(var(--secondary))',
          foreground: 'hsl(var(--secondary-foreground))'
        },
        destructive: {
          DEFAULT: 'hsl(var(--destructive))',
          foreground: 'hsl(var(--destructive-foreground))'
        },
        muted: {
          DEFAULT: 'hsl(var(--muted))',
          foreground: 'hsl(var(--muted-foreground))'
        },
        accent: {
          DEFAULT: 'hsl(var(--accent))',
          foreground: 'hsl(var(--accent-foreground))'
        },
        card: {
          DEFAULT: 'hsl(var(--card))',
          foreground: 'hsl(var(--card-foreground))'
        },
        popover: {
          DEFAULT: 'hsl(var(--popover))',
          foreground: 'hsl(var(--popover-foreground))'
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif']
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)',
        'card-hover': '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)'
      },
      borderRadius: {
        lg: 'var(--radius)',
        md: 'calc(var(--radius) - 2px)',
        sm: 'calc(var(--radius) - 4px)'
      }
    }
  },
  plugins: []
}

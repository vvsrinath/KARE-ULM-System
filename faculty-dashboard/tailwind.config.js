/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: { 900: '#123d8a', 800: '#1648a3', 50: '#f5f8ff' }
      }
    },
  },
  plugins: [],
}

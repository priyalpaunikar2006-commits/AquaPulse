/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        teal: {
          600: '#0D9488',
          700: '#0F766E',
        },
      },
    },
  },
  plugins: [],
};

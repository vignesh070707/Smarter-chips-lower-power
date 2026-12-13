/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#040814',
          900: '#070e20',
          800: '#0c1630',
        },
        electric: '#00d4ff',
        efficiency: '#10b981',
        thermal: '#f59e0b',
      },
    },
  },
  plugins: [],
};

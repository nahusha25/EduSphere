const colors = require('tailwindcss/colors')

// Navy-tinted neutrals. `gray` and `slate` share them so every page sits on one scale.
const ink = {
  50: '#F7F9FC',
  100: '#EEF1F7',
  200: '#DFE4EE',
  300: '#C5CDDD',
  400: '#6C7894',
  500: '#56617D',
  600: '#434E6A',
  700: '#323C57',
  800: '#212B47',
  900: '#0F1838',
}

const cobalt = {
  50: '#EEF1FD',
  100: '#DFE5FB',
  200: '#C6D0F7',
  300: '#9FAFF0',
  400: '#7187E6',
  500: '#4A63DA',
  600: '#2B46C9',
  700: '#2239A8',
  800: '#1C2F86',
  900: '#172663',
}

module.exports = {
  presets: [require('frappe-ui/src/utils/tailwind.config')],
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
    './node_modules/frappe-ui/src/components/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'Inter', 'sans-serif'],
      },
      fontSize: {
        '3xs': ['11px', { lineHeight: '1.4', letterSpacing: '0', fontWeight: '450' }],
        '2xs': ['12px', { lineHeight: '1.45', letterSpacing: '0', fontWeight: '450' }],
        xs: ['12.5px', { lineHeight: '1.5', letterSpacing: '0', fontWeight: '450' }],
        sm: ['13.5px', { lineHeight: '1.5', letterSpacing: '0', fontWeight: '450' }],
        base: ['15px', { lineHeight: '1.5', letterSpacing: '0', fontWeight: '450' }],
        lg: ['17px', { lineHeight: '1.4', letterSpacing: '-0.005em', fontWeight: '450' }],
        xl: ['21px', { lineHeight: '1.25', letterSpacing: '-0.01em', fontWeight: '500' }],
        '2xl': ['27px', { lineHeight: '1.15', letterSpacing: '-0.015em', fontWeight: '500' }],
        '3xl': ['34px', { lineHeight: '1.1', letterSpacing: '-0.02em', fontWeight: '500' }],
      },
      borderRadius: {
        DEFAULT: '6px',
        md: '8px',
        lg: '10px',
        xl: '14px',
        '2xl': '18px',
      },
      boxShadow: {
        sm: '0 1px 2px rgba(15, 24, 56, 0.05)',
        md: '0 2px 4px rgba(15, 24, 56, 0.04), 0 10px 24px -8px rgba(15, 24, 56, 0.14)',
        lg: '0 4px 8px rgba(15, 24, 56, 0.05), 0 18px 36px -12px rgba(15, 24, 56, 0.2)',
        xl: '0 28px 64px -20px rgba(15, 24, 56, 0.38)',
        '2xl': '0 36px 80px -24px rgba(15, 24, 56, 0.45)',
      },
      colors: {
        gray: ink,
        slate: ink,
        indigo: cobalt,
        violet: colors.violet,
        sky: colors.sky,
        emerald: colors.emerald,
        teal: colors.teal,
        amber: colors.amber,
        rose: colors.rose,
        blue: colors.blue,
        fuchsia: colors.fuchsia,
        navy: { DEFAULT: '#0F1838', soft: '#1B2752' },
        gold: { DEFAULT: '#FFB81C', hover: '#FFC747', soft: '#FFF5DC' },
        brand: { DEFAULT: '#2B46C9', hover: '#2239A8', soft: '#EEF1FD', line: '#CDD6F8' },
        tide: { DEFAULT: '#0B7285', hover: '#095C6B', soft: '#E5F4F6', line: '#BCDFE6' },
        line: { DEFAULT: '#DFE4EE', soft: '#EAEEF5' },
        canvas: '#F2F5FA',
        panel: '#F8FAFD',
      },
    },
  },
  plugins: [],
}

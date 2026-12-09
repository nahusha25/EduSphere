const colors = require('tailwindcss/colors')

module.exports = {
  presets: [require('frappe-ui/src/utils/tailwind.config')],
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}',
    './node_modules/frappe-ui/src/components/**/*.{vue,js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        slate: colors.slate,
        indigo: colors.indigo,
        violet: colors.violet,
        sky: colors.sky,
        emerald: colors.emerald,
        teal: colors.teal,
        amber: colors.amber,
        rose: colors.rose,
        blue: colors.blue,
        'odoo-plum': {
          DEFAULT: '#714B67',
          hover: '#5D3D55',
          soft: '#F6EFF4',
          border: '#E4D3DF',
        },
        'odoo-teal': {
          DEFAULT: '#017E84',
          hover: '#01666B',
          soft: '#E6F4F5',
          border: '#BCE3E5',
        },
      },
    },
  },
  plugins: [],
}

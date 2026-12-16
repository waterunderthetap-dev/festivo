/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "SF Pro Text", "Segoe UI", "Roboto", "sans-serif"],
      },
      borderRadius: { squircle: "28px", pill: "999px" },
      transitionTimingFunction: { spring: "cubic-bezier(.34,1.56,.64,1)" },
    },
  },
  plugins: [],
};

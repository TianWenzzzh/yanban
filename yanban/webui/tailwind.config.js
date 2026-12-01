/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        gray: Object.fromEntries(Object.entries({
          50: "248 250 252", 100: "241 245 249", 200: "226 232 240", 300: "203 213 225",
          400: "148 163 184", 500: "100 116 139", 600: "71 85 105", 700: "51 65 85",
          800: "30 41 59", 900: "15 23 42", 950: "2 6 23",
        }).map(([shade, rgb]) => [shade, `rgb(var(--gray-${shade}) / <alpha-value>)`])),
        primary: {
          50: "#eff6ff",
          100: "#dbeafe",
          200: "#bfdbfe",
          300: "#93c5fd",
          400: "#60a5fa",
          500: "#3b82f6",
          600: "#2563eb",
          700: "#1d4ed8",
        },
      },
      fontFamily: {
        sans: 'system-ui, -apple-system, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif',
      },
    },
  },
  plugins: [],
};

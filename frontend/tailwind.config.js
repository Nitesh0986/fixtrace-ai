/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        canvas: "#080D18",
        surface: "#101827",
        card: "#151F30",
        accent: "#35D6C5",
        secondary: "#4D8DFF",
        warning: "#F5B942",
        critical: "#FF5C68",
        success: "#35C98A",
        ink: "#F4F7FC",
        muted: "#94A3B8",
      },
      fontFamily: {
        sans: ["Inter", "Manrope", "system-ui", "sans-serif"],
        display: ["Space Grotesk", "Manrope", "sans-serif"],
      },
    },
  },
  plugins: [],
};

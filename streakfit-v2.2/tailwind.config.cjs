// Build with Tailwind CSS 3.4.17 from the application directory.
module.exports = {
  content: ['./public/index.html', './public/annotate.html', './public/app.js', './public/core/ui_adapter.js'],

      darkMode: "class",
      theme: {
        extend: {
          colors: {
            "primary": "var(--lime)",
            "primary-container": "var(--lime)",
            "on-primary": "#0c140e",
            "primary-fixed": "var(--lime-soft)",
            "surface": "var(--panel)",
            "surface-container": "var(--panel)",
            "surface-container-high": "var(--panel-2)",
            "surface-container-low": "var(--bg)",
            "surface-container-lowest": "var(--bg)",
            "surface-bright": "var(--panel-2)",
            "background": "var(--bg)",
            "on-surface": "var(--ink)",
            "on-surface-variant": "var(--muted)",
            "outline": "var(--line)",
            "outline-variant": "var(--line)",
            "tertiary": "var(--orange)",
            "tertiary-container": "var(--orange)",
            "secondary": "var(--blue)",
            "secondary-container": "var(--green)",
            "error": "var(--orange)",
            "error-container": "#93000a",
          },
          fontFamily: {
            "display": ["Manrope", "sans-serif"],
            "display-lg": ["Manrope", "sans-serif"],
            "headline-lg": ["Manrope", "sans-serif"],
            "headline-md": ["Manrope", "sans-serif"],
            "headline-sm": ["Manrope", "sans-serif"],
            "body-lg": ["Manrope", "sans-serif"],
            "body-md": ["Manrope", "sans-serif"],
            "body-sm": ["Manrope", "sans-serif"],
            "label-lg": ["IBM Plex Mono", "monospace"],
            "label-md": ["IBM Plex Mono", "monospace"],
            "label-sm": ["IBM Plex Mono", "monospace"],
            "mono": ["IBM Plex Mono", "monospace"]
          }
        }
      }
};

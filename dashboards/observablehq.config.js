// Configuración de Observable Framework (ADR 0005).
// Build estático → dist/ → GitHub Pages. Los data loaders (src/data/*.py)
// leen las vistas kpi.* de Neon con DATABASE_URL_LECTOR durante el build.

export default {
  title: "Datos Colombia",
  pages: [
    {name: "Pulso macro", path: "/macro"},
    {name: "Fuentes y frescura", path: "/fuentes"},
  ],
  head: '<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📊</text></svg>">',
  root: "src",
  style: "styles.css",
  // GitHub Pages sirve bajo /<repo>/: el base se fija en el workflow (BASE_PATH).
  base: process.env.BASE_PATH ?? "/",
  footer: ({path}) =>
    `Datos abiertos de Colombia · fuentes y fecha de corte en cada gráfica · <a href="https://github.com/nicolascastillo17/datos-colombia">código y datos</a>`,
  toc: false,
  sidebar: true,
};

export default defineNuxtConfig({
  ssr: false,
  compatibilityDate: '2025-07-15',
  devtools: { enabled: false },
  modules: ['@pinia/nuxt'],
  css: ['vuetify/styles', '@fontsource-variable/golos-text', 'maplibre-gl/dist/maplibre-gl.css', 'leaflet/dist/leaflet.css', '~/assets/main.css'],
  build: { transpile: ['vuetify'] },
  runtimeConfig: { public: { apiBase: '' } },
  app: { head: { htmlAttrs: { lang: 'ru' }, title: 'Объекты Сургута', meta: [{ name: 'theme-color', content: '#1854c9' }] } }
})

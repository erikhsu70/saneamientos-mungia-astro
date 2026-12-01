import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://saneamientosmungia.com',
  base: process.env.ASTRO_BASE || '/',
  output: 'static',
  trailingSlash: 'always',
  redirects: {
    '/blog/como-se-depuran-aguas-residuales/': '/blog/depuracion-aguas-residuales/',
    '/blog/tecnologia-de-vanguardia-para-un-mantenimiento-preciso/': '/blog/inspeccion-robotizada-tuberias/',
    '/blog/que-es-un-pozo-ciego/': '/blog/pozo-ciego/',
    '/blog/que-hacer-cuando-una-arqueta-rebosa/': '/blog/arqueta-rebosa/',
    '/blog/tecnologia-y-compromiso-para-una-infraestructura-de-saneamiento-sostenible/': '/blog/tecnologia-saneamiento-sostenible/',
  },
});

# El front de StatsPro

La interfaz nueva (US-237, ADR-014): Next.js, Tailwind y shadcn/ui. Cómo está armada y por qué:
[`docs/info_modulo/16-front-nextjs.md`](../docs/info_modulo/16-front-nextjs.md).

Hace falta Node 24.15 o más nuevo. La primera vez, en esta carpeta: `npm ci`.

| Comando | Qué hace |
|---|---|
| `npm run dev` | abre el front en `http://localhost:3000` y recarga al guardar |
| `npm run lint` | estilo (ESLint) |
| `npm run tipos` | tipos (TypeScript) |
| `npm test` | tests (Vitest). `npm run test:mirar` los repite al guardar |
| `npm run build` | genera los archivos estáticos en `out/` |

`make web_check`, desde la raíz, corre los cuatro chequeos del CI.

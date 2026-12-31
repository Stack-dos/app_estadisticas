# El front de StatsPro

La interfaz nueva (US-237, ADR-014): Next.js, Tailwind y shadcn/ui. Cómo está armada y por qué:
[`docs/info_modulo/16-front-nextjs.md`](../docs/info_modulo/16-front-nextjs.md).

Hace falta Node 24.15 o más nuevo. La primera vez, en esta carpeta: `npm ci`.

| Comando | Qué hace |
|---|---|
| `make web` (desde la raíz) | levanta la API y el front juntos, y recarga al guardar. Imprime la dirección para abrir |
| `npm run lint` | estilo (ESLint) |
| `npm run tipos` | tipos (TypeScript), y que los de la API estén al día |
| `npm test` | tests (Vitest). `npm run test:mirar` los repite al guardar |
| `npm run build` | genera los archivos estáticos en `out/` |
| `npm run e2e` | tests E2E (Playwright), sobre el último build. `make web_e2e`, desde la raíz, compila antes |
| `make tipos_api` (desde la raíz) | regenera los tipos después de cambiar la API |

`make web_check`, desde la raíz, corre los mismos chequeos que el job `web` del CI.

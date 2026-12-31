# HANDOFF — estado exacto y siguiente acción

> Actualizado: 2026-11-14 (sesión 1). Leer después: `PROJECT_PROGRESS.md`, `BLOCKERS.md`, `PROJECT_MASTER_PLAN.md`.

## Dónde estamos (2026-11-15)
- **Versión estable confirmada**: commit `54b7996` en la rama `proyecto/biblioteca-apologetica`, etiqueta
  `estable-rediseno-2026-11-15` (rediseño + todo `_proyecto/`). Sin push. `main` no se toca.
- Fases 0, 1, 2 y 4 terminadas. Fase 3 (pilotos) en revisión.
- El propietario autorizó: instalar Hugo (hecho), leer fuentes públicas con curl (`scripts/leer_fuente.py`), y este commit.
- Pilotos (todos en estado BORRADOR):

| Dossier | Revisión adversarial | Refuerzo documental + correcciones | Revisión documental |
|---|---|---|---|
| D01 Saná | hecha: NO RESISTE | lanzado (autor R03) | pendiente |
| D17 Mateo 16:18 | hecha: RESISTE CON CORRECCIONES | lanzado (autor R04) | pendiente |
| D26 Honorio | hecha: RESISTE CON CORRECCIONES | lanzado (autor R05) | pendiente |
| D31 607 a.C. | reanudada (R01) | pendiente | pendiente |
| D35 Ocultamiento | reanudada (R09) | pendiente | pendiente |
| D41 Resurrección | reanudada (R07) | pendiente | pendiente |

## Siguiente acción (en orden)
1. Comprobar en cada carpeta de piloto qué existe: `revision_adversarial.md`, `correcciones.md`, `fuentes_raw/`. Lo que falte se
   relanza: revisión con `investigadores/PROMPT_REVISION.md`; refuerzo con `investigadores/PROMPT_REFUERZO.md` (lo hace el autor).
2. Tras el refuerzo: `build_dossier.py <carpeta> --check`, contar fuentes verificadas en `fuentes.json` (mínimo 8 primarias) y
   lanzar la **revisión documental** (revisor de `DOSSIER_REGISTRY.json`, distinto del autor) sobre el texto corregido.
3. Lectura completa del director; si cumple `QUALITY_CONTROL.md` §5 → `scripts/estado.py APROBACION_EDITORIAL Dxx` →
   `scripts/integrar.py Dxx` → compilar con Hugo → `manifest.py verify`. Si no, vuelve al autor.
4. Lanzar los 44 restantes en tandas de ≤ 3 dossieres (el límite de uso se agota con unas 9-10 ejecuciones pesadas por ventana
   de 5 h): redacción → adversarial → refuerzo y correcciones → documental.
5. Fases 8-9: auditoría global y entrega. Commits solo cuando el propietario lo pida.

## Comandos útiles
- Hugo: `"%LOCALAPPDATA%/Microsoft/WinGet/Packages/Hugo.Hugo.Extended_Microsoft.Winget.Source_8wekyb3d8bbwe/hugo.exe" server --buildFuture`
  (o la configuración `hugo` de `.claude/launch.json`).
- Construir un dossier: `python _proyecto/scripts/build_dossier.py _proyecto/dossieres/Dxx-slug`
- Estado de los 50: `python _proyecto/scripts/integrar.py --lista`

## Cómo reanudar
El propietario escribe «continúa el proyecto». La sesión nueva lee este archivo y sigue desde «Siguiente acción».

## Decisiones ya tomadas (no reabrir)
- Los dossieres nuevos usan la familia visual «Índice lateral + portada» (CSS literal de `paracleto-dossier.html`), con paletas
  esmeralda (islam), pergamino (historia/Biblia/patrística) y marino (doctrina/filosofía/exégesis). Desde el 2026-12-30
  `integrar.py` les aplica después el sistema visual «Ultramar», común a todo el sitio (ver `DESIGN_AUDIT.md` §7).
- Los investigadores escriben Markdown estructurado; solo el director genera HTML e integra.
- No se corrige contenido antiguo: solo `RECOMENDACIONES_DOSSIERES_ANTIGUOS.md`. Excepción encargada por el propietario el 2026-12-31: el dossier de Isaías 42 (`static/refutaciones/isaias-42-siervo.html` y su envoltorio), renovado por completo y registrado como RENOVADO en `PROTECTED_FILES.json`. Fuentes en `dossieres/R-isaias-42-siervo/fuentes.json`.
- No se hace push a `main`.

## Pendiente de decisión del propietario
- Permiso para instalar Hugo (`winget install Hugo.Hugo.Extended`).
- Permiso para commits locales en la rama del proyecto.
- Si quiere que se aplique alguna de las correcciones de `RECOMENDACIONES_DOSSIERES_ANTIGUOS.md`.

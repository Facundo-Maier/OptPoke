# Estructura técnica actual — Opt. Poke

Este documento describe cómo está organizado `develop` actualmente. La [arquitectura propuesta](ARQUITECTURA_PROPUESTA.md) se revisa por separado; las decisiones de producto pendientes viven en [ROADMAP.md](ROADMAP.md) y las instrucciones de uso en [MANUAL_USUARIO.md](MANUAL_USUARIO.md).

## Recorrido de los datos

El navegador carga HTML, CSS y JavaScript desde el servidor local FastAPI. La interfaz llama a `/api/...`; el servidor valida las operaciones y guarda el progreso en SQLite. El catálogo versionado se lee desde `data/` y se incorpora sin sobrescribir los objetivos personales. Las imágenes se solicitan bajo demanda a fuentes permitidas y se guardan en una caché local.

No hay cuentas ni sincronización con servicios externos. La base SQLite y la caché viven en `~/.optpoke/` o en `OPTPOKE_DATA_DIR`, fuera del repositorio. `app/demo.py` usa una carpeta temporal separada de los datos personales.

## Responsabilidades actuales

| Ruta | Responsabilidad |
| --- | --- |
| `app/main.py` | Inicializa FastAPI y SQLite, registra rutas y sirve el HTML inicial. |
| `app/dex/routes.py`, `service.py`, `repository.py` | API de objetivos y resumen, ediciones transaccionales de Pokédex y consultas SQLite. El resumen reúne también contadores Bank y cacerías. |
| `app/bank/routes.py`, `task_service.py`, `repository.py`, `link_validation.py`, `home_reconciliation.py` | API Bank, operaciones transaccionales, consultas SQLite, validación de vínculos y conciliación de créditos Bank → HOME. |
| `app/hunts/routes.py`, `service.py`, `repository.py`, `probability.py` | API de cacerías, operaciones transaccionales, consultas SQLite y probabilidad acumulada; las fases registran opcionalmente la especie secundaria sin alterar los cálculos. |
| `app/math_utils.py` | Importación de compatibilidad para el cálculo de probabilidad trasladado a cacerías. |
| `app/games/routes.py`, `service.py`, `repository.py`, `order.py` | API de juegos y partidas, operaciones transaccionales, persistencia y orden del catálogo compartido con Bank. |
| `app/storage/connection.py`, `schema.py`, `migrations.py`, `catalog_seed.py` | Conexión y transacciones SQLite; esquema inicial; migraciones aditivas; catálogo, juegos y bloqueos iniciales. |
| `app/db.py` | Importaciones de compatibilidad para el código y las pruebas que todavía usan el módulo original. |
| `app/imports/routes.py`, `austin.py`, `legacy.py`, `xlsx_reader.py` | Vista previa y aplicación AustinJohn, importaciones iniciales de Bank/cacerías y lectura XLSX sin ejecutar fórmulas. |
| `app/backups/routes.py`, `json_backup.py` | API de exportación/restauración JSON v1, validación de respaldos antiguos y reemplazo transaccional del progreso. |
| `app/austin_import.py`, `app/importers.py`, `app/xlsx.py` | Alias de compatibilidad para las rutas de importación anteriores. |
| `app/cli.py` | Punto de entrada de importaciones iniciales; carga los importadores históricos desde `app/imports/`. |
| `app/bank_links.py` | Alias de compatibilidad para la normalización de vínculos trasladada a Bank. |
| `app/sprites/routes.py`, `cache.py` | API de imágenes y variedades; validación de fuentes, descarga bajo demanda, caché y modo sin conexión. |
| `app/sprite_cache.py` | Alias de compatibilidad para el módulo de caché trasladado a `app/sprites/`. |
| `static/index.html`, `static/app.js`, `static/dex-list.js`, `static/sprites.js`, `static/styles.css` | Interfaz servida directamente; navegación, pantallas, lista Pokédex, resolución de sprites y estilos. |
| `data/` | Catálogo factual y bloqueos shiny iniciales; no contiene el progreso del usuario. |
| `tests/`, `scripts/`, `.github/workflows/` | Pruebas, auditoría de sprites, controles de publicación y automatización de CI/release. |

## Persistencia y compatibilidad

`app/storage/migrations.py` aplica migraciones aditivas al iniciar y conserva los datos de instalaciones anteriores. `app/backups/` exporta y restaura el progreso JSON; `app/imports/` separa la vista previa AustinJohn de la aplicación de cambios. Los aportes Bank → HOME se calculan al modificar tareas u objetivos vinculados; no se leen partidas ni Pokémon HOME. Un Excel aplicado fija la base HOME de cada fila reconocida, incluso si su valor visible no cambia; `imported_home_floor` registra las transferencias de la tarea ya absorbidas por esa importación. Nuevas transferencias aportan solo el excedente. Las reglas visibles para el usuario se explican en el [manual](MANUAL_USUARIO.md).

## Límites estructurales actuales

`static/app.js` concentra la mayoría de las pantallas; `static/styles.css` reúne estilos base y ajustes posteriores. Algunos módulos aún importan `app/db.py` como alias de compatibilidad. El resumen de `app/dex/repository.py` consulta tablas de otras funciones y podrá delegarlas cuando se extraigan sus lecturas. Este documento registra el estado presente.

# Opt. Poke

Organizador local de Living Shiny Dex, objetivos Bank y cacerías.
Python 3.11+ y navegador; FastAPI, SQLite y JavaScript sin compilación.
Esta entrega corresponde a **v0.2.0**; consultá [Releases](https://github.com/Facundo-Maier/OptPoke/releases) para ver las versiones publicadas. **v0.2.0** reúne la gestión de juegos, partidas y tareas Bank, y la conciliación de transferencias declaradas con el progreso de la Pokédex. Los hitos para cacerías avanzadas y el comparador figuran en el [roadmap](docs/ROADMAP.md).

## Instalación

La instalación para uso habitual sigue `main`, donde se integran las versiones probadas. `develop` contiene el trabajo para próximas versiones.

```bash
git clone --branch main https://github.com/Facundo-Maier/OptPoke.git
cd OptPoke
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abrir http://127.0.0.1:8000. En PowerShell, activar con
`.venv\Scripts\Activate.ps1` y usar `python` en lugar de `python3`.
La base personal se conserva en `~/.optpoke/optpoke.db` o en `OPTPOKE_DATA_DIR`.
No se importa progreso automáticamente. Servicio local, sin autenticación:
no exponer el puerto a Internet.

## Demo ficticia

Con las dependencias instaladas:

```bash
python -m app.demo
```

Abrir http://127.0.0.1:8001. Incluye ejemplos inventados de colección, Bank y
cacerías, y un aviso visible de DEMO. Cada ejecución usa una carpeta temporal
nueva, incluso si `OPTPOKE_DATA_DIR` estaba configurado. Nunca lee la base
personal; al cerrar normalmente se eliminan los datos temporales. Para reiniciar
los ejemplos, cerrar con Ctrl+C y volver a ejecutar. No importar datos personales
en una sesión que se vaya a mostrar a otras personas.

## Progreso y actualización

La importación XLSX se hace desde Configuración, con vista previa y confirmación independientes para Shiny y Living. La exportación JSON permite hacer copias de seguridad; restaurar **reemplaza** el progreso actual. El [manual de uso](docs/MANUAL_USUARIO.md) explica HOME, EVO, OT, tareas Bank y partidas. Guardá respaldos y Excel fuera del repositorio.

Para actualizar la instalación de uso habitual: exportar un respaldo propio, detener el servidor y, desde `main`, ejecutar `git pull --ff-only origin main`, instalar `pip install -r requirements.txt` y volver a iniciarlo. Si ya trabajás en `develop` o en una rama de prueba, seguí el flujo de ramas indicado abajo.

## Auditoría de sprites (opcional)

Para comprobar las imágenes de tu caché local **sin acceder a Internet**:

```bash
node scripts/auditar_sprites.cjs --solo-especiales
```

Se generan informes CSV/JSON en `reportes_sprites/` (ignorados por Git).
`sin_comprobar` significa que todavía no se consultó una fuente, **no** que falte el sprite. Un archivo cacheado tampoco garantiza que su variante o color sea correcto.
La [guía de auditoría](docs/SPRITES.md) explica cómo revisar las formas y cómo ejecutar comprobaciones externas opcionales y limitadas mediante el servidor local.

## Flujo de ramas

Los cambios se implementan en **ramas nuevas creadas desde `develop`** y se proponen mediante PR hacia `develop`, con pruebas en la propia rama. Solo se integra `develop` en `main` para una versión probada y destinada a publicación; ver [Releases](docs/RELEASING.md).

## Desarrollo

```bash
pip install -r requirements-dev.txt
pytest -q
node --test tests/test_*.cjs
python scripts/check_public.py
```

Node 22 para las pruebas JavaScript. Los tests habituales usan datos sintéticos;
no se necesitan archivos personales para ejecutar la suite.
CI ejecuta las pruebas en Python 3.11 y 3.12 y revisa los archivos versionados.
No hay bundle frontend que compilar: HTML, CSS y JS se sirven directamente.

## Publicación y licencia

- [Guía para preparar y publicar versiones](docs/RELEASING.md)
- [Cambios](CHANGELOG.md) y [roadmap](docs/ROADMAP.md)
- Código propio: **MIT**, Copyright (c) 2026 Facundo Maier. Conservar LICENSE.
- [Atribuciones y condiciones de terceros](THIRD_PARTY_NOTICES.md).

Las distribuciones no incluyen bases personales, respaldos, Excel ni sprites.


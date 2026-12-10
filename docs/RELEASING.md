# Preparación y publicación de versiones — Opt. Poke

Esta guía es para quien mantiene el repositorio. Define cuándo un cambio entra en `develop`, cómo se prepara una versión en `main` y qué ocurre al crear su etiqueta. No es un manual de uso de la aplicación; para eso consultá [MANUAL_USUARIO.md](MANUAL_USUARIO.md).

La primera release pública, **[v0.1.99](https://github.com/Facundo-Maier/OptPoke/releases/tag/v0.1.99)**, se publicó el 13 de noviembre de 2026 con ZIP y `SHA256SUMS`. No se deben volver a crear ni mover esa etiqueta.

Usamos versiones tipo SemVer: MAJOR para incompatibilidades de contratos estables, MINOR para funciones nuevas compatibles y PATCH para correcciones. Durante `0.x`, el proyecto todavía está en desarrollo. El alcance y los criterios de cierre de cada versión figuran en [ROADMAP](ROADMAP.md). Los comandos de esta guía usan `v0.2.0` como ejemplo; para futuras entregas, sustituirla por la versión correspondiente.

## Flujo de trabajo de cambios

1. Crear una rama `feat/...`, `fix/...` o `chore/...` desde `develop`, implementar cambios y ejecutar las pruebas documentadas en [README](../README.md).
2. Probar el cambio en su propia rama y abrir un Pull Request hacia `develop`. Revisar el diff (en particular privacidad/licencias), la interfaz cuando corresponda y GitHub Actions antes de integrar.
3. Para una versión nueva, actualizar `pyproject.toml`, la versión de la API en `app/main.py`, la versión visible en `static/index.html` y la entrada en `CHANGELOG.md` mediante PR hacia `develop`. Al preparar el PR de publicación, fijar la fecha prevista en el historial y revisar que el README describa la entrega y enlace las releases publicadas. Si la publicación se retrasa, ajustar la fecha antes de etiquetar. No marcar el hito de publicación del roadmap como completado hasta que la release esté publicada.
4. Probar los cambios integrados en `develop` y abrir una PR de `develop` hacia `main`. Mergear únicamente la versión ya probada, con CI aprobado. Conservar la historia usando merge commit para esta PR entre ramas permanentes. **Esto no crea automáticamente una nueva release**. Conservar `main` y `develop`; solo se eliminan las ramas temporales de cambios.
5. Esperar a que el CI del commit integrado en `main` termine correctamente. Después, crear y subir una **etiqueta anotada nueva** (sin reutilizar las existentes):

```bash
git switch main
git pull --ff-only origin main
git tag -a v0.2.0 -m "Opt. Poke 0.2.0"
git push origin v0.2.0
```

6. Al subir la etiqueta, el workflow `Release` vuelve a ejecutar las pruebas mediante el workflow de CI reutilizable. Solo si pasan, comprueba que el commit etiquetado esté incluido en el historial de `main`, valida el tag contra `pyproject.toml` y el changelog, y genera el paquete y su checksum antes de crear una release en borrador.
7. Abrir ese borrador en [Releases](https://github.com/Facundo-Maier/OptPoke/releases), revisar las notas y comprobar que adjunte `OptPoke-v0.2.0.zip` y `SHA256SUMS`. Descargar ambos en una carpeta aparte y ejecutar `sha256sum -c SHA256SUMS` para comprobar la integridad del ZIP; revisar también su contenido antes de publicar. Publicar **ese mismo borrador**, sin crear otra release manual para la misma etiqueta. El checksum verifica la integridad, no la ausencia de datos privados.
8. Tras publicar, marcar el hito de publicación del roadmap mediante un PR hacia `develop`. Para el siguiente cambio, partir de `develop` actualizado.

No incluir SQLite, Excel, respaldos, cachés de sprites ni archivos personales en commits o distribuciones. Comprobar también las capturas. `git archive` empaqueta los archivos versionados del commit etiquetado. El workflow ejecuta `scripts/check_public.py` antes de empaquetar; ese control no elimina archivos del ZIP. `.gitignore` tampoco excluye archivos que ya estén versionados, por lo que **la revisión humana sigue siendo necesaria**.

Las correcciones de documentación/auditoría que no requieren modificar el producto pueden entrar por PR sin mover la etiqueta v0.1.99 ni publicar una nueva release.

## Comprobación de la rama de release

El checkout descarga el historial completo (`fetch-depth: 0`). Antes de empaquetar, se actualiza `origin/main` y `git merge-base --is-ancestor` verifica que contenga el commit etiquetado. Se admiten tanto el último commit de `main` como versiones anteriores integradas; un commit exclusivo de `develop` o de otra rama detiene el trabajo sin generar ZIP ni borrador. Si no se puede obtener `main`, el paso también falla.

Esta comprobación debe estar integrada en `main` antes de crear la siguiente etiqueta. Las etiquetas antiguas utilizan el workflow de su propio commit y no adquieren esta regla retroactivamente. Tampoco impide crear releases manuales desde GitHub. No crear etiquetas de prueba en el repositorio público: las pruebas simulan ramas y etiquetas en repositorios temporales locales.

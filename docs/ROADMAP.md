# Hoja de ruta — Opt. Poke

Esta hoja de ruta reúne los hitos del proyecto. Consultá el [historial de cambios](../CHANGELOG.md) para ver los detalles de cada versión.

## Objetivo de la v1.0

Opt. Poke será una herramienta local fiable para el uso habitual de su autor: seguir la Living Dex y la Shiny Dex, organizar tareas de Pokémon Bank, registrar cacerías y comparar métodos dentro de un alcance verificado. La prioridad es conservar el progreso y representar con claridad qué datos son ciertos, cuáles faltan y qué funciones están disponibles.

La v1.0 no exige cubrir todos los juegos, especies, formas o métodos posibles, ni ofrecer instalación asistida o sincronización en la nube. El alcance realmente soportado y las limitaciones se documentarán antes de publicarla. Las versiones de abajo son hitos de trabajo; si la v0.6 cumple lo necesario, se puede pasar directamente a la v0.9 sin crear versiones 0.7 u 0.8.

## Hecho en v0.1.x

- [x] Catálogo LivingFormLITE y S-LivingFormLITE actualizado (1.284 entradas normales y 1.214 shiny).
- [x] Pokédex en lista, con progreso en HOME, edición, búsqueda, filtros, candados y marcador de OT ajeno.
- [x] Paginación por rangos, estética Teselia/Unova, cabecera y sprite seleccionado persistentes.
- [x] Persistencia SQLite local, copias de seguridad JSON y datos privados separados del código.
- [x] Caché persistente de sprites, modo offline e importadores XLSX independientes con vista previa.
- [x] Base de tareas Bank y registro de cacerías.
- [x] Pruebas Python/JavaScript, CI y primera release pública v0.1.99.

## Cierre de imágenes previo a v0.2

- [x] Herramienta reproducible de auditoría local de sprites, sin red por defecto: `scripts/auditar_sprites.cjs`.
- [x] Documentar estados y comprobación opcional por lotes: [SPRITES.md](SPRITES.md).
- [x] Ejecutar la auditoría en WSL (17/11): 638 objetivos, 631 en caché, 7 sin comprobar y 0 con fuentes agotadas.
- [x] Corregir los alias problemáticos y revisar visualmente los casos restantes (verificación visual satisfactoria informada por el usuario).
- [x] Registrar el resultado y conservar los marcadores para las formas sin fuente exacta; no se fuerzan imágenes incorrectas.

## v0.2 — Progreso, juegos y Pokémon Bank

La v0.2 reúne el seguimiento de la colección y de las tareas de Bank por juego y partida.

- [x] **Juegos y partidas.** Catálogo por generación, disponibilidad por juego y Shiny Charm por partida.
- [x] **Plan Bank.** Tareas editables con partida opcional, asignación en bloque de tareas anteriores y filtros por juego y partida.
- [x] **Progreso en la Dex.** Vínculos con Shiny y Living Dex, conciliación de transferencias elegibles a HOME, estados de OT separados y marca EVO.
- [x] **Navegación y compatibilidad.** Menú plegable, paginación en la cabecera y migraciones SQLite y respaldos JSON compatibles con datos anteriores.
- [x] **Prueba de uso con datos locales.** Recorridos de la checklist probados por el usuario en una copia de sus datos, incluido el ajuste final del filtro de partidas.
- [x] **Publicación.** [v0.2.0](https://github.com/Facundo-Maier/OptPoke/releases/tag/v0.2.0).

El filtro de la Dex por juegos disponibles figura como «Próximamente». Su implementación con datos de disponibilidad verificados está prevista para la v0.4.

## v0.3 — Cacerías avanzadas

Cada cacería nueva tiene un objetivo, un juego y un método. Distintas partidas del mismo juego pueden contribuir al mismo objetivo. Ver la [propuesta de modelo y migración](CACERIAS_03.md).

- [ ] **Historial anterior.** Conservar cada cacería, sus intentos, fases conocidas y sin intento, estado y probabilidades al actualizar SQLite, restaurar JSON o importar desde Excel.
- [ ] **Instancias.** Admitir partidas opcionales, contadores independientes y totales por cacería. Permitir elegir qué instancia recibe los intentos cuando hay varias activas.
- [ ] **Sesiones y fases.** Registrar intentos y duración manual por sesión. Anotar la especie del shiny secundario de forma opcional y permitir varias fases por sesión.
- [ ] **Métodos.** Empezar con Personalizado y Dynamax Adventures. En DA, contar solo aventuras terminadas como intentos efectivos del objetivo. Aplicar reglas verificadas por juego y Shiny Charm de la partida.
- [ ] **Estadísticas.** Mostrar tiempos observados y estimados, ritmo y probabilidad acumulada individual y global. Conservar las condiciones de los intentos anteriores.
- [ ] **Validación.** Probar edición, reinicio, migración repetida y exportación/restauración sin duplicar progreso ni alterar Bank o la Dex.

Los demás métodos se incorporarán a medida que se utilicen y se verifiquen sus reglas. El cronómetro automático queda para más adelante.

## v0.4 — Comparador de métodos

**Objetivo:** comparar métodos útiles para el usuario sin presentar como comprobados datos incompletos.

- [ ] Catálogo versionado de métodos por juego, con requisitos, probabilidades y fuentes verificables.
- [ ] Filtrar por juegos y partidas disponibles, Shiny Charm, OT y condiciones del método; considerar clonación únicamente cuando el juego y el procedimiento lo permitan.
- [ ] Mostrar duración prevista, preparación y requisitos, junto con los supuestos de la comparación.
- [ ] Incorporar nuevas especies, formas y métodos solo tras comprobar sus datos; indicar «sin datos suficientes» cuando corresponda.
- [ ] Implementar el filtro de objetivos obtenibles en los juegos disponibles únicamente con correspondencias verificadas por especie y forma; si no se puede validar, mantenerlo inactivo y documentar la limitación.

## v0.5 — Integración de funciones

**Objetivo:** poder pasar de un objetivo de Pokédex a sus tareas y cacerías relacionadas, y entender su estado en cada sección.

- [ ] Revisar recorridos entre Pokédex, Bank, partidas, cacerías y comparador; añadir vínculos o accesos donde aporten utilidad.
- [ ] Mantener coherentes los nombres, estados, filtros y cantidades mostradas en las distintas secciones.
- [ ] Probar los casos con varios ejemplares, varias partidas, tareas sin vínculo y objetivos sin método disponible, sin duplicar aportes de transferencias declaradas Bank → HOME.

## v0.6 — Interfaz

**Objetivo:** dedicar una versión a la claridad y comodidad de uso de todas las secciones ya funcionales.

- [ ] Revisar navegación, jerarquía visual, legibilidad y consistencia con la Pokédex en lista.
- [ ] Revisar escritorio y pantallas estrechas, desplazamiento, controles persistentes y diálogos.
- [ ] Mejorar estados vacíos, mensajes de error y confirmaciones para que se entienda qué acción se realizó y qué datos cambian.
- [ ] Comprobar navegación con teclado, etiquetas y foco visibles, contraste y preferencia de movimiento reducido.
- [ ] Probar visualmente los recorridos principales en esta versión antes de darla por cerrada.

## v0.9 — Versión de prueba previa a 1.0

**Objetivo:** utilizar durante un período la aplicación con una copia de los datos personales y detectar problemas del uso cotidiano antes de declarar la estabilidad.

- [ ] Crear y verificar un respaldo antes de probar migraciones o restauraciones con datos personales.
- [ ] Probar actualización desde la versión anterior, importación XLSX, exportación y restauración JSON, funcionamiento sin conexión y persistencia tras reiniciar.
- [ ] Revisar los recorridos habituales con la colección real, sin subir bases, hojas ni capturas con progreso al repositorio.
- [ ] Corregir errores que bloqueen esos recorridos, pierdan datos o muestren resultados engañosos; repetir la prueba afectada.
- [ ] Congelar el alcance funcional y documentar los límites que queden para 1.0.

## v1.0 — Versión estable para uso personal

- [ ] Pokédex, Bank, cacerías y comparador cumplen el alcance publicado y no tienen fallos conocidos que impidan su uso habitual.
- [ ] Actualización, migraciones y restauración de respaldo comprobadas; los cálculos y fuentes del comparador son trazables.
- [ ] Documentación de uso y limitaciones coherente con la aplicación; demo ficticia y distribución sin datos privados.
- [ ] Pruebas automatizadas y revisión manual de interfaz satisfactorias; publicar desde `main` según [RELEASING.md](RELEASING.md).

## Después de v1.0 — Ideas fuera del alcance acordado

- [ ] Evaluar si conviene identificar cada ejemplar para reconciliar transferencias individuales sin perder la separación entre tareas Bank y objetivos de colección.
- [ ] Estudiar la disponibilidad legítima por juego y partida y si es viable integrar datos externos de partidas o Pokémon HOME. No inferir posesión ni OT a partir de la selección de un juego.

## Calidad transversal

- [x] Documentación, licencia MIT del código, atribución de fuentes y demo ficticia.
- [x] GitHub Actions y release pública v0.1.99.
- [ ] Para cada cambio de datos o esquema, probar migración y respaldo antes de integrar la versión.
- [ ] Revisar la distribución de responsabilidades entre API, persistencia e interfaz en un cambio futuro, preservando el comportamiento existente.
- [ ] Revisar licencias de recursos nuevos y comprobar antes de cada release que no se publiquen Excel, cachés, capturas con progreso ni bases privadas.
- [ ] Mantener visibles las limitaciones de sprites, métodos y formas sin datos verificados; no sustituir deliberadamente una forma o color por otro.

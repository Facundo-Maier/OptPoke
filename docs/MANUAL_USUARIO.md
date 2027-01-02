# Manual de uso — Opt. Poke v0.2

La aplicación guarda en SQLite local el progreso que registrás. Las partidas representan tus perfiles de juego y las transferencias a Pokémon HOME se cargan manualmente.

## Juegos y partidas

En **Juegos y partidas**, marcá como disponibles los títulos que tenés. En instalaciones nuevas comienzan desmarcados; los títulos se muestran por generación. Podés crear varias partidas por juego y marcar Shiny Charm por separado en cada una. No se crean partidas automáticamente.

Al crear una tarea Bank, elegí el **juego** del catálogo; la **partida es opcional**. Podés planificar tareas para un juego que aún no está marcado Disponible y dejarlas «Sin partida asignada» hasta crear una partida. Las tareas anteriores sin partida siguen existiendo y muestran «Sin partida asignada». Podés editarlas individualmente o usar **Asignar tareas sin partida** desde Plan Bank: elegí un juego y una partida del mismo juego; la app muestra la cantidad de tareas afectadas y pide confirmación. Solo modifica la partida de las tareas que todavía no tenían una, incluidas las completadas. No cambia cantidad capturada, En HOME, OT, vínculo con la Dex ni origen del Excel. Si un juego todavía no tiene una partida disponible, creala en Juegos y partidas. No se puede eliminar una partida con tareas asignadas: primero reasignalas o desvinculalas.

En las Pokédex aparece «Solo mostrar Pokémon obtenibles en mis juegos» como opción deshabilitada. Aún faltan datos verificados de disponibilidad por juego, especie y forma; activar un juego no determina por sí solo si un objetivo es obtenible con tu OT.

## Shiny Dex y Living Dex

Cada objetivo registra una cantidad deseada y cuántos ejemplares están **En HOME**. Se pueden editar los objetivos y marcar uno de un solo ejemplar desde la lista. La marca **EVO** indica una evolución pendiente: no cuenta como En HOME y se retira al completar el objetivo.

**NOT / OT ajeno** es una marca independiente; no indica posesión. «¿Se puede obtener con mi OT?» tiene los estados **Sin verificar**, **Sí** y **No**, y por ahora se establece manualmente. Un candado shiny tampoco cambia el progreso por sí solo.

## Tareas Bank y progreso de la Pokédex

**Plan Bank** es una lista editable de tareas. Cada tarea registra requeridos, capturados y transferidos a HOME, con la relación `0 ≤ En HOME ≤ capturados ≤ requeridos`. Podés filtrar por juego, partida y estado. Si elegís un juego, el selector de partidas muestra las de ese juego y conserva la opción **Sin partida asignada**. Cambiar de juego limpia el filtro de partida.

Una tarea puede quedar **Solo Bank** o vincularse explícitamente a un objetivo existente de Shiny o Living Dex. El vínculo por sí solo no suma progreso. Una transferencia declarada **En HOME** en Bank se acredita en la Pokédex cuando la tarea está vinculada y el OT de la tarea es:

- **Propio**; o
- **Ajeno**, si el objetivo está marcado explícitamente «No obtenible con mi OT».

Con OT **Sin indicar**, las transferencias no se acreditan; tampoco cuentan los ejemplares solo capturados. La Pokédex combina el progreso marcado manualmente y las transferencias elegibles de Bank, sin superar la cantidad objetivo. Corregir, desvincular o borrar una tarea recalcula ese aporte. Si querés bajar el progreso de la Pokédex por debajo de un aporte activo, corregí primero la tarea Bank.

Las tareas antiguas no se acreditan retroactivamente al actualizar la aplicación. La conciliación usa cantidades declaradas por el usuario: no verifica la identidad de cada Pokémon ni consulta partidas o HOME.

## Cacerías

**Cría con DVs (Gold, Silver y Crystal)**. Contá un intento por huevo. Elegí el progenitor con Defensa 10 y Especial 2 o 10, aunque no sea shiny. Con Ditto los DVs siempre vienen de Ditto (1/64 si cumple esos requisitos). Sin Ditto, elegí la proporción de hembras de la especie que nace. La cría hereda del progenitor de sexo opuesto. En una especie 50/50 la probabilidad es 1/128. En una especie con 12,5 % de hembras, solo la madre puede transmitir los DVs que dan un shiny. La app no verifica la compatibilidad de los padres ni la proporción de cada especie.

**Poké Radar (Diamond, Pearl y Platinum)**. Sumá un intento por encuentro de la cadena hasta 40. Cada encuentro incluye los parches que aparecen al terminar. Al llegar a 40 el contador pasa a mostrar los usos adicionales del radar desde cero. Sumá uno por cada recarga usada, sin contar cada parche por separado. Si se corta la cadena, elegí **Reiniciar cadena**. Se conserva el historial. Al editar intentos usá el total de encuentros y usos de esa partida, incluidas cadenas anteriores.

La estimación cuenta los parches brillantes de los cuatro anillos sin bonus de captura. Puede variar si aparecen menos parches o capturás al Pokémon. No incluye shinies aleatorios en hierba normal.

Si creaste una cacería por error, abrí su tarjeta y elegí **Eliminar cacería**. Al confirmar, se eliminan los intentos, las cadenas y las phases de toda la cacería. Las partidas y sus demás cacerías se conservan.

En **Configuración → Tecla para sumar un intento**, hacé clic en la tecla actual y pulsá la que prefieras. Se guarda en ese navegador. Con varias cacerías activas abiertas, elegí **Usar teclado** en la tarjeta correspondiente. Cada pulsación suma una vez a la partida seleccionada mientras estés en Cacerías.

En **SOS Hunt**, sumá uno por cada aliado que aparece. El encuentro inicial y las llamadas sin respuesta quedan fuera del contador. Las tiradas por aliado pasan de 1 a 5, 9 y 13 en los aliados 11, 21 y 31. El Shiny Charm añade dos tiradas. En Sun y Moon el bonus vuelve al inicio cada 256 aliados y en las versiones Ultra se mantiene. La probabilidad incluye cualquier especie que responda. Al terminar el combate, usá **Reiniciar cadena** para empezar otra en esa partida y conservar el acumulado. [Reglas de SOS](https://bulbapedia.bulbagarden.net/wiki/SOS_Battle)

Podés elegir una partida al crear la cacería o usar **Vincular partida** más adelante. Si una cacería importada carece de juego, la primera partida lo define. Cada partida del mismo juego tiene su contador. Elegí la partida y pulsá **+** o **−** una vez por intento, o mantené el botón apretado para repetir.

Usá **Registrar phase** cuando aparezca un shiny secundario. Podés indicar **qué Pokémon shiny apareció** y agregar una **nota independiente**, ambos opcionales. No se interpreta automáticamente una nota antigua como especie. **Historial de phases** muestra el intento global, la especie si se indicó, la nota y la fecha de registro cuando se conoce. **Phase actual** acumula la probabilidad del objetivo desde la última phase con intento conocido. La probabilidad global abarca toda la cacería. Si faltan datos para repartir los intentos entre partidas con distintas probabilidades, verás «Sin datos suficientes».

Los intentos anteriores aparecen en **Sin partida asignada**. Al vincular una partida podés asignarle esos intentos con su probabilidad histórica o empezar en cero y conservarlos aparte. En Dynamax Adventures, una partida nueva que empieza en cero toma la probabilidad según su Shiny Charm. Cada aventura terminada cuenta como un intento.

## Importación y respaldos

En **Configuración** se importan por separado los archivos XLSX de Shiny y Living, siempre con vista previa y confirmación. En las filas incluidas, el Excel prevalece para HOME y EVO: `0` marca un ejemplar En HOME; `1` y `EVO` dejan cero. `NOT` marca OT ajeno, sin afirmar posesión. Los objetivos ausentes no se modifican. Cada fila reconocida con estado `0`, `1` o `EVO` reemplaza los aportes Bank anteriores, incluso cuando su cantidad visible ya coincide. La vista previa muestra cuántos aportes Bank absorbe el Excel. Una nota editada después no los vuelve a sumar; para registrar otra transferencia, aumentá el contador «En HOME» de la tarea.

La exportación JSON guarda el progreso, y **restaurar reemplaza los datos actuales**. Guardá una copia fuera del repositorio antes de restaurar o actualizar. Los respaldos anteriores se aceptan sin inventar partidas ni transferencias nuevas.

## Imágenes

Los sprites se cargan cuando se necesitan y quedan en caché local. Una forma o variante sin imagen exacta muestra un marcador; no se sustituye deliberadamente por otra forma o color. «Sin comprobar» indica que aún quedan fuentes por consultar, no que el sprite no exista. Si vas a revisar la caché o sus fuentes, consultá la [guía técnica de auditoría](SPRITES.md).

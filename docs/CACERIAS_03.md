# Cacerías v0.3 — Propuesta de modelo y migración

Este diseño acompaña al [roadmap](ROADMAP.md). La primera implementación debería poder abrir una copia de la base v0.2 y mostrar el mismo historial antes de registrar intentos nuevos.

## Modelo propuesto

| Entidad | Datos principales | Regla |
| --- | --- | --- |
| Cacería · `hunts` | ID, objetivo y forma opcional, juego, método, estado, objetivo obtenido, origen y fecha de creación | Un solo juego y método. Otra combinación crea otra cacería. Se permiten búsquedas repetidas del mismo objetivo. |
| Instancia · `hunt_instances` | ID, cacería, partida opcional, estado de actividad, intentos iniciales, probabilidad y segundos por intento históricos, cantidad de fases sin intento | Una por partida dentro de la cacería y, como máximo, una sin asignar. La partida debe pertenecer al juego. |
| Sesión · `hunt_sessions` | ID, instancia, fecha, intentos efectivos, duración manual opcional, probabilidad aplicada y Shiny Charm al registrar | Cada sesión corresponde a una sola configuración. Si cambia la probabilidad, los intentos siguientes van en otra sesión. |
| Fase · `hunt_phases` | ID, instancia, intento acumulado en esa instancia, especie opcional, nota, fecha y sesión opcionales | La sesión y la fase deben pertenecer a la misma instancia. Una fase registra un shiny secundario y conserva el total de intentos. |

El catálogo de juegos y las partidas se reutilizan de v0.2. Para las altas nuevas el juego es obligatorio. El juego pendiente de confirmar se reserva para datos heredados. Se conserva el texto original de juego y método cuando haga falta para reconocer registros antiguos.

Cada contador indica a qué instancia se aplica. Sumar un intento desde la interfaz y guardar la duración de esa misma sesión deben actualizar la misma fila. El total de la instancia se calcula sumando los intentos iniciales y los de sus sesiones. El total de la cacería suma sus instancias. Las correcciones que dejen fases posteriores al total requieren revisar esas fases antes de guardar.

## Cómo se conserva el historial

En v0.2, [SQLite](../app/storage/schema.py) guarda un total por cacería. El [importador histórico](../app/imports/legacy.py) lee las hojas `Resets` y `DynaAdv.` sin indicar juego ni partida. La fecha de creación puede corresponder a la importación. El tiempo por intento es una estimación.

1. **Antes de actualizar**, respaldar la base y exportar el JSON v1. Obtener por ID los intentos, estado, indicador de objetivo obtenido, probabilidad, tiempo estimado y fases para comparar al finalizar.
2. **Crear una instancia inicial por cacería** en una transacción. Mantener el ID de la cacería y sus metadatos. Copiar el total a los intentos iniciales una sola vez. Dejar la partida vacía y conservar el estado actual. Los intentos iniciales quedan fuera de las sesiones fechadas.
3. **Resolver juego y método.** Vincular juegos con coincidencia inequívoca del catálogo. Mostrar los demás como «Juego por confirmar». Reconocer Dynamax Adventures y validar su compatibilidad al elegir juego. Para Resets y otros métodos usar Personalizado conservando la etiqueta y el valor originales. Mantener la probabilidad histórica de DA, que el importador pudo estimar a partir del acumulado o completar por defecto. Una probabilidad ausente o inválida para el cálculo queda pendiente de revisión.
4. **Trasladar las fases** a la instancia inicial manteniendo ID, intento y nota. Conservar por separado el número de fases sin intento conocido. Dejar vacías las especies, fechas y sesiones desconocidas. Señalar inconsistencias históricas para revisión y conservar los valores originales.
5. **Validar antes de confirmar.** Comparar por ID el estado, los intentos, las fases y los parámetros históricos con el respaldo. Ante un error, revertir la transacción. Registrar la versión de migración en la misma transacción para que un reinicio no vuelva a copiar intentos. Dejar de escribir los antiguos totales agregados y calcularlos desde las instancias.
6. **Asignar más adelante.** Al confirmar juego y partida, vincular la instancia existente. Si se empieza a contar en otra partida, crear una instancia en cero. Cuando se desconoce el reparto histórico, mantener el acumulado sin asignar y sumar solo los intentos nuevos a cada partida. Conservar separadas las cacerías antiguas aunque coincidan sus nombres.

### Ejemplo de una cacería de DA importada

Una fila de Lugia tiene 120 intentos y cuatro fases, dos registradas en los intentos 35 y 90. Al actualizar se ve una cacería con 120 intentos, esas dos fases y otras dos sin intento conocido. La duración observada queda sin datos. Si el usuario confirma que los 120 intentos corresponden a la partida A, puede asignárselos. Si luego registra 80 aventuras terminadas en la partida B del mismo juego, la cacería muestra **200 intentos y cuatro fases**. Una aventura fallida queda fuera del contador.

## Estadísticas y compatibilidad

- Calcular el ritmo observado solo con sesiones que tengan duración e intentos registrados. Mostrar la cobertura del tiempo medido. Una duración desconocida no equivale a cero minutos.
- Para intentos independientes, combinar los grupos de probabilidad constante con `1 − ∏(1 − pᵢ)ⁿⁱ`. Cada grupo conserva su probabilidad por intento y su cantidad. Cambiar el Charm de una partida afecta a las sesiones futuras. Si falta una tasa, indicar qué parte del historial permite calcular la probabilidad y evitar presentar el resultado parcial como global.
- Proponer JSON v2 para incluir instancias y sesiones. Adaptar la [restauración](../app/backups/json_backup.py) y la validación de la [API](../app/backups/routes.py) para aceptar v1 y v2. Convertir v1 con las mismas reglas que SQLite, restaurar v2 directamente y conservar las huellas de importación de Excel.
- Probar con datos sintéticos de ambas hojas, cacerías manuales activas, pausadas y completadas, juegos vacíos, nombres repetidos, fases sin intento y partidas con distinto Charm. Verificar que actualizar dos veces, restaurar un respaldo o volver a importar el mismo Excel conserva el historial sin duplicados. Comparar también Bank y ambas Dex antes y después.

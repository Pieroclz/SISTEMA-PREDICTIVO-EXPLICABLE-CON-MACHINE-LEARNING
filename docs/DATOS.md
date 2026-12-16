# Formato de datos para entrenamiento local

El código `app/data.py` espera la estructura del padrón histórico de la investigación. No se adjunta el padrón ni se deben incorporar datos de pacientes a Git.

| Elemento | Formato esperado |
| --- | --- |
| Hojas | `2025` y/o `2026` |
| Fila 16, columnas AB:AM (28 a 39) | Encabezados de enero a diciembre; las fechas deben corresponder al año y mes de la hoja |
| Filas 17 en adelante, columna B | Identificador usado para agrupar controles de un mismo paciente |
| Columna N | Fecha de nacimiento |
| Columna Q | Sexo registrado `F` o `M` |
| Columna Z | Marca HTA (`X`, `I10X` o `I10`) |
| Columnas AB:AM | Una medición mensual en texto `PAS/PAD`, por ejemplo `135/85` |

El código agrupa localmente los identificadores, descarta mediciones inválidas y conflictos en el mismo mes, calcula edad y características históricas, y define la etiqueta a partir del siguiente control registrado. Se excluyen hojas cuyos encabezados no corresponden al año. Los días de las fechas mensuales son referencias, no fechas clínicas verificadas.

Para probar el frontend sin datos reales, una vez preparado un modelo local, se puede utilizar `ejemplo_prediccion.json` o el botón de ejemplo ficticio. Las pruebas automatizadas incluidas no requieren el padrón ni el modelo original.

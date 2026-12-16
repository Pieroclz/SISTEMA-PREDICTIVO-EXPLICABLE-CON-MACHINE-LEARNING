# Protocolo de validación — CardioControl HTA 6.2

Documento metodológico sin resultados derivados de registros sanitarios.

| Indicador | Evaluación prevista |
|---|---|
| I1 | Sensibilidad del modelo, con meta de validación interna de 70 % |
| I2 | AUC-ROC y comparación con la línea base; bootstrap por paciente |
| I3 | Usabilidad mediante SUS, referencia 68 |
| I4 | Sensibilidad del personal, comparación pre/post |
| I5 | Valor predictivo positivo del personal, comparación pre/post |
| I6 | Tiempo de identificación, comparación pre/post |

La unidad de agrupación para entrenamiento y prueba es el paciente. La verdad de referencia procede de la siguiente medición registrada; las características no utilizan información posterior al control actual. Las métricas del modelo y la evaluación humana son elementos distintos. No se afirma eficacia clínica ni cumplimiento de hipótesis sin evidencia independiente.

## Protocolo de trabajo de campo pendiente

1. Obtener autorización institucional, aprobación ética y definir la población censal de profesionales. Confirmar el instrumento SUS en español validado, la estrategia de análisis (incluida multiplicidad) y el criterio de equivalencia de los juegos A/B.
2. Preparar casos anonimizados, con verdad de referencia verificada del siguiente control; evitar que el participante vea dicha etiqueta o casos repetidos que puedan inducir aprendizaje. Registrar preprueba sin sistema mediante un evaluador y cronómetro. El formulario administrativo no sustituye una evaluación ciega: la verdad debe mantenerse separada del participante.
3. Realizar la intervención con CardioControl en condiciones homogéneas, sin uso asistencial. Registrar posprueba con juego B equivalente, código del mismo profesional y tiempo por paciente. Aplicar SUS después de la intervención.
4. Exportar el JSON desde Investigación. Revisar duplicados, denominadores nulos, casos incompletos, equivalencia de A/B y supuestos de las pruebas. Los resúmenes globales son descriptivos; Wilcoxon compara las métricas de cada profesional con ambas fases. No se reemplazan denominadores nulos por cero; se informa cuántos participantes se excluyen por indicador. La aplicación implementa Wilcoxon como opción exploratoria; verificar sus supuestos (incluida simetría de diferencias) y decidir el método definitivo con el asesor. Si el objetivo SUS es estrictamente una media, la t de una muestra puede ser más adecuada si se justifican sus supuestos. Los p no están ajustados por multiplicidad.
5. Evaluar el modelo congelado con un conjunto independiente autorizado, documentar sensibilidad, AUC, especificidad y calibración, e informar intervalos por paciente. No ajustar umbrales usando la nueva prueba. No declarar demostradas las hipótesis si la evidencia no las sostiene.


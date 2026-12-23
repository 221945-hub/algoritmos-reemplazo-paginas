# PASO 11: Informe actualizado en Word

> **Estado:** ✅ Completado. **Salida:** `Informe_UNSAAC_Reemplazo_de_Paginas_v2.docx` y `.pdf` (65 páginas).
>
> **Archivos:** `scripts/generar_informe_4.py` (formato), `scripts/contenido_informe_4.py` (correcciones), `informe/texto_base_v2.txt` (texto del PDF base) e `informe/figuras/`.

## Objetivo

Pasar a Word editable el informe de 62 páginas del 18 de noviembre, que solo existía en PDF, y ponerlo al día con el [Paso 10](PASO_10_decisiones_paso_a_paso.md).

## Qué cambió en el contenido

| Parte | Cambio |
|---|---|
| Introducción | Empieza por el problema: los fallos repetidos prolongan la ejecución. |
| Tablas 3 a 27 | Operaciones **L/E** en vez de R/W, para no confundirlas con el bit R. |
| Working Set y WSClock | Cuándo se actualiza el TUU y cuándo decide la regla de respaldo. |
| Aleatorio | Promedio, mínimo y máximo con las semillas 1 a 10 000. |
| A.1 | Comandos reales de compilación y ejecución. |
| A.3 | Tabla 29: efecto del umbral τ en WSClock. |
| A.4 | 68 comprobaciones, incluida la de eventos. |
| A.5 | Figuras 18 a 21 con el simulador web actual. |
| A.6 y A.7 | Conclusiones antes del código; código actual de los 12 módulos. |
| Figuras 5 y 15 | Redibujadas sin textos encimados. |

## Efecto de τ en WSClock (3 marcos, cadena oficial)

| τ | Fallos | Aciertos | Escrituras |
|---|---|---|---|
| 1 | 22 | 8 | 7 |
| 2 | 20 | 10 | 6 |
| 3 | 18 | 12 | 4 |
| 4 (ensayo principal) | 19 | 11 | 4 |
| 5 a 10 | 18 | 12 | 3 |

## Cómo se regenera

```powershell
python scripts/generar_informe_4.py
powershell -ExecutionPolicy Bypass -File scripts/actualizar_indice.ps1 -Docx Informe_UNSAAC_Reemplazo_de_Paginas_v2.docx
```

## Comprobaciones

- Los 360 pasos de las trazas y los 12 cuadros horizontales coinciden con `resultados/trazas_3marcos.csv`.
- El texto se comparó palabra por palabra con el PDF base: solo difiere en los cambios previstos.
- Los 12 listados coinciden con `src/algoritmos/*.c`, salvo saltos de línea y espacios.
- Se revisaron visualmente las páginas exportadas desde Word.

## Pendiente del equipo

- El informe cita `Cronograma.xml`, que no está en el repositorio.
- Las citas y sus páginas no se cotejaron con los libros y artículos.

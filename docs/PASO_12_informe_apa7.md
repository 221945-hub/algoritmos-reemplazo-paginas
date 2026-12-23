# PASO 12: Informe en formato APA 7

> **Estado:** ✅ Completado. **Salida:** `Informe_UNSAAC_Reemplazo_de_Paginas_APA7.docx` y `.pdf` (66 páginas).
>
> **Archivos:** `scripts/generar_informe_4.py` (formato), `scripts/contenido_informe_4.py` (contenido) y `scripts/textos_apa.py` (fuente, motivo y explicación de cada algoritmo).

## Formato

| Elemento | Cómo queda |
|---|---|
| Página | Carta, márgenes de 2,54 cm, número arriba a la derecha desde la portada |
| Texto | Times New Roman 12, alineado a la izquierda, sangría de 1,27 cm |
| Títulos | Niveles de APA; el nivel 4 va en la misma línea del párrafo |
| Tablas | Número en negrita, título en cursiva, sin líneas verticales, nota debajo |
| Figuras | Número y título arriba, nota debajo |
| Capítulo III | Resultados y discusión: comparación, discusión, validación y conclusiones (antes en el Anexo A) |
| Numeración | Tablas 1 a 30, Figuras 1 a 17 y A1 a A4 |
| Anexos | A (estructura y visualización del simulador) y B (código fuente) |
| Referencias | Orden alfabético y sangría francesa |

Excepciones: interlineado sencillo (lo pidió el equipo), carátula con el escudo de la UNSAAC y títulos numerados.

## Contenido

- **Tabla 4:** criterio, fuente original, libro y motivo de elección de los doce algoritmos.
- **Cada algoritmo:** fuente y motivo, fundamento, procedimiento, lectura de las tablas y la figura, y resultado.
- **Trazas:** una columna por variable (bits R y M por marco, TUU, manecilla, registro, cola). La raya indica marco vacío o dato que no aplica.
- Toda tabla y figura se menciona en el texto antes de aparecer.

## Por revisar por el equipo

- Confirmar los motivos de elección.
- Cotejar con los libros las páginas citadas de Silberschatz, Tanenbaum y Bos, y Carretero.

## Cómo se regenera

```powershell
python scripts/generar_informe_4.py
powershell -ExecutionPolicy Bypass -File scripts/actualizar_indice.ps1 -Docx Informe_UNSAAC_Reemplazo_de_Paginas_APA7.docx
```

La versión anterior (`_v2`) se regenera desde el tag `paso-11`.

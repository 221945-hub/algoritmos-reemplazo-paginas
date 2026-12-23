# Algoritmos de Reemplazo de Páginas: Proyecto de Sistemas Operativos

**Universidad Nacional de San Antonio Abad del Cusco**
Escuela Profesional de Ingeniería Informática y de Sistemas
Curso: Sistemas Operativos | Docente: Ing. Emilio Palomino Olivera | Semestre 2026-II

Simulación en C (Linux/POSIX) de **12 algoritmos de reemplazo de páginas** con **3 marcos** y una cadena fija de **30 referencias**.

## Bitácora de avance

| Paso | Descripción | Estado | Documento |
|---|---|---|---|
| 1 | Fijar los parámetros del experimento | ✅ | [docs/PASO_01_parametros.md](docs/PASO_01_parametros.md) |
| 2 | Preparar el entorno Linux (WSL, gcc, make) | ✅ | [docs/PASO_02_entorno.md](docs/PASO_02_entorno.md) |
| 3 | Estructura modular del código en C | ✅ | [docs/PASO_03_estructura.md](docs/PASO_03_estructura.md) |
| 4 | Implementar los 12 algoritmos | ✅ | [docs/PASO_04_algoritmos.md](docs/PASO_04_algoritmos.md) |
| 5 | Validar resultados | ✅ | [docs/PASO_05_validacion.md](docs/PASO_05_validacion.md) |
| 6 | Generar trazas, CSV y gráficas | ✅ | [docs/PASO_06_resultados.md](docs/PASO_06_resultados.md) |
| 7 | Simulador web interactivo (C → WebAssembly) | ✅ | [docs/PASO_07_simulador_web.md](docs/PASO_07_simulador_web.md) |
| 8 | Informe en Word | ✅ | [docs/PASO_08_informe.md](docs/PASO_08_informe.md) |
| 9 | Integración final y entrega | ✅ | [docs/PASO_09_integracion.md](docs/PASO_09_integracion.md) |
| 10 | Decisiones de reemplazo paso a paso (`paso-10`) | ✅ | [docs/PASO_10_decisiones_paso_a_paso.md](docs/PASO_10_decisiones_paso_a_paso.md) |
| 11 | Informe actualizado en Word (`paso-11`) | ✅ | [docs/PASO_11_informe_word.md](docs/PASO_11_informe_word.md) |
| 12 | Informe en formato APA 7 (`paso-12`) | ✅ | [docs/PASO_12_informe_apa7.md](docs/PASO_12_informe_apa7.md) |

## Estructura del repositorio

```
├── docs/        Documentación de cada paso (+ evidencias/)
├── src/         Código fuente en C (+ Makefile)
├── tests/       Validación: referencia.py y validar.py
├── scripts/     generar_resultados.sh, graficas.py, generar_informe.py y empaquetar_entrega.py
├── resultados/  Trazas (.txt) y métricas (.csv) generadas por el simulador
├── graficas/    Gráficas comparativas (PNG y SVG)
├── web/         Simulador web: motor C compilado a WebAssembly + interfaz
└── informe/     Informe final en Word (.docx) y PDF
```

## Compilar (Linux / WSL)

```bash
cd src
make                  # compila todo en ../build/
make run              # traza de los 12 algoritmos + tabla comparativa
../build/simulador -h # ver todas las opciones (-a, -r, -m, -c, -w, -o, -t, -l)
make test             # prueba de entorno y parámetros
make validar          # validación formal: 68 pruebas (requiere python3)
make resultados       # regenera resultados/ (trazas y CSV)
make web              # compila el motor C a WebAssembly (requiere Emscripten)
make web-servir       # simulador web en http://localhost:8000
make clean
```

Desde la raíz: `python scripts/graficas.py` (gráficas, requiere matplotlib) y `python scripts/empaquetar_entrega.py` (ZIP de entrega en `entrega/`).

## Ejecutar un algoritmo

```bash
../build/simulador -a N    # N = 1..12; ver la tabla de integrantes
```

## Informe

**Versión vigente, en APA 7 (66 páginas):** [Informe_UNSAAC_Reemplazo_de_Paginas_APA7.docx](Informe_UNSAAC_Reemplazo_de_Paginas_APA7.docx) (+ PDF). Se regenera con `python scripts/generar_informe_4.py` y `scripts/actualizar_indice.ps1`.

**Versión anterior (65 páginas):** [Informe_UNSAAC_Reemplazo_de_Paginas_v2.docx](Informe_UNSAAC_Reemplazo_de_Paginas_v2.docx) (+ PDF), del tag `paso-11`.

**Versión breve:** [informe/Informe_Proyecto_SO_Reemplazo_de_Paginas.docx](informe/Informe_Proyecto_SO_Reemplazo_de_Paginas.docx) (28 páginas, centrado en el código de los 12 algoritmos; también en PDF). Se regenera con `python scripts/generar_informe.py`.

**Versión extensa (75 páginas):** [Informe_Proyecto_SO_Reemplazo_de_Paginas2.0.docx](Informe_Proyecto_SO_Reemplazo_de_Paginas2.0.docx) (+ PDF), con traza detallada, cómo elige cada algoritmo el marco que se vacía, figuras, validación y anexo de código. Se regenera con `python scripts/generar_informe_extenso.py`.

## Simulador web

![Simulador web](docs/img/web_paso_a_paso.png)

## Resultado principal (3 marcos, 30 referencias)

![Fallos por algoritmo](graficas/g1_fallos_por_algoritmo.png)

## Integrantes

| N.º | Integrante | Algoritmos |
|---|---|---|
| 1 | Angel Ismael Alvarez Catunta (221945) | 5 NRU, 7 MFU |
| 2 | Haider Alex Carpio Hermoza | 4 Reloj, 11 WSClock |
| 3 | Jhamil Jhonatan Huahualuque Vargas | 2 Óptimo, 3 LRU, 12 Aleatorio |
| 4 | Marcus Geuseppe Meza Zamalloa | 8 Reloj Mejorado, 9 Aging |
| 5 | Elvis Raúl Suca Hancco | 1 FIFO, 6 LFU, 10 Working Set |

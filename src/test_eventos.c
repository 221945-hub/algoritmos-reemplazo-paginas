/*
 * test_eventos.c - Reproduccion de las transiciones registradas por el motor.
 */
#include <stdint.h>
#include "algoritmos.h"

static Resultado resultado;
static int simulaciones;
static int pasos_revisados;

#define COMPROBAR(condicion) do {                                               \
    if (!(condicion)) {                                                          \
        fprintf(stderr, "Cadena %d, %s, %d marcos, T%d, evento %d: %s\n",         \
                cadena, resultado.nombre, cfg->marcos, i + 1, j, #condicion);      \
        return 0;                                                               \
    }                                                                           \
} while (0)

static int reproducir(const Config *cfg, const Algoritmo *algo, int cadena)
{
    int paginas[MAX_MARCOS], bit_r[MAX_MARCOS], bit_m[MAX_MARCOS];
    int tiempo[MAX_MARCOS], registro[MAX_MARCOS], frecuencia[MAX_MARCOS];
    int llegada[MAX_MARCOS];
    int id = algo->id;
    int usa_r = id == 4 || id == 5 || id == 8 || id == 9 || id == 10 || id == 11;
    int usa_tiempo = id == 3 || id == 10 || id == 11;
    int usa_frec = id == 6 || id == 7;
    int usa_llegada = id == 1 || id == 5 || usa_frec;
    int usa_puntero = id == 1 || id == 4 || id == 8 || id == 11;
    int puntero = usa_puntero ? 0 : -1;
    int escrituras = 0;
    int i, j = -1;

    marcos_vaciar(paginas, cfg->marcos);
    marcos_vaciar(bit_r, cfg->marcos);
    marcos_vaciar(bit_m, cfg->marcos);
    marcos_vaciar(tiempo, cfg->marcos);
    marcos_vaciar(registro, cfg->marcos);
    marcos_vaciar(frecuencia, cfg->marcos);
    marcos_vaciar(llegada, cfg->marcos);
    algo->simular(cfg, &resultado);
    simulaciones++;

    for (i = 0; i < cfg->n; i++) {
        const Paso *p = &resultado.pasos[i];
        int aciertos = 0, cargas = 0, victimas = 0, libres = 0, salidas = 0;
        unsigned tics = 0;
        j = -1;
        COMPROBAR(!p->desborde_eventos);
        COMPROBAR(p->num_eventos > 0 && p->num_eventos <= MAX_EVENTOS);

        for (j = 0; j < p->num_eventos; j++) {
            const Evento *e = &p->eventos[j];
            int k = e->marco;
            COMPROBAR(e->tipo >= EV_ACIERTO && e->tipo <= EV_VUELTA_SIN_VICTIMA);
            COMPROBAR(e->tipo == EV_VICTIMA || e->empate == -1);
            COMPROBAR(k >= -1 && k < cfg->marcos);
            if (e->ptr_antes != -1) {
                COMPROBAR(usa_puntero && e->ptr_antes == puntero);
                COMPROBAR(e->ptr_despues >= 0 && e->ptr_despues < cfg->marcos);
                puntero = e->ptr_despues;
            } else {
                COMPROBAR(e->ptr_despues == -1);
            }
            if (k == -1) {
                COMPROBAR(e->tipo == EV_PASADA || e->tipo == EV_VUELTA_SIN_VICTIMA);
                COMPROBAR(e->r_antes == -1 && e->r_despues == -1 &&
                          e->m_antes == -1 && e->m_despues == -1 &&
                          e->t_antes == -1 && e->t_despues == -1);
                continue;
            }

            COMPROBAR(e->r_antes == -1 || e->r_antes == bit_r[k]);
            COMPROBAR(e->m_antes == -1 || e->m_antes == bit_m[k]);
            COMPROBAR(e->t_antes == -1 || e->t_antes == tiempo[k]);
            if (e->tipo != EV_CARGA && e->pagina != -1)
                COMPROBAR(e->pagina == paginas[k]);

            switch (e->tipo) {
            case EV_ACIERTO:
                aciertos++;
                COMPROBAR(p->marco_cargado == -1 && e->pagina == p->pagina);
                COMPROBAR(e->m_despues == (bit_m[k] | es_escritura(cfg, i)));
                if (usa_frec) {
                    frecuencia[k]++;
                    COMPROBAR(e->valor == frecuencia[k]);
                }
                break;
            case EV_MARCO_LIBRE:
                libres++;
                COMPROBAR(paginas[k] == MARCO_VACIO && k == p->marco_cargado);
                COMPROBAR(j + 1 < p->num_eventos && p->eventos[j + 1].tipo == EV_CARGA);
                break;
            case EV_VICTIMA:
                victimas++;
                COMPROBAR(p->victima >= 0 && k == p->marco_cargado && e->pagina == p->victima);
                COMPROBAR(e->empate == 0 || e->empate == 1);
                COMPROBAR(j + 1 < p->num_eventos);
                COMPROBAR(p->eventos[j + 1].tipo ==
                          (bit_m[k] ? EV_ESCRITURA_SALIDA : EV_CARGA));
                break;
            case EV_ESCRITURA_SALIDA:
                salidas++;
                COMPROBAR(k == p->marco_cargado && e->pagina == p->victima);
                COMPROBAR(j + 1 < p->num_eventos && p->eventos[j + 1].tipo == EV_CARGA);
                /* La transicion de M se verifica igual que en la escritura programada. */
                COMPROBAR(e->m_antes == 1 && e->m_despues == 0);
                escrituras++;
                break;
            case EV_ESCRITURA_PROGRAMADA:
                COMPROBAR(id == 11 && e->m_antes == 1 && e->m_despues == 0);
                escrituras++;
                break;
            case EV_CARGA:
                cargas++;
                COMPROBAR(k == p->marco_cargado && e->pagina == p->pagina);
                COMPROBAR(e->r_despues == (usa_r ? 1 : -1));
                COMPROBAR(e->m_despues == es_escritura(cfg, i));
                COMPROBAR(e->t_despues == (usa_tiempo ? i + 1 : -1));
                COMPROBAR(e->valor == (usa_frec ? 1 : -1));
                paginas[k] = e->pagina;
                bit_r[k] = e->r_despues;
                bit_m[k] = e->m_despues;
                tiempo[k] = e->t_despues;
                registro[k] = id == 9 ? 0 : -1;
                frecuencia[k] = e->valor;
                llegada[k] = usa_llegada ? i + 1 : -1;
                break;
            case EV_TIC_AGING:
                COMPROBAR(id == 9 && aciertos + cargas == 1);
                COMPROBAR((tics & (1u << k)) == 0);
                COMPROBAR(e->valor == registro[k] && e->r_antes >= 0 && e->r_despues == 0);
                COMPROBAR(e->limite == ((registro[k] >> 1) | (e->r_antes << (AGING_BITS - 1))));
                tics |= 1u << k;
                registro[k] = e->limite;
                break;
            default:
                break;
            }

            if (e->r_despues != -1)
                bit_r[k] = e->r_despues;
            if (e->m_despues != -1)
                bit_m[k] = e->m_despues;
            if (e->t_despues != -1)
                tiempo[k] = e->t_despues;
        }

        COMPROBAR(aciertos + cargas == 1 && cargas == (p->marco_cargado >= 0));
        COMPROBAR(victimas == (p->victima >= 0));
        COMPROBAR(libres + victimas == cargas && salidas <= victimas);
        COMPROBAR(puntero == p->puntero);
        COMPROBAR(escrituras == p->escrituras_acum);
        for (int k = 0; k < cfg->marcos; k++) {
            int ocupado = paginas[k] != MARCO_VACIO;
            int proximo = -1;
            if (id == 2 && ocupado) {
                proximo = 0;
                for (int t = i + 1; t < cfg->n; t++) {
                    if (cfg->refs[t] == paginas[k]) {
                        proximo = t + 1;
                        break;
                    }
                }
            }
            COMPROBAR(paginas[k] == p->marcos[k]);
            COMPROBAR(bit_r[k] == p->estado[ESTADO_R][k]);
            COMPROBAR(bit_m[k] == p->estado[ESTADO_M][k]);
            COMPROBAR(tiempo[k] == p->estado[ESTADO_TIEMPO][k]);
            COMPROBAR(registro[k] == p->estado[ESTADO_REGISTRO][k]);
            COMPROBAR(frecuencia[k] == p->estado[ESTADO_FRECUENCIA][k]);
            COMPROBAR(llegada[k] == p->estado[ESTADO_LLEGADA][k]);
            COMPROBAR(proximo == p->estado[ESTADO_PROXIMO][k]);
            COMPROBAR(((tics >> k) & 1u) == (unsigned)(id == 9 && ocupado));
            COMPROBAR((bit_r[k] != -1) == (usa_r && ocupado));
            COMPROBAR((tiempo[k] != -1) == (usa_tiempo && ocupado));
        }
        pasos_revisados++;
    }
    COMPROBAR(escrituras == resultado.escrituras_disco);
    return 1;
}

static int probar_cadena(const int refs[], const int escrituras[], int n, int cadena)
{
    int ok = 1;
    for (int m = 1; m <= MAX_MARCOS; m++) {
        Config cfg = {refs, escrituras, n, m};
        for (int a = 0; a < NUM_ALGORITMOS; a++)
            ok &= reproducir(&cfg, &ALGORITMOS[a], cadena);
    }
    return ok;
}

static int eventos_iguales(const Evento *a, const Evento *b)
{
    return a->tipo == b->tipo && a->marco == b->marco && a->pagina == b->pagina &&
           a->r_antes == b->r_antes && a->r_despues == b->r_despues &&
           a->m_antes == b->m_antes && a->m_despues == b->m_despues &&
           a->t_antes == b->t_antes && a->t_despues == b->t_despues &&
           a->valor == b->valor && a->limite == b->limite &&
           a->ptr_antes == b->ptr_antes && a->ptr_despues == b->ptr_despues &&
           a->empate == b->empate;
}

static int comprobar_lista(int t, const Evento esperados[], int n)
{
    const Paso *p = &resultado.pasos[t - 1];
    if (p->num_eventos != n) {
        fprintf(stderr, "WSClock T%d: %d eventos, se esperaban %d\n", t, p->num_eventos, n);
        return 0;
    }
    for (int j = 0; j < n; j++) {
        if (!eventos_iguales(&p->eventos[j], &esperados[j])) {
            fprintf(stderr, "WSClock T%d: difiere el evento %d (tipo %d, esperado %d)\n",
                    t, j, p->eventos[j].tipo, esperados[j].tipo);
            return 0;
        }
    }
    return 1;
}

static int probar_wsclock(void)
{
    const Config cfg = {REFS, ESCRITURA, NUM_REFS, 3};
    /* Columnas: tipo, marco, pagina, R/R', M/M', TUU/TUU', valor, limite,
     * puntero/puntero', empate. */
    const Evento t4[] = {
        {EV_SEGUNDA_OPORTUNIDAD, 0, 7, 1, 0, -1, -1, 1, 4, -1, -1, 0, 1, -1},
        {EV_SEGUNDA_OPORTUNIDAD, 1, 0, 1, 0, -1, -1, 2, 4, -1, -1, 1, 2, -1},
        {EV_SEGUNDA_OPORTUNIDAD, 2, 1, 1, 0, -1, -1, 3, 4, -1, -1, 2, 0, -1},
        {EV_VUELTA_SIN_VICTIMA, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1},
        {EV_VICTIMA, 0, 7, 0, 0, 0, 0, 4, 4, MOTIVO_RESPALDO_LIMPIA, -1, -1, -1, 0},
        {EV_CARGA, 0, 2, -1, 1, -1, 0, -1, 4, -1, -1, 0, 1, -1}
    };
    const Evento t27[] = {
        {EV_ESCRITURA_PROGRAMADA, 0, 3, -1, -1, 1, 0, -1, -1, 5, 4, 0, 1, -1},
        {EV_EN_VENTANA, 1, 0, -1, -1, -1, -1, -1, -1, 2, 4, 1, 2, -1},
        {EV_SEGUNDA_OPORTUNIDAD, 2, 4, 1, 0, -1, -1, 26, 27, -1, -1, 2, 0, -1},
        {EV_VUELTA_SIN_VICTIMA, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1},
        {EV_VICTIMA, 0, 3, 0, 0, 0, 0, 22, 22, MOTIVO_RESPALDO_LIMPIA, -1, -1, -1, 0},
        {EV_CARGA, 0, 2, -1, 1, -1, 0, -1, 27, -1, -1, 0, 1, -1}
    };

    simular_wsclock(&cfg, &resultado);
    int ok = comprobar_lista(4, t4, (int)(sizeof t4 / sizeof t4[0]));
    ok &= comprobar_lista(27, t27, (int)(sizeof t27 / sizeof t27[0]));
    return ok;
}

static int probar_desborde(void)
{
    Paso p = {0};
    Evento e = evento_nuevo(EV_VUELTA_SIN_VICTIMA, -1, -1);
    for (int j = 0; j < MAX_EVENTOS; j++)
        agregar_evento(&p, e);
    if (p.desborde_eventos || p.num_eventos != MAX_EVENTOS)
        return 0;
    agregar_evento(&p, evento_nuevo(EV_PASADA, -1, -1));
    return p.desborde_eventos && p.num_eventos == MAX_EVENTOS &&
           eventos_iguales(&p.eventos[MAX_EVENTOS - 1], &e);
}

static uint32_t siguiente(uint32_t *estado)
{
    *estado = 1664525u * *estado + 1013904223u;
    return *estado >> 8;
}

int main(void)
{
    const int belady[] = {1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5};
    uint32_t semilla = 2026u;
    int ok = probar_desborde();
    if (!ok)
        fprintf(stderr, "La prueba del limite de eventos fallo\n");
    ok &= probar_cadena(REFS, ESCRITURA, NUM_REFS, 0);
    ok &= probar_cadena(belady, NULL, (int)(sizeof belady / sizeof belady[0]), 1);

    for (int caso = 0; caso < 300; caso++) {
        int refs[MAX_REFS], escrituras[MAX_REFS];
        int n = 1 + (int)(siguiente(&semilla) % MAX_REFS);
        int paginas = 1 + (int)(siguiente(&semilla) % 16);
        for (int i = 0; i < n; i++) {
            refs[i] = (int)(siguiente(&semilla) % (uint32_t)paginas);
            escrituras[i] = (siguiente(&semilla) % 5) < 2;
        }
        ok &= probar_cadena(refs, escrituras, n, caso + 2);
    }
    ok &= probar_wsclock();
    printf("Eventos: %d simulaciones, %d pasos revisados, WSClock T4 y T27: %s\n",
           simulaciones, pasos_revisados, ok ? "OK" : "ERROR");
    return ok ? 0 : 1;
}

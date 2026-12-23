/*
 * wsclock.c - Algoritmo 11: WSClock (Working Set Clock)
 * Responsable: Integrante 2 (Haider Carpio)
 *
 * Idea (Carr y Hennessy 1981; Tanenbaum 3.4.9): combina Reloj y conjunto de
 * trabajo. Cada marco guarda R, M y TUU (tiempo del último uso).
 * Acierto: R = 1, TUU = t, M |= W.
 * Fallo con memoria llena, el puntero recorre como máximo una vuelta:
 *   - R = 1                    -> R = 0, TUU = t, avanza.
 *   - R = 0, edad > τ, M = 0   -> VÍCTIMA (vieja y limpia).
 *   - R = 0, edad > τ, M = 1   -> se programa su escritura a disco
 *                                 (M = 0, cuenta 1 escritura) y avanza.
 *   - R = 0, edad <= τ         -> está en el conjunto de trabajo, avanza.
 * Si la vuelta termina sin víctima: el primer marco (desde el puntero) con
 * R = 0 y M = 0; si no existe, el marco bajo el puntero.
 *
 * Variables auxiliares: bits R, M, TUU, puntero y escrituras programadas.
 */
#include "../algoritmos.h"

void simular_wsclock(const Config *cfg, Resultado *r)
{
    int marcos[MAX_MARCOS];
    int bit_r[MAX_MARCOS] = {0};
    int bit_m[MAX_MARCOS] = {0};
    int tuu[MAX_MARCOS];
    int puntero = 0;
    char br[AUX_LEN / 4], bm[AUX_LEN / 4], bt[AUX_LEN / 4];

    resultado_iniciar(r, "WSClock", cfg);
    marcos_vaciar(marcos, cfg->marcos);
    marcos_vaciar(tuu, cfg->marcos);

    for (int i = 0; i < cfg->n; i++) {
        int t = i + 1;
        int pagina = cfg->refs[i];
        int w = es_escritura(cfg, i);
        int idx = buscar_pagina(marcos, cfg->marcos, pagina);
        int marco, victima = -1, programadas = 0;
        int ptr_antes = -1;
        r->pasos[i].puntero = puntero;

        if (idx >= 0) {
            registrar_acierto(r, cfg, i, idx, bit_r[idx], 1, tuu[idx], t, -1);
            bit_r[idx] = 1;
            bit_m[idx] |= w;
            tuu[idx] = t;
            guardar_estado(r, i, marcos, ESTADO_R, bit_r, 0);
            guardar_estado(r, i, marcos, ESTADO_TIEMPO, tuu, 0);
            registrar_paso(r, cfg, i, marcos, -1, -1, "R=%s M=%s TUU=%s ptr=M%d",
                           fmt_arreglo(br, sizeof br, bit_r, cfg->marcos),
                           fmt_arreglo(bm, sizeof bm, bit_m, cfg->marcos),
                           fmt_arreglo(bt, sizeof bt, tuu, cfg->marcos), puntero + 1);
            continue;
        }

        marco = buscar_libre(marcos, cfg->marcos);
        if (marco < 0) {
            MotivoVictima codigo = MOTIVO_VIEJA_LIMPIA;
            int decisivo = -1;
            marco = -1;
            for (int k = 0; k < cfg->marcos && marco < 0; k++) {
                int c = puntero;
                int edad = t - tuu[c];
                Evento e;

                if (bit_r[c] == 1) {
                    e = evento_nuevo(EV_SEGUNDA_OPORTUNIDAD, c, marcos[c]);
                    e.r_antes = bit_r[c];
                    e.t_antes = tuu[c];
                    bit_r[c] = 0;
                    tuu[c] = t;
                    e.r_despues = bit_r[c];
                    e.t_despues = tuu[c];
                } else if (edad > WSCLOCK_TAU) {
                    if (bit_m[c] == 0) {
                        marco = c;                  /* vieja y limpia */
                        decisivo = edad;
                        break;
                    }
                    e = evento_nuevo(EV_ESCRITURA_PROGRAMADA, c, marcos[c]);
                    e.m_antes = r->sucio[c];
                    e.valor = edad;
                    e.limite = WSCLOCK_TAU;
                    bit_m[c] = 0;                   /* programar escritura */
                    marcar_escrito(r, c);
                    e.m_despues = r->sucio[c];
                    programadas++;
                } else {
                    e = evento_nuevo(EV_EN_VENTANA, c, marcos[c]);
                    e.valor = edad;
                    e.limite = WSCLOCK_TAU;
                }
                e.ptr_antes = puntero;
                puntero = (puntero + 1) % cfg->marcos;
                e.ptr_despues = puntero;
                agregar_evento(&r->pasos[i], e);
            }
            if (marco < 0) {
                agregar_evento(&r->pasos[i], evento_nuevo(EV_VUELTA_SIN_VICTIMA, -1, -1));
                codigo = MOTIVO_RESPALDO_LIMPIA;
                for (int k = 0; k < cfg->marcos && marco < 0; k++) {
                    int c = (puntero + k) % cfg->marcos;
                    if (bit_r[c] == 0 && bit_m[c] == 0)
                        marco = c;
                    else
                        agregar_evento(&r->pasos[i], evento_marco(r, EV_REVISADO, c, marcos[c], bit_r[c], -1));
                }
                if (marco < 0) {
                    marco = puntero;
                    codigo = MOTIVO_RESPALDO_PUNTERO;
                }
            }
            victima = marcos[marco];
            registrar_victima(&r->pasos[i], evento_marco(r, EV_VICTIMA, marco, marcos[marco], bit_r[marco], tuu[marco]),
                              codigo, decisivo, 0);
            ptr_antes = puntero;
            puntero = (marco + 1) % cfg->marcos;
        }
        registrar_carga(r, cfg, i, marco, victima, 1, t, -1, ptr_antes,
                        victima >= 0 ? puntero : -1);
        marcos[marco] = pagina;
        bit_r[marco] = 1;
        bit_m[marco] = w;
        tuu[marco] = t;
        guardar_estado(r, i, marcos, ESTADO_R, bit_r, 0);
        guardar_estado(r, i, marcos, ESTADO_TIEMPO, tuu, 0);

        if (programadas > 0)
            registrar_paso(r, cfg, i, marcos, marco, victima, "R=%s M=%s TUU=%s ptr=M%d escr.prog=%d",
                           fmt_arreglo(br, sizeof br, bit_r, cfg->marcos),
                           fmt_arreglo(bm, sizeof bm, bit_m, cfg->marcos),
                           fmt_arreglo(bt, sizeof bt, tuu, cfg->marcos), puntero + 1, programadas);
        else
            registrar_paso(r, cfg, i, marcos, marco, victima, "R=%s M=%s TUU=%s ptr=M%d",
                           fmt_arreglo(br, sizeof br, bit_r, cfg->marcos),
                           fmt_arreglo(bm, sizeof bm, bit_m, cfg->marcos),
                           fmt_arreglo(bt, sizeof bt, tuu, cfg->marcos), puntero + 1);
    }
}

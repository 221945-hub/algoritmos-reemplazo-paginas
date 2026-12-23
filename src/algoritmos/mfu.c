/*
 * mfu.c - Algoritmo 7: MFU (Most Frequently Used)
 * Responsable: Integrante 1 (Angel Alvarez)
 *
 * Idea: se expulsa la página con MAYOR contador de usos, bajo el
 * argumento de que una página muy usada "ya cumplió su función" y la de
 * contador bajo acaba de llegar y aún se usará. Mismo contador que LFU
 * (se reinicia a 1 al cargar). Empate: la que llegó primero (FIFO).
 *
 * Variables auxiliares: contador de frecuencia de cada marco.
 */
#include "../algoritmos.h"

void simular_mfu(const Config *cfg, Resultado *r)
{
    int marcos[MAX_MARCOS];
    int frec[MAX_MARCOS] = {0};
    int llegada[MAX_MARCOS] = {0};
    char buf[AUX_LEN];

    resultado_iniciar(r, "MFU", cfg);
    marcos_vaciar(marcos, cfg->marcos);

    for (int i = 0; i < cfg->n; i++) {
        int pagina = cfg->refs[i];
        int idx = buscar_pagina(marcos, cfg->marcos, pagina);
        int marco, victima = -1;

        if (idx >= 0) {
            frec[idx]++;
            registrar_acierto(r, cfg, i, idx, -1, -1, -1, -1, frec[idx]);
            guardar_estado(r, i, marcos, ESTADO_FRECUENCIA, frec, 0);
            guardar_estado(r, i, marcos, ESTADO_LLEGADA, llegada, 1);
            registrar_paso(r, cfg, i, marcos, -1, -1, "frec=%s",
                           fmt_arreglo(buf, sizeof buf, frec, cfg->marcos));
            continue;
        }

        marco = buscar_libre(marcos, cfg->marcos);
        if (marco < 0) {
            int empate = 0;
            marco = 0;
            registrar_criterio(&r->pasos[i], evento_marco(r, EV_COMPARA, 0, marcos[0], -1, -1), frec[0], llegada[0] + 1);
            for (int k = 1; k < cfg->marcos; k++) {
                registrar_criterio(&r->pasos[i], evento_marco(r, EV_COMPARA, k, marcos[k], -1, -1), frec[k], llegada[k] + 1);
                int misma_frecuencia = frec[k] == frec[marco];
                if (misma_frecuencia)
                    empate = 1;
                if (frec[k] > frec[marco] ||
                    (misma_frecuencia && llegada[k] < llegada[marco])) {
                    if (!misma_frecuencia)
                        empate = 0;
                    marco = k;
                }
            }
            victima = marcos[marco];
            registrar_victima(&r->pasos[i], evento_marco(r, EV_VICTIMA, marco, marcos[marco], -1, -1),
                              MOTIVO_MAYOR_FRECUENCIA, frec[marco], empate);
        }
        registrar_carga(r, cfg, i, marco, victima, -1, -1, 1, -1, -1);
        marcos[marco] = pagina;
        frec[marco] = 1;
        llegada[marco] = i;
        guardar_estado(r, i, marcos, ESTADO_FRECUENCIA, frec, 0);
        guardar_estado(r, i, marcos, ESTADO_LLEGADA, llegada, 1);
        registrar_paso(r, cfg, i, marcos, marco, victima, "frec=%s",
                       fmt_arreglo(buf, sizeof buf, frec, cfg->marcos));
    }
}

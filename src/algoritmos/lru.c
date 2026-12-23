/*
 * lru.c - Algoritmo 3: LRU (Least Recently Used)
 * Responsable: Integrante 3 (Jhamil Huahualuque)
 *
 * Idea: se expulsa la página que lleva MÁS TIEMPO sin usarse.
 * Implementación con "contador/marca de tiempo" (Silberschatz): cada marco
 * guarda el paso de su último uso; la víctima es la marca más pequeña.
 * Es un algoritmo de pila: no sufre la anomalía de Belády.
 *
 * Variables auxiliares: ult = paso (base 1) del último uso de cada marco.
 */
#include "../algoritmos.h"

void simular_lru(const Config *cfg, Resultado *r)
{
    int marcos[MAX_MARCOS];
    int ultimo[MAX_MARCOS];     /* paso del último uso, base 1 */
    char buf[AUX_LEN];

    resultado_iniciar(r, "LRU", cfg);
    marcos_vaciar(marcos, cfg->marcos);
    marcos_vaciar(ultimo, cfg->marcos);

    for (int i = 0; i < cfg->n; i++) {
        int pagina = cfg->refs[i];
        int idx = buscar_pagina(marcos, cfg->marcos, pagina);
        int marco, victima = -1;

        if (idx >= 0) {
            registrar_acierto(r, cfg, i, idx, -1, -1, ultimo[idx], i + 1, -1);
            ultimo[idx] = i + 1;
            guardar_estado(r, i, marcos, ESTADO_TIEMPO, ultimo, 0);
            registrar_paso(r, cfg, i, marcos, -1, -1, "ult=%s",
                           fmt_arreglo(buf, sizeof buf, ultimo, cfg->marcos));
            continue;
        }

        marco = buscar_libre(marcos, cfg->marcos);
        if (marco < 0) {
            int empate = 0;
            marco = 0;
            registrar_criterio(&r->pasos[i], evento_marco(r, EV_COMPARA, 0, marcos[0], -1, ultimo[0]), ultimo[0], -1);
            for (int k = 1; k < cfg->marcos; k++) {
                registrar_criterio(&r->pasos[i], evento_marco(r, EV_COMPARA, k, marcos[k], -1, ultimo[k]), ultimo[k], -1);
                if (ultimo[k] < ultimo[marco]) {
                    empate = 0;
                    marco = k;
                } else if (ultimo[k] == ultimo[marco]) {
                    empate = 1;
                }
            }
            victima = marcos[marco];
            registrar_victima(&r->pasos[i], evento_marco(r, EV_VICTIMA, marco, marcos[marco], -1, ultimo[marco]),
                              MOTIVO_MENOS_RECIENTE, ultimo[marco], empate);
        }
        registrar_carga(r, cfg, i, marco, victima, -1, i + 1, -1, -1, -1);
        marcos[marco] = pagina;
        ultimo[marco] = i + 1;
        guardar_estado(r, i, marcos, ESTADO_TIEMPO, ultimo, 0);
        registrar_paso(r, cfg, i, marcos, marco, victima, "ult=%s",
                       fmt_arreglo(buf, sizeof buf, ultimo, cfg->marcos));
    }
}

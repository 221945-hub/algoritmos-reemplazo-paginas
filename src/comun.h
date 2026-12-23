/*
 * comun.h - Tipos y utilidades compartidas por los 12 algoritmos (PASO 3)
 *
 * Cada algoritmo recibe una Config (cadena, patrón de escrituras, nº de marcos)
 * y llena un Resultado con la traza paso a paso. La impresión y las métricas
 * son comunes, así todos los algoritmos se muestran con el mismo formato.
 */
#ifndef COMUN_H
#define COMUN_H

#include <stdio.h>
#include "parametros.h"

#define MAX_MARCOS  8    /* permite probar con más marcos (Belády)      */
#define MAX_REFS    64   /* permite cadenas personalizadas más largas   */
#define AUX_LEN     96   /* texto de variables auxiliares por paso      */

#define MAX_EVENTOS 64

/* Los valores numericos se comparten con la interfaz web. */
typedef enum {
    EV_ACIERTO = 1, EV_MARCO_LIBRE, EV_LIMPIEZA_R, EV_PASADA,
    EV_SEGUNDA_OPORTUNIDAD, EV_EN_VENTANA, EV_ESCRITURA_PROGRAMADA,
    EV_REVISADO, EV_COMPARA, EV_REFRESCA_TUU, EV_AZAR, EV_VICTIMA,
    EV_ESCRITURA_SALIDA, EV_CARGA, EV_TIC_AGING, EV_VUELTA_SIN_VICTIMA
} TipoEvento;

typedef enum {
    MOTIVO_MAS_ANTIGUA = 1, MOTIVO_PROXIMO_LEJANO, MOTIVO_SIN_PROXIMO_USO,
    MOTIVO_MENOS_RECIENTE, MOTIVO_R_CERO, MOTIVO_CLASE_MENOR,
    MOTIVO_MENOR_FRECUENCIA, MOTIVO_MAYOR_FRECUENCIA, MOTIVO_PAR_00,
    MOTIVO_PAR_01, MOTIVO_MENOR_REGISTRO, MOTIVO_FUERA_VENTANA,
    MOTIVO_MAYOR_EDAD, MOTIVO_TODAS_R_UNO, MOTIVO_VIEJA_LIMPIA,
    MOTIVO_RESPALDO_LIMPIA, MOTIVO_RESPALDO_PUNTERO, MOTIVO_AZAR
} MotivoVictima;

typedef enum {
    CAMPO_TIPO, CAMPO_MARCO, CAMPO_PAGINA, CAMPO_R_ANTES, CAMPO_R_DESPUES,
    CAMPO_M_ANTES, CAMPO_M_DESPUES, CAMPO_T_ANTES, CAMPO_T_DESPUES,
    CAMPO_VALOR, CAMPO_LIMITE, CAMPO_PTR_ANTES, CAMPO_PTR_DESPUES, CAMPO_EMPATE
} CampoEvento;

typedef enum {
    ESTADO_R, ESTADO_M, ESTADO_TIEMPO, ESTADO_FRECUENCIA, ESTADO_LLEGADA,
    ESTADO_REGISTRO, ESTADO_PROXIMO, NUM_CAMPOS_ESTADO
} CampoEstado;

typedef enum {
    PARAM_WS_TAU, PARAM_WSCLOCK_TAU, PARAM_PERIODO_RELOJ, PARAM_AGING_BITS,
    PARAM_RANDOM_SEMILLA
} IdParametro;

typedef struct {
    int tipo, marco, pagina;
    int r_antes, r_despues, m_antes, m_despues, t_antes, t_despues;
    int valor, limite, ptr_antes, ptr_despues, empate;
} Evento;

/* Datos de entrada de una simulación */
typedef struct {
    const int *refs;       /* cadena de referencias                        */
    const int *escritura;  /* 1 = escritura, 0 = lectura (NULL = lecturas) */
    int n;                 /* cantidad de referencias                      */
    int marcos;            /* cantidad de marcos físicos                   */
} Config;

/* Estado registrado en cada paso de la traza */
typedef struct {
    int pagina;                 /* página referenciada                     */
    int es_escritura;           /* tipo de acceso                          */
    int marcos[MAX_MARCOS];     /* contenido de los marcos tras el paso    */
    int marco_cargado;          /* marco donde entró la página, -1 = hit   */
    int victima;                /* página expulsada, -1 si ninguna         */
    char aux[AUX_LEN];          /* variables auxiliares (puntero, bits...) */
    Evento eventos[MAX_EVENTOS];
    int num_eventos;
    int desborde_eventos;
    int estado[NUM_CAMPOS_ESTADO][MAX_MARCOS];
    int puntero;
    int escrituras_acum;
} Paso;

/* Resultado completo de un algoritmo */
typedef struct {
    const char *nombre;
    int implementado;           /* 0 = módulo pendiente                    */
    int n;
    int num_marcos;
    int fallos;
    int aciertos;
    int escrituras_disco;       /* páginas sucias escritas a disco         */
    int sucio[MAX_MARCOS];      /* uso interno: marco modificado (dirty)   */
    Paso pasos[MAX_REFS];
} Resultado;

/* Los campos sin datos se inicializan a -1. */
Evento evento_nuevo(TipoEvento tipo, int marco, int pagina);
Evento evento_marco(const Resultado *r, TipoEvento tipo, int marco, int pagina,
                    int bit_r, int tiempo);
void agregar_evento(Paso *p, Evento e);
void registrar_criterio(Paso *p, Evento e, int valor, int limite);
void registrar_victima(Paso *p, Evento e, MotivoVictima motivo, int limite, int empate);
void limpiar_referencias(Resultado *r, int i, const int marcos[], int bit_r[]);
void guardar_estado(Resultado *r, int i, const int marcos[], CampoEstado campo,
                    const int valores[], int offset);
void registrar_acierto(Resultado *r, const Config *cfg, int i, int marco,
                       int r_antes, int r_despues, int t_antes, int t_despues, int frec);
void registrar_carga(Resultado *r, const Config *cfg, int i, int marco, int victima,
                     int bit_r, int tiempo, int frec, int ptr_antes, int ptr_despues);

/* ---- Inicialización y registro ---- */
void resultado_iniciar(Resultado *r, const char *nombre, const Config *cfg);
void marcos_vaciar(int marcos[], int m);

/* Registra el paso i. marco_cargado = -1 indica acierto.
 * victima = página expulsada (-1 si se usó un marco libre o fue acierto).
 * Se invoca despues de registrar el acceso y las transiciones del paso.
 * aux: texto con formato printf para las variables auxiliares (puede ser NULL). */
void registrar_paso(Resultado *r, const Config *cfg, int i, const int marcos[],
                    int marco_cargado, int victima, const char *aux, ...)
    __attribute__((format(printf, 7, 8)));

/* Escrituras a disco (contabilidad común a todos los algoritmos):
 * registrar_acierto() o registrar_carga() marca un marco como sucio cuando se escribe en él y,
 * al expulsar una página sucia, suma 1 a escrituras_disco.
 * marcar_escrito() se usa cuando un algoritmo (WSClock) escribe la página
 * a disco ANTES de expulsarla: cuenta la escritura y deja el marco limpio. */
void marcar_escrito(Resultado *r, int marco);

/* ---- Búsquedas en los marcos ---- */
int buscar_pagina(const int marcos[], int m, int pagina);  /* índice o -1 */
int buscar_libre(const int marcos[], int m);               /* índice o -1 */
int es_escritura(const Config *cfg, int i);

/* ---- Formato de variables auxiliares ---- */
/* Escribe "[a,b,c]" en buf. Los valores MARCO_VACIO se muestran como '-'. */
const char *fmt_arreglo(char *buf, size_t len, const int v[], int m);

/* ---- Métricas ---- */
double tasa_fallos(const Resultado *r);
double tasa_aciertos(const Resultado *r);

/* ---- Salida ---- */
void imprimir_traza(FILE *f, const Resultado *r, int id, const char *responsable);
void imprimir_resumen(FILE *f, const Resultado *r);

#endif /* COMUN_H */

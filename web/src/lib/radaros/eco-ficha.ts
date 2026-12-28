import { normalizeCode } from '../parse'
import { numeroCelda } from './eco-semana'
import {
  CRITERIOS, FICHA_ETIQUETAS as E, FICHA_HAY_ESPACIO, FICHA_RESUMEN, TEXTO_AVISO_PRECIO, TEXTO_ESTABILIDAD, TEXTO_FALLA, TEXTO_FALLA_GENERICO, TEXTO_FALTA,
  VEREDICTO_FICHA, type Criterio,
} from './eco-semana-textos'
import { avisoParametrosCosto, formatoMxn, leerParametros, PORCENTAJES_DEFECTO, type Parametros } from './pipeline-tabulador'
import { leerTabla, type Fila } from './tabla'

/**
 * «Ficha de decisión» de cada idea de /eco (ORD-POS-222, ECO-052; DEC-ECO-020 punto 6, solo la ficha). Funciones puras
 * sobre las filas que el lector de /eco ya trajo: no leen, no escriben y no cambian reglas del motor. El costo máximo
 * con IVA acreditable es el COSTO_MAX_MXN del dictamen tal cual (DEC-ECO-008); lo demás se deriva de él y de lo que
 * RADAROS dejó en AMZ_RESUMEN, AMZ_NICHO_TOP y PIPE_PARAMETROS. Columnas por encabezado, nunca por posición.
 */

/** Pestaña propia de la ficha: el lector de /eco la pide en su mismo batchGet, solo si existe. */
export const FICHA_TABS = ['AMZ_NICHO_TOP'] as const
export type FichaTab = (typeof FICHA_TABS)[number]

/** IVA de México: sin IVA acreditable, el ingreso es precio ÷ 1.16. */
export const IVA = 0.16
/** Lote de prueba: tres meses de ventas. */
export const MESES_LOTE = 3
/** Más días que estos desde el lunes de la semana de los datos: aviso (criterio 1). */
export const DIAS_VIGENCIA = 14
/** Una reseña «pocas» es menos de esto (el mismo umbral de K3 en RADAROS). */
export const RESENAS_POCAS = 100
/** Cuántos del top con pocas reseñas hacen falta para que haya espacio (K_K3_MIN por defecto en RADAROS, docs/dictamen.md §6). */
export const K3_MIN = 3
/** Diferencia tolerada entre la cuenta renglón por renglón y el COSTO_MAX_MXN del dictamen. */
const TOLERANCIA_MXN = 1

const COLUMNAS_DICTAMEN = [
  'ID', 'NOMBRE', 'PRECIO_MXN', ...CRITERIOS.flatMap((k) => [`${k}_ESTADO`, `${k}_DETALLE`]), 'COSTO_MAX_MXN', 'MOQ_MAX', 'VEREDICTO', 'SEMANA',
] as const
const COLUMNAS_RESUMEN = ['SEMANA', 'IDEA_ID', 'ESTADO', 'DEMANDA_VENTAS_MES', 'VENTAS_MES', 'PRECIO_MXN', 'COMISION_MXN', 'COMISION_PCT', 'FBA_MXN'] as const
const COLUMNAS_NICHO = ['ID', 'SEMANA', 'POSICION', 'TITULO', 'RESENAS', 'PRECIO_MXN'] as const
const SEMANA_ISO = /^(\d{4})-W(\d{2})$/

export type FichaRaw = { AMZ_DICTAMEN?: unknown[][]; AMZ_RESUMEN?: unknown[][]; AMZ_NICHO_TOP?: unknown[][]; PIPE_PARAMETROS?: unknown[][]; SETTINGS?: unknown[][] }

export interface Renglon { etiqueta: string; mxn: number | null }
export interface Escenario {
  /** Renglones de la cuenta de DEC-ECO-008, del precio (o el ingreso) al costo máximo. */
  renglones: Renglon[]
  costoMax: number | null
  /** Ganancia por pieza al costo máximo: el margen. */
  ganancia: number | null
}
export interface Ficha {
  id: string
  /** NOMBRE del dictamen más reciente (ORD-POS-224, para «La carta»); null sin dictamen o sin nombre. */
  nombre: string | null
  /** Precio de venta con que se hace la cuenta (el del dictamen, o el de AMZ_RESUMEN); null sin precio. */
  precio: number | null
  semana: string | null
  /** Lunes (UTC, ms) de la semana de los datos; null sin semana. */
  fechaDatos: number | null
  /** Días desde el lunes de la semana de los datos; null sin semana. */
  dias: number | null
  vieja: boolean
  vende: { ventasMes: number | null; estabilidad: string | null }
  compite: { lider: { titulo: string | null; precio: number | null; resenas: number } | null; pocas: number | null; total: number }
  pagar: {
    conIva: Escenario | null
    sinIva: Escenario | null
    /** false si la cuenta renglón por renglón no da el COSTO_MAX_MXN del dictamen (manda el dictamen). */
    cuadra: boolean
    porcentajes: { ppc: number; devoluciones: number; margen: number }
  }
  riesgo: Riesgo & { moqMax: number | null }
  mal: string[]
  diferencio: string[]
  /** NOTAS_URL_<ID> de PIPE_PARAMETROS, solo si es https. */
  enlace: string | null
  veredicto: { frase: string; cambia: string; clase: ClaseVeredicto }
  /** Resumen de arriba: cuántas piezas pedir, a qué costo máximo y con cuál tope de IVA; null si no hay qué pedir. */
  resumen: string | null
  /** ORD-POS-232 (criterio 3): el mismo aviso de Compras si los parámetros de costo de SETTINGS y PIPE_PARAMETROS difieren. */
  avisoParametros: string | null
}

export interface Riesgo {
  /** Lote de prueba: tres meses de ventas. */
  lote: number | null
  /** Precio por pieza con que se calcula el lote: la mejor cotización si la hay; si no, el costo máximo. */
  costoPieza: number | null
  conCotizacion: boolean
  costoLote: number | null
  gananciaMensual: number | null
  tope: number | null
  /** null si falta el costo del lote o el tope. */
  pasaTope: boolean | null
  /** Cuánto pasa el lote de lo que aceptas perder; null si no lo pasa. */
  exceso: number | null
  /** Piezas que caben en el tope: piso de tope ÷ precio por pieza; null si no pasa el tope. */
  piezasDentro: number | null
  /** Las que se recomienda pedir: las del lote, o las que caben en el tope si el lote lo pasa. */
  recomendadas: number | null
}

const codigo = (v: string | null | undefined) => normalizeCode(v ?? null)
const centavos = (v: number) => Math.round(v * 100) / 100

/** Lunes (UTC) de una semana ISO `AAAA-Www`; null si no lo es. */
export function lunesSemanaIso(semana: string | null): number | null {
  const m = semana ? SEMANA_ISO.exec(semana) : null
  if (!m) return null
  const [anio, sem] = [Number(m[1]), Number(m[2])]
  const cuatroEnero = Date.UTC(anio, 0, 4)
  const lunesSemana1 = cuatroEnero - ((new Date(cuatroEnero).getUTCDay() || 7) - 1) * 86_400_000
  return lunesSemana1 + (sem - 1) * 7 * 86_400_000
}

/** Escenarios según IVA_ACREDITABLE: SI, solo con IVA; NO, solo sin IVA; vacío u otro valor, los dos. */
export function escenariosIva(valor: string | null): { conIva: boolean; sinIva: boolean } {
  const v = codigo(valor)
  if (v === 'SI' || v === 'SÍ') return { conIva: true, sinIva: false }
  if (v === 'NO') return { conIva: false, sinIva: true }
  return { conIva: true, sinIva: true }
}

/**
 * Cuenta de DEC-ECO-008 en los dos escenarios. Con IVA acreditable el costo máximo es el del dictamen, sin recalcular.
 * Sin IVA, el ingreso es precio ÷ 1.16 y el margen se toma sobre ese ingreso; comisión, FBA, PPC y devoluciones no
 * cambian, así que el costo máximo sin IVA = costo con IVA − (1 − margen) × (precio − ingreso), la misma cuenta sin
 * depender de que la comisión o la FBA estén en el libro.
 */
export function cuentaCosto(entrada: {
  precio: number | null; comision: number | null; fba: number | null; costoMaxDictamen: number | null
  porcentajes: { ppc: number; devoluciones: number; margen: number }
}): { conIva: Escenario; sinIva: Escenario; cuadra: boolean } {
  const { precio, comision, fba, costoMaxDictamen: max, porcentajes: p } = entrada
  const de = (f: number, base: number | null) => (base === null ? null : centavos(f * base))
  const ingreso = precio === null ? null : precio / (1 + IVA)
  const comunes = (base: number | null, conIva: boolean, margen: number | null): Renglon[] => [
    { etiqueta: conIva ? E.renglonPrecio : E.renglonIngreso, mxn: base === null ? null : centavos(base) },
    { etiqueta: E.renglonComision, mxn: comision },
    { etiqueta: E.renglonFba, mxn: fba },
    { etiqueta: E.renglonPpc(pct(p.ppc)), mxn: de(p.ppc, precio) },
    { etiqueta: E.renglonDevoluciones(pct(p.devoluciones)), mxn: de(p.devoluciones, precio) },
    { etiqueta: conIva ? E.renglonMargenPrecio(pct(p.margen)) : E.renglonMargenIngreso(pct(p.margen)), mxn: margen },
  ]
  const sinIvaMax = max !== null && precio !== null && ingreso !== null ? centavos(max - (1 - p.margen) * (precio - ingreso)) : null
  const calculado = precio !== null && comision !== null && fba !== null ? precio - comision - fba - (p.ppc + p.devoluciones + p.margen) * precio : null
  return {
    conIva: cuadrar(comunes(precio, true, de(p.margen, precio)), max),
    sinIva: cuadrar(comunes(ingreso, false, de(p.margen, ingreso)), sinIvaMax),
    cuadra: calculado === null || max === null || Math.abs(calculado - max) <= TOLERANCIA_MXN,
  }
}

/** Redondeo que se absorbe en la ganancia: más que esto es diferencia con el filtro y va en su propio renglón. */
const REDONDEO_MXN = 0.05

/**
 * Criterio 5 de ORD-POS-223: los renglones suman exactamente el total mostrado. Cada renglón se redondea a centavos, así
 * que la suma puede diferir del costo máximo por uno o dos centavos: eso se absorbe en la ganancia (el último renglón).
 * Si la diferencia es mayor (el dictamen no cuadra con las tarifas), se muestra aparte, porque manda el dictamen.
 */
function cuadrar(renglones: Renglon[], costoMax: number | null): Escenario {
  const ganancia = renglones.at(-1)!.mxn
  if (costoMax === null || renglones.some((r) => r.mxn === null)) return { renglones, costoMax, ganancia }
  const [base, ...menos] = renglones.map((r) => Math.round(r.mxn! * 100))
  const diferencia = base! - menos.reduce((a, b) => a + b, 0) - Math.round(costoMax * 100)
  if (diferencia === 0) return { renglones, costoMax, ganancia }
  if (Math.abs(diferencia) <= REDONDEO_MXN * 100) {
    const ajustada = (Math.round(ganancia! * 100) + diferencia) / 100
    return { renglones: [...renglones.slice(0, -1), { ...renglones.at(-1)!, mxn: ajustada }], costoMax, ganancia: ajustada }
  }
  return { renglones: [...renglones, { etiqueta: E.renglonDiferencia, mxn: diferencia / 100 }], costoMax, ganancia }
}

const pct = (f: number) => `${Number((f * 100).toFixed(2))} %`

/**
 * Lote de prueba, su costo y la ganancia del mes (ORD-POS-222 criterio 3; ORD-POS-223 criterio 3): con cotización, el
 * lote se cuenta a su precio; sin ella, al costo máximo. Si pasa el tope, cuánto lo pasa y cuántas piezas caben en él.
 */
export function riesgoLote(
  ventasMes: number | null, costoMax: number | null, gananciaPieza: number | null, tope: number | null, cotizacion: number | null = null,
): Riesgo {
  const lote = ventasMes === null || ventasMes <= 0 ? null : Math.ceil(ventasMes * MESES_LOTE)
  const conCotizacion = cotizacion !== null && cotizacion > 0
  const costoPieza = conCotizacion ? cotizacion : costoMax
  const costoLote = lote === null || costoPieza === null ? null : centavos(lote * costoPieza)
  const pasaTope = costoLote === null || tope === null ? null : costoLote > tope
  const piezasDentro = pasaTope && costoPieza !== null && costoPieza > 0 ? Math.floor(tope! / costoPieza) : null
  return {
    lote, costoPieza, conCotizacion, costoLote,
    gananciaMensual: ventasMes === null || ventasMes <= 0 || gananciaPieza === null ? null : centavos(ventasMes * gananciaPieza),
    tope, pasaTope,
    exceso: pasaTope ? centavos(costoLote! - tope!) : null,
    piezasDentro,
    recomendadas: piezasDentro !== null && piezasDentro > 0 ? piezasDentro : lote,
  }
}

/**
 * Resumen del veredicto (criterio 1): cantidad, costo máximo y tope de IVA. Con los dos escenarios va primero el más
 * prudente (sin IVA, el menor) y entre paréntesis el otro; con uno, solo el suyo. null si falta la cantidad o el costo.
 * `piezas` son las del escenario que encabeza (o las de la cotización); `piezasConIva`, las que caben al costo con IVA
 * cuando son otras (ORD-POS-223, H1): así cada cantidad va con su costo y no se mezclan escenarios.
 */
export function resumenFicha(
  piezas: number | null, sinIva: number | null, conIva: number | null, mostrar: { conIva: boolean; sinIva: boolean }, piezasConIva: number | null = null,
): string | null {
  if (piezas === null || piezas <= 0) return null
  const [con, sin] = [mostrar.conIva ? conIva : null, mostrar.sinIva ? sinIva : null]
  if (con !== null && sin !== null) {
    const otras = piezasConIva !== null && piezasConIva > 0 && piezasConIva !== piezas ? piezasConIva : null
    return FICHA_RESUMEN.dos(piezas, formatoMxn(sin), formatoMxn(con), otras)
  }
  const uno = sin ?? con
  return uno === null ? null : FICHA_RESUMEN.uno(piezas, formatoMxn(uno))
}

/** Top 10 de AMZ_NICHO_TOP de un ID: su semana más reciente; líder = más reseñas (criterio 4). */
export function competencia(filas: Fila[]): Ficha['compite'] {
  const semana = filas.map((f) => f.SEMANA).filter((s): s is string => !!s).sort().at(-1)
  const top = filas.filter((f) => !semana || f.SEMANA === semana)
  const conResenas = top.map((f) => ({ f, r: numeroCelda(f.RESENAS) })).filter((x): x is { f: Fila; r: number } => x.r !== null)
  const lider = conResenas.reduce<{ f: Fila; r: number } | null>((m, x) => (m === null || x.r > m.r ? x : m), null)
  return {
    lider: lider ? { titulo: lider.f.TITULO ?? null, precio: numeroCelda(lider.f.PRECIO_MXN), resenas: lider.r } : null,
    pocas: conResenas.length ? conResenas.filter((x) => x.r < RESENAS_POCAS).length : null,
    total: top.length,
  }
}

/** Entrada de las reglas del veredicto (criterio 6). */
export interface EntradaVeredicto {
  conDictamen: boolean
  veredicto: string | null
  motivoKill: string | null
  precio: number | null
  /** Costo máximo con el que se decide: el del escenario sin IVA si se muestra (el más prudente); si no, el con IVA. */
  costoMax: number | null
  /** Costo por pieza de la mejor cotización (tabulador); null sin cotización. */
  cotizacion: number | null
  pasaTope: boolean | null
  costoLote: number | null
  tope: number | null
  /** Piezas que caben en el tope de pérdida cuando el lote lo pasa. */
  piezasDentro?: number | null
}

/** Regla del veredicto que aplica; el semáforo de «La carta» (ORD-POS-224) sale de aquí, igual que la frase. */
export type ClaseVeredicto = keyof typeof VEREDICTO_FICHA

/**
 * Reglas fijas, en este orden: sin dictamen; KILL; sin precio o sin costo máximo; sin cotización (falta costo);
 * cotización arriba del tope; lote de prueba sobre el tope de pérdida; cotización abajo del tope (conviene).
 */
export function claseVeredicto(e: EntradaVeredicto): ClaseVeredicto {
  if (!e.conDictamen) return 'sinDictamen'
  if (codigo(e.veredicto) === 'KILL') return 'kill'
  if (e.precio === null || e.costoMax === null) return 'sinPrecio'
  if (e.cotizacion === null) return 'sinCosto'
  if (e.cotizacion > e.costoMax) return 'arriba'
  if (e.pasaTope && e.costoLote !== null && e.tope !== null) return 'riesgo'
  return 'conviene'
}

export function veredictoFicha(e: EntradaVeredicto): { frase: string; cambia: string; clase: ClaseVeredicto } {
  const clase = claseVeredicto(e)
  const con = (v: { frase: string; cambia: string }) => ({ ...v, clase })
  if (clase === 'sinDictamen' || clase === 'sinPrecio') return con(VEREDICTO_FICHA[clase])
  if (clase === 'kill') return con(VEREDICTO_FICHA.kill(e.motivoKill ?? TEXTO_FALLA_GENERICO))
  const tope = formatoMxn(e.costoMax!)
  if (clase === 'sinCosto') return con(VEREDICTO_FICHA.sinCosto(tope))
  if (clase === 'arriba') return con(VEREDICTO_FICHA.arriba(formatoMxn(e.cotizacion! - e.costoMax!), tope))
  if (clase === 'riesgo') return con(VEREDICTO_FICHA.riesgo(formatoMxn(e.costoLote!), formatoMxn(e.tope!), e.piezasDentro ?? null))
  return con(VEREDICTO_FICHA.conviene(formatoMxn(e.costoMax! - e.cotizacion!)))
}

/** Criterios que fallan o faltan, en palabras; K1 en aviso se dice; K3 va en «¿Cómo me diferencio?». */
function problemas(d: Fila | undefined): { mal: string[]; diferencio: string[] } {
  if (!d) return { mal: [], diferencio: [] }
  const estado = (k: Criterio) => codigo(d[`${k}_ESTADO`])
  const texto = (k: Criterio) => (estado(k) === 'FALLA' ? TEXTO_FALLA[k] : estado(k) === 'SIN_DATO' ? TEXTO_FALTA[k] : null)
  const mal = CRITERIOS.filter((k) => k !== 'K3').map(texto).filter((t): t is string => t !== null)
  if (estado('K1') === 'AVISO') mal.unshift(TEXTO_AVISO_PRECIO)
  const k3 = texto('K3')
  return { mal, diferencio: [k3 ?? (estado('K3') === 'OK' ? FICHA_HAY_ESPACIO : TEXTO_FALTA.K3)] }
}

/** Fila más reciente de una idea; en AMZ_RESUMEN, la última semana con ESTADO OK (si ninguna, la última). */
function ultimaPor(filas: Fila[], col: 'ID' | 'IDEA_ID', preferirOk: boolean): Map<string, Fila> {
  const out = new Map<string, Fila>()
  for (const f of filas) {
    const id = f[col]
    if (!id || !f.SEMANA) continue
    const a = out.get(id)
    if (!a) { out.set(id, f); continue }
    if (preferirOk) {
      const [okA, okB] = [codigo(a.ESTADO) === 'OK', codigo(f.ESTADO) === 'OK']
      if (okA !== okB) { if (okB) out.set(id, f); continue }
    }
    // `AAAA-Www` ordena como texto; en empate, la última de la hoja.
    if (f.SEMANA >= (a.SEMANA ?? '')) out.set(id, f)
  }
  return out
}

/** Enlace de investigación: solo https (nunca otro esquema en un href). */
function enlaceSeguro(v: string | null): string | null {
  if (!v) return null
  try {
    const u = new URL(v.trim())
    return u.protocol === 'https:' ? u.toString() : null
  } catch {
    return null
  }
}

export interface Fichas {
  /** Ficha de una idea; `cotizacion` es el costo por pieza de la mejor cotización del tabulador, o null. */
  de: (id: string, cotizacion: number | null) => Ficha
}

export function construirFichas(raw: FichaRaw, now: number): Fichas {
  const params: Parametros = leerParametros(raw.PIPE_PARAMETROS)
  const porcentajes = {
    ppc: params.pct('PPC_PCT') ?? PORCENTAJES_DEFECTO.PPC_PCT / 100,
    devoluciones: params.pct('DEVOLUCIONES_PCT') ?? PORCENTAJES_DEFECTO.DEVOLUCIONES_PCT / 100,
    margen: params.pct('MARGEN_K2_PCT') ?? PORCENTAJES_DEFECTO.MARGEN_K2_PCT / 100,
  }
  const iva = escenariosIva(params.texto('IVA_ACREDITABLE'))
  const tope = params.numero('TOPE_PERDIDA_MXN')
  const avisoParametros = avisoParametrosCosto(raw.SETTINGS, params)
  const filas = (tab: string, rows: unknown[][] | undefined, cols: readonly string[], obligatorias: readonly string[]) => {
    const t = leerTabla(tab, rows, cols, obligatorias, '', '')
    return t.estado === 'ok' ? t.datos.filas : []
  }
  const dictamen = ultimaPor(filas('AMZ_DICTAMEN', raw.AMZ_DICTAMEN, COLUMNAS_DICTAMEN, ['ID', 'SEMANA']), 'ID', false)
  const resumen = ultimaPor(filas('AMZ_RESUMEN', raw.AMZ_RESUMEN, COLUMNAS_RESUMEN, ['SEMANA', 'IDEA_ID']), 'IDEA_ID', true)
  const nicho = filas('AMZ_NICHO_TOP', raw.AMZ_NICHO_TOP, COLUMNAS_NICHO, ['ID'])

  function de(id: string, cotizacion: number | null): Ficha {
    const d = dictamen.get(id)
    const r = resumen.get(id)
    const semana = d?.SEMANA ?? null
    const lunes = lunesSemanaIso(semana)
    const dias = lunes === null ? null : Math.max(0, Math.floor((now - lunes) / 86_400_000))
    const precio = numeroCelda(d?.PRECIO_MXN) ?? numeroCelda(r?.PRECIO_MXN)
    let comision = numeroCelda(r?.COMISION_MXN)
    const pctCom = numeroCelda(r?.COMISION_PCT?.replace(/%$/, ''))
    if (comision === null && precio !== null && pctCom !== null && pctCom >= 0) {
      comision = centavos(precio * (r?.COMISION_PCT?.trim().endsWith('%') ? pctCom / 100 : pctCom))
    }
    const cuenta = cuentaCosto({ precio, comision, fba: numeroCelda(r?.FBA_MXN), costoMaxDictamen: numeroCelda(d?.COSTO_MAX_MXN), porcentajes })
    const ventasMes = numeroCelda(r?.DEMANDA_VENTAS_MES) ?? numeroCelda(r?.VENTAS_MES)
    // Lote, piezas, ganancia y veredicto salen del escenario que encabeza el resumen: sin IVA si se muestra (el más prudente).
    const prudente = iva.sinIva ? cuenta.sinIva : cuenta.conIva
    const riesgo = riesgoLote(ventasMes, prudente.costoMax, prudente.ganancia, tope, cotizacion)
    const piezasConIva = iva.conIva && iva.sinIva ? riesgoLote(ventasMes, cuenta.conIva.costoMax, null, tope, cotizacion).recomendadas : null
    const { mal, diferencio } = problemas(d)
    const motivoKill = d ? (CRITERIOS.filter((k) => codigo(d[`${k}_ESTADO`]) === 'FALLA').map((k) => TEXTO_FALLA[k])[0] ?? null) : null
    const k4 = codigo(d?.K4_ESTADO)
    const decide = d !== undefined && codigo(d.VEREDICTO) !== 'KILL' && precio !== null
    return {
      id, nombre: d?.NOMBRE ?? null, precio, semana, fechaDatos: lunes, dias, vieja: dias !== null && dias > DIAS_VIGENCIA,
      vende: { ventasMes, estabilidad: k4 ? (TEXTO_ESTABILIDAD[k4] ?? null) : null },
      compite: competencia(nicho.filter((f) => f.ID === id)),
      pagar: { conIva: iva.conIva ? cuenta.conIva : null, sinIva: iva.sinIva ? cuenta.sinIva : null, cuadra: cuenta.cuadra, porcentajes },
      riesgo: { ...riesgo, moqMax: numeroCelda(d?.MOQ_MAX) },
      mal, diferencio,
      enlace: enlaceSeguro(params.texto(`NOTAS_URL_${id}`)),
      veredicto: veredictoFicha({
        conDictamen: d !== undefined, veredicto: d?.VEREDICTO ?? null, motivoKill, precio, costoMax: prudente.costoMax, cotizacion,
        pasaTope: riesgo.pasaTope, costoLote: riesgo.costoLote, tope, piezasDentro: riesgo.piezasDentro,
      }),
      resumen: decide ? resumenFicha(riesgo.recomendadas, cuenta.sinIva.costoMax, cuenta.conIva.costoMax, iva, piezasConIva) : null,
      avisoParametros,
    }
  }
  return { de }
}

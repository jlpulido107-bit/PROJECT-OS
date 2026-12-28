import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { construirEco, ECO_LECTURA, type EcoRaw } from '@/lib/radaros/eco'
import { tarjetaCarta } from '@/lib/radaros/eco-carta'
import { construirBandeja } from '@/lib/radaros/pipeline-bandeja'
import { mejorCotizacion } from '@/lib/radaros/pipeline-compras'
import {
  AVISO_PARAMETROS_COSTO, avisoParametrosCosto, costosDictamen, ETIQUETA_CALCULADO, leerClaveSettings, leerParametros,
} from '@/lib/radaros/pipeline-tabulador'

/**
 * ORD-POS-232 (DEC-ECO-023 inciso c): un solo «lo más que puedes pagar» por producto en /eco. El tabulador y la bandeja
 * usan el COSTO_MAX_MXN del dictamen de RADAROS; su cálculo propio queda de respaldo. Con la foto de ORD-POS-231, sin
 * editar el archivo: lo que la foto no trae se agrega al raw EN MEMORIA, y cada agregado dice por qué.
 */

interface Pestana { encabezados: unknown[]; filas: unknown[][] }
const foto = JSON.parse(readFileSync(new URL('./fixtures/libro_eco_casos.json', import.meta.url), 'utf8')) as Record<string, unknown>
const base: EcoRaw = Object.fromEntries(
  Object.entries(foto)
    .filter((e): e is [string, Pestana] => typeof e[1] === 'object' && e[1] !== null && 'encabezados' in e[1])
    .map(([tab, p]) => [tab, [p.encabezados, ...p.filas]]),
)
const NOW = Date.UTC(2026, 11, 27, 18, 0, 0)
const CASOS = ['EC-016', 'EC-004', 'EC-018', 'EC-017', 'EC-005'] as const
const PRODUCTO: Record<string, string> = { 'EC-016': 'PP-016', 'EC-004': 'PP-004', 'EC-018': 'PP-018', 'EC-017': 'PP-017', 'EC-005': 'PP-005' }

/**
 * En memoria (la foto no las trae): las columnas §14.1 de PIPE_COTIZACIONES que el tabulador necesita para dar costo por
 * set en DDP —precio por set, cantidad cotizada = MOQ y flete al CEDIS incluido (0)— y, en PIPE_PARAMETROS,
 * IVA_ACREDITABLE = SI, para que la ficha y la carta muestren el costo con IVA acreditable, que es el COSTO_MAX_MXN de
 * DEC-ECO-008 (el ajuste sin IVA es otro número y no entra en esta comparación).
 */
function conColumnas(r: EcoRaw, extra: { flete?: Record<string, string>; parametros?: unknown[][]; settings?: unknown[][] } = {}): EcoRaw {
  const [enc, ...filas] = r.PIPE_COTIZACIONES!
  const h = enc!.map(String)
  const col = (f: unknown[], c: string) => f[h.indexOf(c)]
  const nuevas = ['PRECIO_POR', 'CANTIDAD_COTIZADA', 'UNIDADES_POR_SET', 'FLETE_CEDIS']
  return {
    ...r,
    PIPE_COTIZACIONES: [
      [...enc!, ...nuevas],
      ...filas.map((f) => [...f, 'SET', col(f, 'MOQ'), '1', extra.flete?.[String(col(f, 'COTIZACION_ID'))] ?? '0']),
    ],
    PIPE_PARAMETROS: [...r.PIPE_PARAMETROS!, ['IVA_ACREDITABLE', 'SI'], ...(extra.parametros ?? [])],
    ...(extra.settings ? { SETTINGS: extra.settings } : {}),
  }
}

const dictamen = foto.AMZ_DICTAMEN as Pestana
const iMax = dictamen.encabezados.indexOf('COSTO_MAX_MXN')
const costoDictamen = (id: string) => Number(dictamen.filas.find((f) => f[0] === id)![iMax])

function numeros(r: EcoRaw, id: string) {
  const vista = construirEco(r, NOW)
  const cmp = vista.tabulador.comparar(PRODUCTO[id]!, id)
  const mejor = mejorCotizacion(cmp)
  const ficha = vista.fichas.de(id, mejor?.costo.porSetMxn ?? null)
  return { vista, cmp, mejor, ficha, carta: tarjetaCarta(id, vista.carta!.nombre(id), ficha) }
}

describe('ORD-POS-232: un solo costo máximo en /eco', () => {
  it('criterio 2: los cinco casos dan el mismo COSTO_MAX_MXN (±1 MXN) en dictamen, ficha, carta y tabulador', () => {
    const r = conColumnas(base)
    for (const id of CASOS) {
      const { cmp, ficha, carta } = numeros(r, id)
      const d = costoDictamen(id)
      expect(cmp.costoMaximo.fuente, id).toBe('DICTAMEN')
      expect(Math.abs(cmp.costoMaximo.mxn! - d), `${id} tabulador`).toBeLessThanOrEqual(1)
      expect(Math.abs(ficha.pagar.conIva!.costoMax! - d), `${id} ficha`).toBeLessThanOrEqual(1)
      expect(Math.abs(carta.costoMax! - d), `${id} carta`).toBeLessThanOrEqual(1)
      // El respaldo del dashboard (con PIPE_PARAMETROS por defecto) da el mismo número: la fórmula es la misma.
      expect(Math.abs(cmp.costoMaximo.calculadoMxn! - d), `${id} respaldo`).toBeLessThanOrEqual(1)
    }
  })

  it('criterio 2: con las columnas §14.1 en memoria el tabulador da costo por set y la ficha lo usa', () => {
    const r = conColumnas(base)
    const { mejor, ficha, carta } = numeros(r, 'EC-018')
    // CQ-018-1 (ELEGIDA, 120 MXN DDP por set) es la mejor; CQ-018-2 está RECHAZADA.
    expect(mejor?.id).toBe('CQ-018-1')
    expect(mejor?.costo.porSetMxn).toBe(120)
    expect(mejor?.diferenciaMxn).toBeCloseTo(120 - 179, 6)
    // Con costo por set, EC-018 deja de ser 🟡 «Falta la cotización» (solo en esta prueba; la foto no cambia).
    expect(ficha.veredicto.clase).not.toBe('sinCosto')
    expect(carta.semaforo.color).not.toBe('🟡')
  })

  it('criterio 1: sin dictamen de la idea, el tabulador usa su cálculo con la etiqueta «calculado en el dashboard»', () => {
    const sinDictamen: EcoRaw = { ...conColumnas(base), AMZ_DICTAMEN: [dictamen.encabezados] }
    const { cmp } = numeros(sinDictamen, 'EC-016')
    expect(cmp.costoMaximo.fuente).toBe('DASHBOARD')
    expect(cmp.costoMaximo.semanaDictamen).toBeNull()
    // 450 − 67.5 − 65 − 48 % × 450 (DEC-ECO-008, con los valores por defecto).
    expect(cmp.costoMaximo.mxn).toBeCloseTo(101.5, 6)
    expect(ETIQUETA_CALCULADO).toBe('calculado en el dashboard')
  })

  it('criterio 1: un dictamen con COSTO_MAX_MXN vacío también cae al respaldo', () => {
    const vacio = dictamen.filas.map((f) => (f[0] === 'EC-018' ? f.map((v, i) => (i === iMax ? '' : v)) : f))
    const { cmp } = numeros({ ...conColumnas(base), AMZ_DICTAMEN: [dictamen.encabezados, ...vacio] }, 'EC-018')
    expect(cmp.costoMaximo.fuente).toBe('DASHBOARD')
    expect(cmp.costoMaximo.mxn).toBeCloseTo(700 - 105 - 80 - 0.48 * 700, 6)
  })

  it('criterio 1: usa la semana más reciente del dictamen de la idea, sin importar el orden de las filas', () => {
    const [enc, ...filas] = [dictamen.encabezados, ...dictamen.filas]
    const iSemana = enc!.indexOf('SEMANA')
    const vieja = filas.find((f) => f[0] === 'EC-018')!.map((v, i) => (i === iMax ? 999 : i === iSemana ? '2026-W40' : v))
    const futura = filas.find((f) => f[0] === 'EC-018')!.map((v, i) => (i === iMax ? 150 : i === iSemana ? '2027-W01' : v))
    const m = costosDictamen([enc!, futura, ...filas, vieja])
    expect(m.get('EC-018')).toEqual({ mxn: 150, semana: '2027-W01' })
    const { cmp } = numeros({ ...conColumnas(base), AMZ_DICTAMEN: [enc!, vieja, ...filas] }, 'EC-018')
    expect(cmp.costoMaximo).toMatchObject({ mxn: 179, fuente: 'DICTAMEN', semanaDictamen: '2026-W52' })
  })

  it('criterio 1: la bandeja compara y fija el precio objetivo con el COSTO_MAX_MXN del dictamen', () => {
    const r = conColumnas(base)
    const vista = construirEco(r, NOW)
    const b = construirBandeja(vista.pipeline, vista.tabulador)
    const t = b.listas.find((x) => x.id === 'CQ-018-1')!
    expect(t.fuenteMaximo).toBe('DICTAMEN')
    expect(t.comparada?.diferenciaMxn).toBeCloseTo(120 - 179, 6)
    // DDP en MXN, precio por set y flete incluido: el objetivo es el costo máximo mismo.
    expect(t.objetivo?.valor).toBeCloseTo(179, 6)
    const sin = construirBandeja(construirEco({ ...r, AMZ_DICTAMEN: [dictamen.encabezados] }, NOW).pipeline, construirEco({ ...r, AMZ_DICTAMEN: [dictamen.encabezados] }, NOW).tabulador)
    expect(sin.listas.find((x) => x.id === 'CQ-018-1')?.fuenteMaximo).toBe('DASHBOARD')
  })

  it.each([
    ['1,179.50', 1179.5], ['$1,234.50', 1234.5], ['1,234', 1234], ['$179.00', 179], ['179.00 MXN', 179], ['179.5', 179.5],
  ])('criterio 1 (H1): COSTO_MAX_MXN «%s» da el mismo número en el tabulador, la bandeja y la ficha', (celda, esperado) => {
    const filas = dictamen.filas.map((f) => (f[0] === 'EC-018' ? f.map((v, i) => (i === iMax ? celda : v)) : f))
    const { vista, cmp, ficha } = numeros({ ...conColumnas(base), AMZ_DICTAMEN: [dictamen.encabezados, ...filas] }, 'EC-018')
    expect(cmp.costoMaximo).toMatchObject({ mxn: esperado, fuente: 'DICTAMEN' })
    expect(ficha.pagar.conIva!.costoMax).toBe(esperado)
    const t = construirBandeja(vista.pipeline, vista.tabulador).listas.find((x) => x.id === 'CQ-018-1')!
    expect(t.fuenteMaximo).toBe('DICTAMEN')
    expect(t.comparada?.diferenciaMxn).toBeCloseTo(120 - esperado, 6)
    expect(t.objetivo?.valor).toBeCloseTo(esperado, 6)
  })

  it('criterio 3: SETTINGS se pide en el mismo batchGet de /eco', () => {
    expect(ECO_LECTURA).toContain('SETTINGS')
  })

  it('criterio 3: lee las claves de SETTINGS como el motor (cualquier celda, valor a la derecha, defecto si no vale)', () => {
    expect(leerClaveSettings([['x', 'K_PPC_PCT', '0.12']], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.12, deSettings: true })
    expect(leerClaveSettings([['K_PPC_PCT', '12%']], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.12, deSettings: true })
    expect(leerClaveSettings([['K_PPC_PCT', 0.12]], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.12, deSettings: true })
    // Un «12» no es fracción (el motor lo rechaza y usa el defecto); tampoco una clave que falta o repetida distinta.
    expect(leerClaveSettings([['K_PPC_PCT', '12']], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.15, deSettings: false })
    expect(leerClaveSettings([], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.15, deSettings: false })
    expect(leerClaveSettings(undefined, 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.15, deSettings: false })
    expect(leerClaveSettings([['K_PPC_PCT', '0.1'], ['K_PPC_PCT', '0.2']], 'K_PPC_PCT', 0.15)).toEqual({ valor: 0.15, deSettings: false })
  })

  it('criterio 3: con un parámetro distinto en cada pestaña, Compras y la ficha avisan con el nombre y los dos valores', () => {
    const r = conColumnas(base, {
      settings: [['Parámetros del dictamen', ''], ['K_PPC_PCT', '0.12'], ['K_DEVOLUCIONES_PCT', '0.08']],
      parametros: [['PPC_PCT', '15']],
    })
    const { vista, ficha } = numeros(r, 'EC-016')
    const aviso = `${AVISO_PARAMETROS_COSTO} PPC: K_PPC_PCT de SETTINGS 12 %; PPC_PCT de PIPE_PARAMETROS 15 %.`
    expect(vista.tabulador.avisoParametros).toBe(aviso)
    expect(ficha.avisoParametros).toBe(aviso)
    // Solo lectura: el aviso no cambia ningún número (manda el dictamen).
    expect(vista.tabulador.comparar('PP-016', 'EC-016').costoMaximo.mxn).toBe(101.5)
  })

  it('criterio 3: también avisa si el dashboard cambia lo que en el motor es fijo o por defecto', () => {
    const p = leerParametros([['CLAVE', 'VALOR'], ['DEVOLUCIONES_PCT', '10'], ['MARGEN_K2_PCT', '30']])
    expect(avisoParametrosCosto(undefined, p)).toBe(
      `${AVISO_PARAMETROS_COSTO} Devoluciones: K_DEVOLUCIONES_PCT de SETTINGS (por defecto del motor) 8 %; DEVOLUCIONES_PCT de PIPE_PARAMETROS 10 %. `
      + 'Margen K2: margen fijo del motor 25 %; MARGEN_K2_PCT de PIPE_PARAMETROS 30 %.',
    )
    expect(avisoParametrosCosto([['K_PPC_PCT', '0.15']], leerParametros(undefined))).toBeNull()
  })

  it('criterio 3: sin diferencias no hay aviso (la foto, con y sin SETTINGS iguales)', () => {
    expect(construirEco(base, NOW).tabulador.avisoParametros).toBeNull()
    const igual = conColumnas(base, { settings: [['K_PPC_PCT', '15%'], ['K_DEVOLUCIONES_PCT', '0.08']], parametros: [['PPC_PCT', '15'], ['MARGEN_K2_PCT', '25 %']] })
    expect(numeros(igual, 'EC-016').ficha.avisoParametros).toBeNull()
  })

  it('criterio 4: Compras pone el costo por set calculado junto al COSTO_ATERRIZADO_MXN capturado y avisa si difieren > 1 MXN', () => {
    // CQ-018-1: 120 calculado y 150 capturado; CQ-004-1 con 25 MXN de flete al CEDIS: 95 + 25 ÷ 100 sets ≠ 120 capturado;
    // CQ-005-1 con flete 7,500 MXN: 70 + 25 = 95, igual al capturado.
    const r = conColumnas(base, { flete: { 'CQ-004-1': '25', 'CQ-005-1': '7500' } })
    const vista = construirEco(r, NOW)
    const fila = (pp: string, id: string) => vista.tabulador.comparar(pp, null).filas.find((f) => f.id === id)!
    expect(fila('PP-018', 'CQ-018-1').capturado).toEqual({ valor: '150', mxn: 150, difiere: true })
    expect(fila('PP-018', 'CQ-018-1').costo.porSetMxn).toBe(120)
    expect(fila('PP-004', 'CQ-004-1').capturado?.difiere).toBe(true)
    expect(fila('PP-005', 'CQ-005-1').costo.porSetMxn).toBe(95)
    expect(fila('PP-005', 'CQ-005-1').capturado).toEqual({ valor: '95', mxn: 95, difiere: false })
    // Sin costo por set (la foto sin columnas) no hay con qué comparar: no avisa.
    expect(construirEco(base, NOW).tabulador.comparar('PP-018', null).filas.find((f) => f.id === 'CQ-018-1')!.capturado)
      .toEqual({ valor: '150', mxn: 150, difiere: false })
  })

  it.each([
    ['$150.00', 150, true], ['1,150.00', 1150, true], ['$1,150', 1150, true], ['$120.50', 120.5, false],
  ])('criterio 4 (H2): COSTO_ATERRIZADO_MXN «%s» se lee como número y avisa solo si difiere > 1 MXN', (celda, mxn, difiere) => {
    const [enc, ...filas] = base.PIPE_COTIZACIONES!
    const iId = enc!.indexOf('COTIZACION_ID')
    const iCosto = enc!.indexOf('COSTO_ATERRIZADO_MXN')
    const r = conColumnas({ ...base, PIPE_COTIZACIONES: [enc!, ...filas.map((f) => (f[iId] === 'CQ-018-1' ? f.map((v, i) => (i === iCosto ? celda : v)) : f))] })
    // El costo por set calculado de CQ-018-1 es 120 MXN.
    expect(construirEco(r, NOW).tabulador.comparar('PP-018', null).filas.find((f) => f.id === 'CQ-018-1')!.capturado)
      .toEqual({ valor: celda, mxn, difiere })
  })
})

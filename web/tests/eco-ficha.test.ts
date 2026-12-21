import { readFileSync } from 'node:fs'
import path from 'node:path'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { FichaDecision } from '@/components/eco/ficha-decision'
import { construirEco, ECO_LECTURA } from '@/lib/radaros/eco'
import {
  competencia, construirFichas, cuentaCosto, escenariosIva, lunesSemanaIso, resumenFicha, riesgoLote, veredictoFicha, type EntradaVeredicto,
  type Escenario, type FichaRaw,
} from '@/lib/radaros/eco-ficha'
import { PATRON_CODIGO, PREGUNTAS_FICHA, TEXTO_FALLA, TEXTO_FALTA } from '@/lib/radaros/eco-semana-textos'

/** «Ficha de decisión» de /eco (ORD-POS-222): funciones puras con el ejemplo de EC-016; nunca red ni escritura. */

// 2026-W50 empieza el lunes 2026-12-07; 2026-12-19 son 12 días después.
const NOW = Date.UTC(2026, 11, 19, 18, 0, 0)
const PORC = { ppc: 0.15, devoluciones: 0.08, margen: 0.25 }

const DICT = ['ID', 'NOMBRE', 'ASIN', 'PRECIO_MXN', 'K1_ESTADO', 'K1_DETALLE', 'K2_ESTADO', 'K2_DETALLE', 'K3_ESTADO', 'K3_DETALLE',
  'K4_ESTADO', 'K4_DETALLE', 'K5_ESTADO', 'K5_DETALLE', 'K6_ESTADO', 'K6_DETALLE', 'COSTO_MAX_MXN', 'MOQ_MAX', 'VEREDICTO', 'MOTIVO',
  'SEMANA', 'ORIGEN', 'DEFAULTS']
const dict = (id: string, semana: string, k: string[], veredicto: string, precio = '485.09', costo = '136.51', moq = '219') =>
  [id, 'Idea de prueba', 'B0TEST0001', precio, k[0], 'precio ok', k[1], 'margen', k[2], '4 del top 10 con < 100 reseñas', k[3], 'CV',
    k[4], 'capital', k[5], 'sin exclusión', costo, moq, veredicto, 'motivo técnico', semana, 'SCORING', '']
const OK = ['OK', 'OK', 'OK', 'OK', 'OK', 'OK']

const RESUMEN = ['SEMANA', 'MARKETPLACE', 'IDEA_ID', 'ASINS_USADOS', 'DEMANDA_BSR_AVG90', 'DEMANDA_CAIDAS_BSR_30D', 'DEMANDA_VENTAS_MES',
  'ASIN_REF', 'PRECIO_MXN', 'PRECIO_MXN_AVG90', 'COMISION_MXN', 'COMISION_PCT', 'FBA_MXN', 'OTRAS_TARIFAS_MXN', 'TARIFAS_FECHA', 'ESTADO']
const res = (id: string, semana: string, ventas: string, estado = 'OK', fba = '42.97') =>
  [semana, 'MX', id, '1', '', '', ventas, 'B0TEST0001', '485.09', '', '72.76', '', fba, '', '', estado]

const NICHO = ['ID', 'SEMANA', 'POSICION', 'ASIN', 'TITULO', 'RESENAS', 'BSR', 'PRECIO_MXN', 'PARENT_ASIN']
const nicho = (id: string, semana: string, pos: number, titulo: string, resenas: string, precio: string) =>
  [id, semana, String(pos), `B0N${pos}`, titulo, resenas, '', precio, '']

const RAW: FichaRaw = {
  AMZ_DICTAMEN: [
    DICT,
    dict('EC-016', '2026-W48', OK, 'INVESTIGAR', '500', '140'), // semana vieja: no cuenta
    dict('EC-016', '2026-W50', OK, 'LISTO_PARA_RFQ'),
    dict('EC-020', '2026-W46', ['OK', 'OK', 'FALLA', 'OK', 'OK', 'OK'], 'KILL'),
    dict('EC-021', '2026-W50', ['AVISO', 'SIN_DATO', 'SIN_DATO', 'FALLA', 'OK', 'OK'], 'INVESTIGAR', '300', '', ''),
  ],
  AMZ_RESUMEN: [
    RESUMEN,
    res('EC-016', '2026-W49', '15'),
    res('EC-016', '2026-W50', '99', 'ERROR'), // la última semana no OK: manda la última OK
  ],
  AMZ_NICHO_TOP: [
    NICHO,
    nicho('EC-016', '2026-W45', 1, 'Viejo', '9999', '100'),
    nicho('EC-016', '2026-W49', 1, 'Organizador líder', '1,520', '$449.00'),
    nicho('EC-016', '2026-W49', 2, 'Otro', '80', '399'),
    nicho('EC-016', '2026-W49', 3, 'Otro más', '35', '420'),
    nicho('EC-016', '2026-W49', 4, 'Sin reseñas leídas', '', '410'),
  ],
  PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '5000'], ['NOTAS_URL_EC-016', 'https://github.com/x/NOTAS/blob/main/ec-016.md'], ['NOTAS_URL_EC-021', 'javascript:alert(1)']],
}

/** Precio (o ingreso) menos cada renglón, en centavos para no arrastrar error de coma flotante. */
const suma = (e: Escenario) => {
  const [base, ...menos] = e.renglones.map((r) => Math.round(r.mxn! * 100))
  return (base! - menos.reduce((a, b) => a + b, 0)) / 100
}

describe('cuenta de DEC-ECO-008 (criterio 2)', () => {
  const c = cuentaCosto({ precio: 485.09, comision: 72.76, fba: 42.97, costoMaxDictamen: 136.51, porcentajes: PORC })
  it('con IVA usa el COSTO_MAX_MXN del dictamen sin recalcular y da cada renglón; el centavo de redondeo va en la ganancia', () => {
    expect(c.conIva.costoMax).toBe(136.51)
    expect(c.conIva.renglones.map((r) => r.mxn)).toEqual([485.09, 72.76, 42.97, 72.76, 38.81, 121.28])
    expect(c.cuadra).toBe(true)
  })
  it('sin IVA: ingreso = precio ÷ 1.16, margen sobre el ingreso, costo de unos 86.33', () => {
    expect(c.sinIva.renglones[0]!.mxn).toBe(418.18)
    expect(c.sinIva.renglones[5]!.mxn).toBe(104.55)
    expect(c.sinIva.costoMax).toBe(86.33)
  })
  it('un dictamen que no cuadra con las tarifas se avisa, pero manda el dictamen, y la diferencia va en su renglón', () => {
    const d = cuentaCosto({ precio: 485.09, comision: 72.76, fba: 42.97, costoMaxDictamen: 120, porcentajes: PORC })
    expect(d.cuadra).toBe(false)
    expect(d.conIva.costoMax).toBe(120)
    expect(d.conIva.renglones.at(-1)).toEqual({ etiqueta: 'Diferencia con el resultado del filtro', mxn: 16.52 })
    expect(suma(d.conIva)).toBe(120)
  })
  it('ORD-POS-223 criterio 5: los renglones de cada cuenta suman exactamente el total mostrado', () => {
    expect(suma(c.conIva)).toBe(136.51)
    expect(suma(c.sinIva)).toBe(86.33)
    for (const [precio, comision, fba] of [[199.99, 30.01, 55.55], [1234.56, 185.18, 99.1], [87.3, 13.1, 40.07]] as const) {
      const max = Math.round((precio - comision - fba - 0.48 * precio) * 100) / 100
      const e = cuentaCosto({ precio, comision, fba, costoMaxDictamen: max, porcentajes: PORC })
      expect(suma(e.conIva)).toBe(e.conIva.costoMax)
      expect(suma(e.sinIva)).toBe(e.sinIva.costoMax)
    }
  })
  it('sin precio o sin costo, null (nunca 0)', () => {
    const d = cuentaCosto({ precio: null, comision: null, fba: null, costoMaxDictamen: null, porcentajes: PORC })
    expect(d.conIva.costoMax).toBeNull()
    expect(d.sinIva.costoMax).toBeNull()
    expect(d.conIva.renglones.every((r) => r.mxn === null)).toBe(true)
  })
  it('IVA_ACREDITABLE: SI, solo con IVA; NO, solo sin IVA; vacío, los dos', () => {
    expect(escenariosIva('SI')).toEqual({ conIva: true, sinIva: false })
    expect(escenariosIva('sí')).toEqual({ conIva: true, sinIva: false })
    expect(escenariosIva('NO')).toEqual({ conIva: false, sinIva: true })
    expect(escenariosIva(null)).toEqual({ conIva: true, sinIva: true })
    expect(escenariosIva('')).toEqual({ conIva: true, sinIva: true })
  })
})

describe('riesgo (criterio 3)', () => {
  it('EC-016: 15 al mes → lote de 45 piezas por 6,142.95; ganancia del mes 1,819.05', () => {
    const r = riesgoLote(15, 136.51, 121.27, 5000)
    expect(r).toMatchObject({ lote: 45, costoLote: 6142.95, gananciaMensual: 1819.05, pasaTope: true })
  })
  it('ORD-POS-223: sin cotización, al costo máximo; pasa 5,000 por 1,142.95 y caben 36 piezas', () => {
    expect(riesgoLote(15, 136.51, 121.28, 5000, null)).toMatchObject({
      costoPieza: 136.51, conCotizacion: false, costoLote: 6142.95, exceso: 1142.95, piezasDentro: 36, recomendadas: 36,
    })
  })
  it('ORD-POS-223: con cotización de 120 el lote cuesta 5,400; pasa 5,000 por 400 y caben 41 piezas', () => {
    expect(riesgoLote(15, 136.51, 121.28, 5000, 120)).toMatchObject({
      costoPieza: 120, conCotizacion: true, costoLote: 5400, pasaTope: true, exceso: 400, piezasDentro: 41, recomendadas: 41,
    })
  })
  it('ORD-POS-223: dentro del tope, sin exceso y se recomienda el lote completo', () => {
    expect(riesgoLote(15, 136.51, 121.28, 7000, 120)).toMatchObject({ costoLote: 5400, pasaTope: false, exceso: null, piezasDentro: null, recomendadas: 45 })
  })
  it('redondea el lote hacia arriba y sin tope no decide', () => {
    expect(riesgoLote(10.2, 100, 25, null)).toMatchObject({ lote: 31, costoLote: 3100, pasaTope: null })
    expect(riesgoLote(15, 136.51, 121.27, 7000).pasaTope).toBe(false)
  })
  it('sin ventas, todo null', () => {
    expect(riesgoLote(null, 136.51, 121.27, 5000)).toMatchObject({ lote: null, costoLote: null, gananciaMensual: null, pasaTope: null })
  })
})

describe('competencia (criterio 4)', () => {
  it('líder por reseñas con su precio y cuántos tienen menos de 100, de la semana más reciente', () => {
    const t = construirFichas(RAW, NOW).de('EC-016', null).compite
    expect(t.lider).toEqual({ titulo: 'Organizador líder', precio: 449, resenas: 1520 })
    expect(t.pocas).toBe(2)
    expect(t.total).toBe(4)
  })
  it('sin top: sin líder y sin conteo', () => {
    expect(competencia([])).toEqual({ lider: null, pocas: null, total: 0 })
  })
})

describe('veredicto (criterio 6)', () => {
  const base: EntradaVeredicto = { conDictamen: true, veredicto: 'LISTO_PARA_RFQ', motivoKill: null, precio: 485.09, costoMax: 136.51,
    cotizacion: null, pasaTope: false, costoLote: 6142.95, tope: 7000 }
  it('sin dictamen', () => expect(veredictoFicha({ ...base, conDictamen: false }).frase).toMatch(/no la ha medido/))
  it('KILL con su motivo', () => {
    const v = veredictoFicha({ ...base, veredicto: 'KILL', motivoKill: TEXTO_FALLA.K3 })
    expect(v.frase).toBe('No conviene: no hay espacio: los más vendidos ya tienen muchas reseñas.')
  })
  it('falta precio', () => expect(veredictoFicha({ ...base, costoMax: null }).frase).toMatch(/falta el precio/))
  it('falta costo: pide cotizaciones bajo el tope', () => {
    const v = veredictoFicha(base)
    expect(v.frase).toBe('Puede convenir, pero falta el costo: pide cotizaciones de hasta 136.51 MXN por pieza puesta en México.')
    expect(v.cambia).toBe('Una cotización de hasta 136.51 MXN por pieza.')
  })
  it('cotización arriba del tope', () => {
    expect(veredictoFicha({ ...base, cotizacion: 150 }).frase).toBe('No conviene con la mejor cotización: cuesta 13.49 MXN más de lo que puedes pagar.')
  })
  it('riesgo sobre el tope de pérdida', () => {
    const v = veredictoFicha({ ...base, cotizacion: 120, pasaTope: true, costoLote: 5400, tope: 5000, piezasDentro: 41 })
    expect(v.frase).toBe('Conviene por precio, pero el lote de prueba (5,400.00 MXN) pasa lo que aceptas perder (5,000.00 MXN).')
    expect(v.cambia).toBe('Pedir 41 piezas o negociar un precio más bajo.')
    expect(v.cambia).not.toMatch(/tope/)
  })
  it('cotización abajo del tope', () => {
    const v = veredictoFicha({ ...base, cotizacion: 120 })
    expect(v.frase).toBe('Conviene: la mejor cotización está 16.51 MXN debajo de lo que puedes pagar.')
    expect(v.cambia).toBe('Que la cotización suba más de 16.51 MXN por pieza.')
  })
})

describe('ficha completa de EC-016', () => {
  const f = construirFichas(RAW, NOW).de('EC-016', null)
  it('semana más reciente del dictamen, sin aviso a 12 días', () => {
    expect(lunesSemanaIso('2026-W50')).toBe(Date.UTC(2026, 11, 7))
    expect(lunesSemanaIso('2026-W01')).toBe(Date.UTC(2025, 11, 29))
    expect(f).toMatchObject({ semana: '2026-W50', fechaDatos: Date.UTC(2026, 11, 7), dias: 12, vieja: false })
  })
  it('ventas de la última semana OK de AMZ_RESUMEN y los números del ejemplo', () => {
    expect(f.vende.ventasMes).toBe(15)
    expect(f.pagar.conIva?.costoMax).toBe(136.51)
    expect(f.pagar.sinIva?.costoMax).toBe(86.33)
    // Sin IVA_ACREDITABLE el lote va al costo del escenario que encabeza el resumen, el prudente (H1 de ORD-POS-223).
    expect(f.riesgo).toMatchObject({ lote: 45, costoPieza: 86.33, costoLote: 3884.85, tope: 5000, pasaTope: false, recomendadas: 45, moqMax: 219 })
    expect(f.enlace).toBe('https://github.com/x/NOTAS/blob/main/ec-016.md')
    expect(f.diferencio[0]).toMatch(/Hay espacio/)
  })
  it('ORD-POS-223: el riesgo usa la cotización; el resumen dice cantidad, costo y tope de IVA', () => {
    const g = construirFichas(RAW, NOW).de('EC-016', 120)
    expect(g.riesgo).toMatchObject({ costoLote: 5400, exceso: 400, piezasDentro: 41 })
    expect(g.resumen).toBe('Pide 41 piezas a 86.33 MXN o menos cada una (136.51 si recuperas el IVA), puesta en México, con flete e impuestos.')
    expect(f.resumen).toBe('Pide 45 piezas a 86.33 MXN o menos cada una (con 136.51, si recuperas el IVA, caben 36), puesta en México, con flete e impuestos.')
    const sinTope = construirFichas({ ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR']] }, NOW).de('EC-016', null)
    expect(sinTope.resumen).toBe('Pide 45 piezas a 86.33 MXN o menos cada una (136.51 si recuperas el IVA), puesta en México, con flete e impuestos.')
    // Tope que tampoco alcanza al prudente: cada cantidad con su costo (3000 / 86.33 → 34; 3000 / 136.51 → 21).
    const corto = construirFichas({ ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '3000']] }, NOW).de('EC-016', null)
    expect(corto.riesgo).toMatchObject({ costoLote: 3884.85, exceso: 884.85, piezasDentro: 34, recomendadas: 34 })
    expect(corto.resumen).toBe('Pide 34 piezas a 86.33 MXN o menos cada una (con 136.51, si recuperas el IVA, caben 21), puesta en México, con flete e impuestos.')
  })
  it('ORD-POS-223 criterio 1: con IVA_ACREDITABLE SI o NO, solo el suyo; KILL o sin dictamen, sin resumen', () => {
    const con = (v: string) => construirFichas({ ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['IVA_ACREDITABLE', v], ['TOPE_PERDIDA_MXN', '5000']] }, NOW).de('EC-016', null)
    expect(con('SI').resumen).toBe('Pide 36 piezas a 136.51 MXN o menos cada una, puesta en México, con flete e impuestos.')
    expect(con('NO').resumen).toBe('Pide 45 piezas a 86.33 MXN o menos cada una, puesta en México, con flete e impuestos.')
    expect(construirFichas(RAW, NOW).de('EC-020', null).resumen).toBeNull()
    expect(construirFichas(RAW, NOW).de('EC-099', null).resumen).toBeNull()
    expect(resumenFicha(null, 86.33, 136.51, { conIva: true, sinIva: true })).toBeNull()
  })
  it('con IVA_ACREDITABLE = NO el riesgo usa el costo sin IVA', () => {
    const g = construirFichas({ ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['IVA_ACREDITABLE', 'NO']] }, NOW).de('EC-016', null)
    expect(g.pagar.conIva).toBeNull()
    expect(g.riesgo.costoLote).toBe(3884.85)
    expect(g.riesgo.tope).toBeNull()
  })
  describe('ORD-POS-223, ronda 2: ningún número mezcla escenarios (sin IVA_ACREDITABLE, SI y NO)', () => {
    const con = (iva: string | null, cot: number | null = null) => construirFichas({
      ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '7000'], ...(iva === null ? [] : [['IVA_ACREDITABLE', iva]])],
    }, NOW).de('EC-016', cot)
    const casos = [
      { iva: null, ganancia: 1568.25, enPantalla: '1,568.25', max: '86.33', costoLote: 3884.85 },
      { iva: 'SI', ganancia: 1819.2, enPantalla: '1,819.20', max: '136.51', costoLote: 6142.95 },
      { iva: 'NO', ganancia: 1568.25, enPantalla: '1,568.25', max: '86.33', costoLote: 3884.85 },
    ]
    it.each(casos)('IVA_ACREDITABLE $iva: ganancia al mes $enPantalla, con el lote y el veredicto a $max', ({ iva, ganancia, enPantalla, max, costoLote }) => {
      const g = con(iva)
      expect(g.riesgo).toMatchObject({ gananciaMensual: ganancia, costoLote })
      expect(g.resumen).toContain(`a ${max} MXN o menos`)
      expect(g.veredicto.frase).toBe(`Puede convenir, pero falta el costo: pide cotizaciones de hasta ${max} MXN por pieza puesta en México.`)
      expect(g.veredicto.cambia).toBe(`Una cotización de hasta ${max} MXN por pieza.`)
      const h = renderToStaticMarkup(createElement(FichaDecision, { f: g, cotizacionApagada: false }))
      expect(h).toContain(`<dt>Ganancia al mes si se vende igual</dt><dd><span class="mono monto">${enPantalla} MXN</span></dd>`)
    })
    it('con cotización de 120, el veredicto la compara con el costo del escenario que se muestra', () => {
      for (const iva of [null, 'NO']) {
        expect(con(iva, 120).veredicto.frase).toBe('No conviene con la mejor cotización: cuesta 33.67 MXN más de lo que puedes pagar.')
        expect(con(iva, 120).riesgo.gananciaMensual).toBe(1568.25)
      }
      expect(con('SI', 120).veredicto.frase).toBe('Conviene: la mejor cotización está 16.51 MXN debajo de lo que puedes pagar.')
      expect(con('SI', 120).riesgo.gananciaMensual).toBe(1819.2)
    })
  })
  it('datos de más de 14 días: aviso', () => {
    expect(construirFichas(RAW, NOW).de('EC-020', null)).toMatchObject({ semana: '2026-W46', vieja: true })
  })
  it('qué puede salir mal: lo que falla o falta; enlace no https se ignora', () => {
    const g = construirFichas(RAW, NOW).de('EC-021', null)
    expect(g.mal).toEqual([expect.stringMatching(/Margen muy justo/), TEXTO_FALTA.K2, TEXTO_FALLA.K4])
    expect(g.diferencio).toEqual([TEXTO_FALTA.K3])
    expect(g.enlace).toBeNull()
    expect(g.riesgo.moqMax).toBeNull()
  })
  it('idea sin nada: todo null, nunca 0', () => {
    const g = construirFichas({}, NOW).de('EC-099', null)
    expect(g).toMatchObject({ semana: null, vieja: false, vende: { ventasMes: null }, riesgo: { lote: null, costoLote: null, moqMax: null } })
  })
})

describe('pantalla (criterios 1, 5 y 7)', () => {
  const html = (id: string, raw: FichaRaw = RAW) => renderToStaticMarkup(createElement(FichaDecision, { f: construirFichas(raw, NOW).de(id, null), cotizacionApagada: false }))
  it('las seis preguntas como títulos, la fecha de los datos arriba y sin códigos', () => {
    const h = html('EC-016')
    for (const p of Object.values(PREGUNTAS_FICHA)) expect(h).toContain(`<h5>${p}</h5>`)
    expect(h).toContain('Datos del 7 de diciembre de 2026, hace 12 días')
    expect(h).not.toContain('2026-W50')
    expect(h.indexOf('hace 12 días')).toBeLessThan(h.indexOf(PREGUNTAS_FICHA.vende))
    expect(h).toContain('136.51 MXN')
    expect(h).toContain('86.33 MXN')
    expect(h.replace(/<[^>]+>/g, ' ')).not.toMatch(PATRON_CODIGO)
  })
  it('sin dato dice «Sin dato» y «Sin investigación», nunca 0', () => {
    const h = html('EC-099', {})
    expect(h).toContain('Sin dato')
    expect(h).toContain('Sin investigación')
    expect(h).not.toMatch(/>0(\.00)?( MXN)?</)
    expect(h.replace(/<[^>]+>/g, ' ')).not.toMatch(PATRON_CODIGO)
  })
  it('aviso de datos viejos', () => expect(html('EC-020')).toMatch(/Datos de hace \d+ días/))
})

describe('pantalla v2 de ORD-POS-223 con EC-016', () => {
  const html = (cot: number | null, raw: FichaRaw = RAW) =>
    renderToStaticMarkup(createElement(FichaDecision, { f: construirFichas(raw, NOW).de('EC-016', cot), cotizacionApagada: false }))
  /** Texto visible, con los espacios duros como espacios. */
  const texto = (h: string) => h.replace(/<[^>]+>/g, '').replace(/\u00a0/g, ' ')
  const sinCot = html(null)
  const conCot = html(120)
  it('criterio 1: el resumen va arriba, antes de la primera pregunta, con el más prudente primero', () => {
    const t = texto(sinCot)
    expect(t).toContain('Pide 45 piezas a 86.33 MXN o menos cada una (con 136.51, si recuperas el IVA, caben 36), puesta en México, con flete e impuestos.')
    expect(t.indexOf('Pide 45 piezas')).toBeLessThan(t.indexOf(PREGUNTAS_FICHA.vende))
  })
  it('criterio 2: «¿Cuál es tu caso?» antes de la cuenta y, sin parámetro, primero la cuenta sin IVA', () => {
    const t = texto(sinCot)
    expect(t.indexOf('¿Cuál es tu caso?')).toBeLessThan(t.indexOf('Si no recuperas el IVA'))
    expect(t.indexOf('Si no recuperas el IVA')).toBeLessThan(t.indexOf('Si recuperas el IVA (con IVA acreditable)'))
  })
  it('criterio 3: riesgo con sujeto y la cuenta, sin cotización y con la de 120; nunca sugiere subir el tope', () => {
    expect(texto(sinCot)).toContain('El lote de prueba cuesta 3,884.85 MXN (45 piezas × 86.33, lo máximo que puedes pagar). Está dentro de lo que aceptas perder (5,000.00 MXN).')
    const corto = html(null, { ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '3000']] })
    expect(texto(corto)).toContain('El lote de prueba cuesta 3,884.85 MXN (45 piezas × 86.33, lo máximo que puedes pagar). Son 884.85 MXN más de lo que aceptas perder (3,000.00 MXN). Pide 34 piezas o negocia el precio.')
    expect(texto(conCot)).toContain('El lote de prueba cuesta 5,400.00 MXN (45 piezas × 120.00, el precio de la mejor cotización). Son 400.00 MXN más de lo que aceptas perder (5,000.00 MXN). Pide 41 piezas o negocia el precio.')
    for (const h of [sinCot, conCot, corto]) expect(texto(h)).not.toMatch(/tope de pérdida mayor|sube (tu|el) tope/)
    const holgado = html(120, { ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '7000']] })
    expect(texto(holgado)).toContain('Está dentro de lo que aceptas perder (7,000.00 MXN).')
  })
  it('criterio 4: el tope del capital va al final y aparte', () => {
    const t = texto(conCot)
    expect(t).toContain('Tope de tu capital: 219 piezas. No es lo que debes pedir; lo recomendado son las 41 del lote de prueba.')
    expect(t.indexOf('Tope de tu capital')).toBeGreaterThan(t.indexOf(PREGUNTAS_FICHA.diferencio))
    expect(conCot).toContain('class="small muted ficha-capital"')
  })
  it('criterio 6: textos nuevos y un solo «Ver la investigación»', () => {
    const t = texto(sinCot)
    expect(t).toContain('Qué cambiaría esta recomendación')
    expect(t).not.toContain('Lo cambiaría')
    expect(t).toContain('Ventas al mes del producto de referencia, no las tuyas al empezar')
    expect(t).toContain('2 de los 4 más vendidos tienen menos de 100 reseñas: cuidado, para que haya espacio hacen falta al menos 3.')
    expect(t.match(/Ver la investigación/g)).toHaveLength(1)
    expect(t).toContain('El análisis automático no encontró problemas. Ojo: no revisa calidad del proveedor, permisos ni normas.')
    expect(t).not.toContain('Nada en el filtro')
  })
  it('criterio 6: la competencia es buena señal desde el umbral de K3 (3 con pocas reseñas)', () => {
    const raw = { ...RAW, AMZ_NICHO_TOP: [...RAW.AMZ_NICHO_TOP!, nicho('EC-016', '2026-W49', 5, 'Nuevo', '12', '380')] }
    expect(texto(html(null, raw))).toContain('3 de los 5 más vendidos tienen menos de 100 reseñas: buena señal, hay espacio para un vendedor nuevo.')
  })
  it('criterio 7: los montos no se parten (MXN pegado con espacio duro y clase sin salto)', () => {
    // En las frases, espacio duro antes de MXN; en las cifras sueltas, la clase `monto` (sin salto de renglón).
    const frases = sinCot.replace(/<span class="mono monto">[^<]*<\/span>/g, '')
    expect(frases).toContain('3,884.85\u00a0MXN')
    expect(frases).not.toMatch(/\d MXN/)
    expect(sinCot).toContain('<span class="mono monto">136.51 MXN</span>')
    const css = readFileSync(path.join(__dirname, '..', 'src', 'app', 'globals.css'), 'utf8')
    expect(css).toMatch(/\.ficha-decision \.monto \{ white-space: nowrap; \}/)
    expect(css).toMatch(/\.ficha-cuentas \{ display: grid; gap: 1\.25rem; \}/)
    expect(css).toMatch(/\.ficha-pregunta h5 \{ font-size: 1\.1rem;/)
  })
})

describe('lectura y alcance', () => {
  it('AMZ_NICHO_TOP se pide en el mismo batchGet y la vista trae las fichas', () => {
    expect(ECO_LECTURA).toContain('AMZ_NICHO_TOP')
    expect(construirEco(RAW, NOW).fichas.de('EC-016', null).pagar.conIva?.costoMax).toBe(136.51)
  })
  it('el módulo no lee, no escribe ni llama a servicios externos', () => {
    const src = readFileSync(path.join(__dirname, '..', 'src', 'lib', 'radaros', 'eco-ficha.ts'), 'utf8')
    expect(src).not.toMatch(/fetch\(|readTabs|append|batchUpdate|keepa\./i)
  })
})

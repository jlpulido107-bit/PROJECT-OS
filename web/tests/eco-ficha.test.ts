import { readFileSync } from 'node:fs'
import path from 'node:path'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { FichaDecision } from '@/components/eco/ficha-decision'
import { construirEco, ECO_LECTURA } from '@/lib/radaros/eco'
import {
  competencia, construirFichas, cuentaCosto, escenariosIva, lunesSemanaIso, riesgoLote, veredictoFicha, type EntradaVeredicto, type FichaRaw,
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

describe('cuenta de DEC-ECO-008 (criterio 2)', () => {
  const c = cuentaCosto({ precio: 485.09, comision: 72.76, fba: 42.97, costoMaxDictamen: 136.51, porcentajes: PORC })
  it('con IVA usa el COSTO_MAX_MXN del dictamen sin recalcular y da cada renglón', () => {
    expect(c.conIva.costoMax).toBe(136.51)
    expect(c.conIva.renglones.map((r) => r.mxn)).toEqual([485.09, 72.76, 42.97, 72.76, 38.81, 121.27])
    expect(c.cuadra).toBe(true)
  })
  it('sin IVA: ingreso = precio ÷ 1.16, margen sobre el ingreso, costo de unos 86.33', () => {
    expect(c.sinIva.renglones[0]!.mxn).toBe(418.18)
    expect(c.sinIva.renglones[5]!.mxn).toBe(104.55)
    expect(c.sinIva.costoMax).toBe(86.33)
  })
  it('un dictamen que no cuadra con las tarifas se avisa, pero manda el dictamen', () => {
    const d = cuentaCosto({ precio: 485.09, comision: 72.76, fba: 42.97, costoMaxDictamen: 120, porcentajes: PORC })
    expect(d.cuadra).toBe(false)
    expect(d.conIva.costoMax).toBe(120)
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
    const v = veredictoFicha({ ...base, cotizacion: 120, pasaTope: true, tope: 5000 })
    expect(v.frase).toBe('Conviene por precio, pero el lote de prueba (6,142.95 MXN) pasa lo que aceptas perder (5,000.00 MXN).')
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
    expect(f).toMatchObject({ semana: '2026-W50', dias: 12, vieja: false })
  })
  it('ventas de la última semana OK de AMZ_RESUMEN y los números del ejemplo', () => {
    expect(f.vende.ventasMes).toBe(15)
    expect(f.pagar.conIva?.costoMax).toBe(136.51)
    expect(f.pagar.sinIva?.costoMax).toBe(86.33)
    expect(f.riesgo).toMatchObject({ lote: 45, costoLote: 6142.95, tope: 5000, pasaTope: true, moqMax: 219 })
    expect(f.enlace).toBe('https://github.com/x/NOTAS/blob/main/ec-016.md')
    expect(f.diferencio[0]).toMatch(/Hay espacio/)
  })
  it('con IVA_ACREDITABLE = NO el riesgo usa el costo sin IVA', () => {
    const g = construirFichas({ ...RAW, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['IVA_ACREDITABLE', 'NO']] }, NOW).de('EC-016', null)
    expect(g.pagar.conIva).toBeNull()
    expect(g.riesgo.costoLote).toBe(3884.85)
    expect(g.riesgo.tope).toBeNull()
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
  it('las seis preguntas como títulos, la semana arriba y sin códigos', () => {
    const h = html('EC-016')
    for (const p of Object.values(PREGUNTAS_FICHA)) expect(h).toContain(`<h5>${p}</h5>`)
    expect(h.indexOf('2026-W50')).toBeLessThan(h.indexOf(PREGUNTAS_FICHA.vende))
    expect(h).toContain('136.51 MXN')
    expect(h).toContain('86.33 MXN')
    expect(h).toContain('Máximo que alcanza tu capital')
    expect(h).toContain('Ver la investigación')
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

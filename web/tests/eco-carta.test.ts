import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import { abrirConAncestros } from '@/components/eco/abrir-idea'
import type { EcoResult } from '@/lib/radaros/data'
import { construirEco, type EcoRaw } from '@/lib/radaros/eco'
import { CARTA_SIN_NOMBRE, leerCarta, SEMAFORO, tarjetaCarta } from '@/lib/radaros/eco-carta'
import { construirFichas, type FichaRaw } from '@/lib/radaros/eco-ficha'
import { PATRON_CODIGO } from '@/lib/radaros/eco-semana-textos'

/** «La carta» de /eco (ORD-POS-224, DEC-ECO-021): datos ficticios, nunca red ni escritura. */
const estado = vi.hoisted(() => ({ result: null as unknown }))
vi.mock('@/lib/page-data', () => ({ privateEco: async () => ({ user: { email: 'revisor@example.com' }, result: estado.result }) }))
const { default: EcoPage } = await import('@/app/(private)/eco/page')

// 2026-W50 empieza el lunes 2026-12-07; 2026-12-19 son 12 días después. 2026-W48 queda a 26 días: datos viejos.
const NOW = Date.UTC(2026, 11, 19, 18, 0, 0)

const DICT = ['ID', 'NOMBRE', 'PRECIO_MXN', 'K1_ESTADO', 'K2_ESTADO', 'K3_ESTADO', 'K4_ESTADO', 'K5_ESTADO', 'K6_ESTADO',
  'COSTO_MAX_MXN', 'MOQ_MAX', 'VEREDICTO', 'SEMANA']
const dict = (id: string, nombre: string, semana: string, veredicto = 'LISTO_PARA_RFQ', k3 = 'OK') =>
  [id, nombre, '485.09', 'OK', 'OK', k3, 'OK', 'OK', 'OK', '136.51', '219', veredicto, semana]
const RESUMEN = ['SEMANA', 'IDEA_ID', 'ESTADO', 'DEMANDA_VENTAS_MES', 'PRECIO_MXN', 'COMISION_MXN', 'FBA_MXN']
const res = (id: string, semana: string, ventas: string) => [semana, id, 'OK', ventas, '485.09', '72.76', '42.97']

const BASE: FichaRaw = {
  AMZ_DICTAMEN: [
    DICT,
    dict('EC-016', 'Servidor de café de vidrio', '2026-W50'),
    dict('EC-018', 'Molino manual', '2026-W50'),
    dict('EC-017', 'Infusor de té', '2026-W50', 'KILL', 'FALLA'),
    dict('EC-004', 'Báscula de café', '2026-W48'),
  ],
  AMZ_RESUMEN: [RESUMEN, res('EC-016', '2026-W50', '15'), res('EC-018', '2026-W50', '200'), res('EC-004', '2026-W48', '10')],
}
const conParametros = (filas: string[][]): FichaRaw => ({
  ...BASE, PIPE_PARAMETROS: [['CLAVE', 'VALOR'], ['TOPE_PERDIDA_MXN', '5000'], ['IVA_ACREDITABLE', 'NO'], ...filas],
})
const CINCO = 'EC-016, EC-018, EC-017, EC-004, EC-005'

async function html(raw: FichaRaw) {
  const scoring = [['IDEA_ID', 'NOMBRE'], ...['EC-016', 'EC-018', 'EC-017', 'EC-004', 'EC-005'].map((id) => [id, `Idea ${id}`])]
  const vista = construirEco({ ...raw, SCORING: scoring } as EcoRaw, NOW)
  estado.result = { estado: 'ok', vista, fetchedAt: NOW } satisfies EcoResult
  return renderToStaticMarkup(await EcoPage({ searchParams: Promise.resolve({}) }))
}
/** Solo el HTML de la sección «La carta». */
const seccionCarta = (h: string) => h.slice(h.indexOf('id="carta"'), h.indexOf('id="detalles-motor"'))

describe('criterio 1: inerte sin CARTA_IDS', () => {
  it('sin CARTA_IDS, vacío o sin ningún ID válido, /eco es idéntica a la de siempre', async () => {
    const hoy = await html(conParametros([]))
    expect(hoy).not.toContain('La carta')
    expect(hoy).not.toContain('Detalles del motor')
    expect(hoy).toContain('Estado del motor')
    for (const valor of ['', '   ', ' , ,', 'hola, 16, EC-1']) expect(await html(conParametros([['CARTA_IDS', valor]]))).toBe(hoy)
    expect(await html(BASE)).not.toContain('Detalles del motor') // sin PIPE_PARAMETROS, tampoco
  })
})

describe('criterio 2: CARTA_IDS', () => {
  it('quita espacios, repetidos y lo que no es ID, y respeta el orden', () => {
    const c = leerCarta([['CLAVE', 'VALOR'], ['CARTA_IDS', ' EC-018 ,EC-016, ec-018, PRD-0003, EC-1, EC-016 ,, EC-004 ']])
    expect(c?.ids).toEqual(['EC-018', 'EC-016', 'EC-004'])
  })
  it('sin CARTA_IDS o sin IDs válidos: null', () => {
    expect(leerCarta(undefined)).toBeNull()
    expect(leerCarta([['CLAVE', 'VALOR'], ['CARTA_IDS', 'nada']])).toBeNull()
  })
  it('un ID sin dictamen tiene tarjeta, con «Sin dato» y «Faltan datos»', async () => {
    const h = seccionCarta(await html(conParametros([['CARTA_IDS', 'EC-005'], ['NOMBRE_EC-005', 'Prensa francesa']])))
    expect(h).toContain('Prensa francesa')
    expect(h.match(/Sin dato/g)).toHaveLength(3)
    expect(h).toContain('Faltan datos')
  })
})

describe('criterio 3: tarjeta con los valores de la ficha', () => {
  const raw = conParametros([['CARTA_IDS', CINCO], ['NOMBRE_EC-016', 'El servidor de café']])
  const fichas = construirFichas(raw, NOW)
  const carta = leerCarta(raw.PIPE_PARAMETROS)!

  it.each([
    ['EC-016', null], ['EC-016', 120], ['EC-016', 150], ['EC-018', 120], ['EC-017', null], ['EC-004', null], ['EC-005', null],
  ] as const)('%s con cotización %s: precio, costo máximo y pedido idénticos a la ficha', (id, cot) => {
    const f = fichas.de(id, cot)
    const t = tarjetaCarta(id, carta.nombre(id), f)
    expect(t.precio).toBe(f.precio)
    expect(t.costoMax).toBe(f.pagar.sinIva?.costoMax ?? null) // IVA_ACREDITABLE NO: decide el escenario sin IVA
    expect(t.pedido).toEqual({ piezas: f.riesgo.recomendadas, lote: f.riesgo.lote, costoLote: f.riesgo.costoLote, comoMaximo: f.riesgo.costoLote !== null && cot === null })
    expect(t.semaforo).toBe(SEMAFORO[f.veredicto.clase])
  })

  it('nombre: NOMBRE_<ID>; si no, el del dictamen; si no, nunca el ID', () => {
    expect(tarjetaCarta('EC-016', carta.nombre('EC-016'), fichas.de('EC-016', null)).nombre).toBe('El servidor de café')
    expect(tarjetaCarta('EC-018', carta.nombre('EC-018'), fichas.de('EC-018', null)).nombre).toBe('Molino manual')
    expect(tarjetaCarta('EC-005', carta.nombre('EC-005'), fichas.de('EC-005', null)).nombre).toBe(CARTA_SIN_NOMBRE)
  })

  it('en pantalla, en el orden de CARTA_IDS, con «como máximo» sin cotización', async () => {
    const h = seccionCarta(await html(raw))
    const orden = ['El servidor de café', 'Molino manual', 'Infusor de té', 'Báscula de café', CARTA_SIN_NOMBRE].map((n) => h.indexOf(n))
    expect(orden.every((x, i) => x >= 0 && (i === 0 || x > orden[i - 1]!))).toBe(true)
    const t = tarjetaCarta('EC-016', 'x', fichas.de('EC-016', null))
    expect(h).toContain(`<span class="mono monto">${t.precio!.toFixed(2)}\u00a0MXN</span>`)
    expect(h).toContain('como máximo')
    for (const e of ['Se vende en', 'Lo más que puedes pagar, por pieza puesta en Amazon', 'Primer pedido']) expect(h).toContain(e)
  })
})

describe('criterio 4: semáforo de las reglas del veredicto, siempre con texto', () => {
  const fichas = construirFichas(conParametros([]), NOW)
  const sem = (id: string, cot: number | null) => tarjetaCarta(id, null, fichas.de(id, cot)).semaforo
  it('conviene, falta la cotización, pasa el tope, no conviene y faltan datos', () => {
    expect(sem('EC-016', 50)).toMatchObject({ color: '🟢', texto: 'Conviene' })
    expect(sem('EC-016', null)).toMatchObject({ color: '🟡', texto: 'Falta la cotización' })
    expect(sem('EC-018', 50)).toMatchObject({ color: '🟡', texto: 'Conviene, pero el pedido pasa tu tope' })
    expect(sem('EC-016', 500)).toMatchObject({ color: '🔴', texto: 'No conviene' })
    expect(sem('EC-017', null)).toMatchObject({ color: '🔴', texto: 'No conviene' })
    expect(sem('EC-005', null)).toMatchObject({ color: '⚪', texto: 'Faltan datos' })
  })
  it('la clase acompaña a la frase de siempre', () => {
    expect(fichas.de('EC-016', 50).veredicto.frase).toMatch(/^Conviene: /)
    expect(fichas.de('EC-018', 50).veredicto.frase).toMatch(/pasa lo que aceptas perder/)
  })
})

describe('criterios 5 y 6: sin códigos, datos viejos, enlace y «Detalles del motor»', () => {
  it('la carta no muestra IDs ni códigos; el ID solo vive en el enlace a la ficha', async () => {
    const h = await html(conParametros([['CARTA_IDS', CINCO]]))
    const visible = seccionCarta(h).replace(/<[^>]*>/g, ' ')
    expect(visible).not.toMatch(PATRON_CODIGO)
    expect(visible).not.toMatch(/EC-\d|MOQ|COSTO_MAX|\bK[1-6]\b/)
    expect(seccionCarta(h)).toContain('href="#idea-EC-016"')
    expect(seccionCarta(h).match(/Ver la ficha completa/g)).toHaveLength(5)
    expect(visible).toContain('Precios de hace 26 días') // EC-004, de 2026-W48
    expect(visible.match(/Precios de hace/g)).toHaveLength(1)
  })
  it('con carta, lo demás va en un <details> cerrado que contiene la ficha de cada idea', async () => {
    const h = await html(conParametros([['CARTA_IDS', CINCO]]))
    expect(h.indexOf('id="carta"')).toBeLessThan(h.indexOf('id="detalles-motor"'))
    expect(h).toMatch(/<details class="section plegable-seccion" id="detalles-motor"><summary><h2>Detalles del motor<\/h2>/)
    const motor = h.slice(h.indexOf('id="detalles-motor"'))
    for (const t of ['Estado del motor', 'Ranking de ideas', 'id="idea-EC-016"']) expect(motor).toContain(t)
  })
  it('abrir una idea por el hash abre también los <details> que la contienen', () => {
    const motor = { open: false, parentElement: null } as unknown as HTMLDetailsElement
    const lista = { closest: () => motor }
    const idea = { open: false, parentElement: lista } as unknown as HTMLDetailsElement
    abrirConAncestros(idea)
    expect([idea.open, motor.open]).toEqual([true, true])
  })
})

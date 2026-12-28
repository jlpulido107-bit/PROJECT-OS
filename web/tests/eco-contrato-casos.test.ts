import { readFileSync } from 'node:fs'
import { describe, expect, it, vi } from 'vitest'
import { construirEco, type EcoRaw } from '@/lib/radaros/eco'
import { tarjetaCarta } from '@/lib/radaros/eco-carta'
import { mejorCotizacion } from '@/lib/radaros/pipeline-compras'

/**
 * Contrato de /eco con la foto del libro de casos de RADAROS (ORD-POS-231, DEC-ECO-023 inciso b). La foto es la que
 * produce el día de prueba de RADAROS, copiada sin editar (ver fixtures/README.md). Si RADAROS cambia un encabezado que
 * /eco lee, esta prueba falla en vez de romperse la página. Solo lectura: sin red ni escritura.
 */

/**
 * Columnas que pide cada lector, tomadas del código y no a mano (ORD-POS-231, H1): todos los lectores de /eco (eco.ts,
 * eco-ficha.ts, eco-carta.ts, eco-semana.ts, pipeline.ts y pipeline-tabulador.ts) leen con `leerTabla` y le pasan ahí sus
 * columnas. Se anota lo que piden y se llama a la función real, sin cambiar lo que devuelve.
 */
const lecturas = vi.hoisted(() => [] as Array<{ tab: string; columnas: readonly string[] }>)
vi.mock('@/lib/radaros/tabla', async (importOriginal) => {
  const real = await importOriginal<typeof import('@/lib/radaros/tabla')>()
  const leerTabla: typeof real.leerTabla = (tab, rows, columnas, ...resto) => {
    lecturas.push({ tab, columnas })
    return real.leerTabla(tab, rows, columnas, ...resto)
  }
  return { ...real, leerTabla }
})

interface Pestana { encabezados: unknown[]; filas: unknown[][] }
const foto = JSON.parse(readFileSync(new URL('./fixtures/libro_eco_casos.json', import.meta.url), 'utf8')) as Record<string, unknown>

/** Cada pestaña de la foto como la entrega el lector de Sheets: la fila 1 de encabezados y luego las filas. */
const raw: EcoRaw = Object.fromEntries(
  Object.entries(foto)
    .filter((e): e is [string, Pestana] => typeof e[1] === 'object' && e[1] !== null && 'encabezados' in e[1])
    .map(([tab, p]) => [tab, [p.encabezados, ...p.filas]]),
)

// Los datos de la foto son de 2026-W52, que empieza el lunes 2026-12-21: con este «ahora» no son viejos.
const NOW = Date.UTC(2026, 11, 27, 18, 0, 0)
const vista = construirEco(raw, NOW)

const CASOS = ['EC-016', 'EC-004', 'EC-018', 'EC-017', 'EC-005'] as const

/** Todos los bloques de la vista (objetos con `estado` y `tab`), con su ruta, para no olvidar ninguno. */
function bloques(o: unknown, ruta = 'vista', out: Array<{ ruta: string; estado: string; tab: string }> = []) {
  if (o === null || typeof o !== 'object' || o instanceof Map) return out
  const r = o as Record<string, unknown>
  if (typeof r.estado === 'string' && typeof r.tab === 'string') out.push({ ruta, estado: r.estado, tab: r.tab })
  for (const [k, v] of Object.entries(r)) if (k !== 'datos') bloques(v, `${ruta}.${k}`, out)
  return out
}

/** Tarjeta de la carta como la arma la página: la ficha recibe la mejor cotización del tabulador. */
function tarjeta(id: string) {
  const p = vista.pipeline.productos
  if (p.estado !== 'ok') throw new Error(`PIPE_PRODUCTOS: ${p.estado}`)
  const t = p.datos.tarjetas.find((x) => x.fila.IDEA_ID === id)
  if (!t) throw new Error(`${id} sin producto en PIPE_PRODUCTOS`)
  const mejor = mejorCotizacion(vista.tabulador.comparar(t.id, id))
  const ficha = vista.fichas.de(id, mejor?.costo.porSetMxn ?? null)
  return { ficha, carta: tarjetaCarta(id, vista.carta!.nombre(id), ficha) }
}

/** Por pestaña de `r`: los encabezados que /eco pide al construir la vista y cuáles de ellos no están en la fila 1. */
function contrato(r: EcoRaw): Record<string, { pide: string[]; faltan: string[] }> {
  lecturas.length = 0
  construirEco(r, NOW)
  return Object.fromEntries(Object.entries(r).map(([tab, filas]) => {
    const pide = [...new Set(lecturas.filter((l) => l.tab === tab).flatMap((l) => l.columnas))]
    return [tab, { pide, faltan: pide.filter((c) => !filas[0]!.includes(c)).sort() }]
  }))
}

const faltantes = (r: EcoRaw) => Object.fromEntries(Object.entries(contrato(r)).map(([tab, c]) => [tab, c.faltan]))

/**
 * Lo único escrito a mano: las columnas que /eco pide y la foto de hoy no trae. Cualquier otra que falte es un encabezado
 * que RADAROS cambió. Si una actualización de la foto trae alguna de estas, se quita de aquí.
 */
const FALTAN_HOY: Record<string, string[]> = {
  AMZ_AVISOS: [],
  AMZ_CANDIDATOS: [],
  AMZ_DICTAMEN: [],
  AMZ_NICHO_TOP: [],
  // La ficha usa VENTAS_MES solo si no hay DEMANDA_VENTAS_MES, que la foto sí trae.
  AMZ_RESUMEN: ['VENTAS_MES'],
  // Las 17 columnas de la migración §14.1 y §16.1 (las retoma ORD-POS-232).
  PIPE_COTIZACIONES: [
    'AGENTE_ADUANAL', 'CANTIDAD_COTIZADA', 'CERTIFICADO_ORIGEN', 'COSTO_ATERRIZADO_CALC_MXN', 'DTA', 'EVIDENCIA_URL',
    'FLETE_CEDIS', 'FLETE_INTERNACIONAL', 'FLETE_LOCAL_EXPORT', 'IGI_PCT', 'PAIS_ORIGEN', 'PRECIO_HISTORIAL', 'PRECIO_POR',
    'SEGURO', 'TIPO_CAMBIO', 'TIPO_CAMBIO_FECHA', 'UNIDADES_POR_SET',
  ],
  PIPE_PARAMETROS: [],
  // Sin ellas, eco-semana usa el texto de la ETAPA.
  PIPE_PRODUCTOS: ['FASE', 'SIGUIENTE_PASO'],
}

describe('contrato de /eco con la foto del libro de casos de RADAROS (ORD-POS-231)', () => {
  it('la foto trae las pestañas del día de prueba', () => {
    expect(Object.keys(raw).sort()).toEqual([
      'AMZ_AVISOS', 'AMZ_CANDIDATOS', 'AMZ_DICTAMEN', 'AMZ_NICHO_TOP', 'AMZ_RESUMEN', 'PIPE_COTIZACIONES',
      'PIPE_PARAMETROS', 'PIPE_PRODUCTOS',
    ])
  })

  it('ningún bloque queda en «columnas-faltantes»', () => {
    const todos = bloques(vista)
    expect(todos.filter((b) => b.estado === 'columnas-faltantes')).toEqual([])
    const estados = Object.fromEntries(todos.map((b) => [b.ruta, b.estado]))
    expect(estados).toEqual({
      // «ausente» se acepta: son pestañas que la foto no trae (AMZ_CORRIDAS, SCORING, UNIT_ECONOMICS,
      // ML_TRENDS_ANALISIS_AUTO, PIPE_PROVEEDORES, PIPE_EMBARQUES y PIPE_AUDITORIA).
      'vista.corridas': 'ausente',
      'vista.ranking': 'ausente',
      'vista.unitEconomics': 'ausente',
      'vista.tendencias': 'ausente',
      'vista.pipeline.proveedores': 'ausente',
      'vista.pipeline.embarques': 'ausente',
      'vista.pipeline.historial': 'ausente',
      'vista.pipeline.productos': 'ok',
      'vista.pipeline.cotizaciones': 'ok',
      'vista.pipeline.parametros.bloque': 'ok',
      'vista.tabulador.bloque': 'ok',
      'vista.semana.dictamen': 'ok',
      'vista.semana.proceso': 'ok',
      // «sin-filas» se acepta: AMZ_CANDIDATOS viene vacía en la foto (solo encabezados).
      'vista.semana.buscador': 'sin-filas',
    })
  })

  it('la foto trae los encabezados que /eco lee, salvo los que se sabe que faltan', () => {
    expect(faltantes(raw)).toEqual(FALTAN_HOY)
  })

  it.each(Object.keys(FALTAN_HOY))('%s: renombrar cualquiera de los encabezados que /eco lee rompe el contrato', (tab) => {
    const { pide, faltan } = contrato(raw)[tab]!
    const presentes = pide.filter((c) => !faltan.includes(c))
    expect(presentes.length).toBeGreaterThan(0)
    for (const col of presentes) {
      const [encabezados, ...filas] = raw[tab as keyof EcoRaw]!
      const cambiado: EcoRaw = { ...raw, [tab]: [encabezados!.map((h) => (h === col ? `${col}_X` : h)), ...filas] }
      expect(faltantes(cambiado), `${tab}.${col}`).toEqual({ ...FALTAN_HOY, [tab]: [...FALTAN_HOY[tab]!, col].sort() })
    }
  })

  it('eco-semana lee el dictamen, el proceso y los avisos de 2026-W52', () => {
    const d = vista.semana.dictamen
    if (d.estado !== 'ok') throw new Error(d.estado)
    expect(d.datos.semana).toBe('2026-W52')
    expect(d.datos.pasaron.map((p) => p.id).sort()).toEqual(['EC-016', 'EC-018'])
    expect(d.datos.porMedir.map((p) => p.id)).toEqual(['EC-017'])
    const pr = vista.semana.proceso
    if (pr.estado !== 'ok') throw new Error(pr.estado)
    expect(pr.datos.map((e) => e.ideaId).sort()).toEqual(['EC-004', 'EC-005', 'EC-016', 'EC-017', 'EC-018'])
    expect(vista.semana.pendientes.length).toBeGreaterThan(0)
  })

  it('el tabulador lee PIPE_COTIZACIONES, pero le faltan las columnas §14.1 y no da costo por set', () => {
    // La foto no trae las columnas de la migración (§14.1 y §16.1) ni IVA_ACREDITABLE en PIPE_PARAMETROS.
    expect(vista.tabulador.migracion?.faltan).toEqual(expect.arrayContaining(['UNIDADES_POR_SET', 'CANTIDAD_COTIZADA', 'FLETE_CEDIS', 'PRECIO_POR']))
    expect(vista.tabulador.cotizaciones.map((c) => c.COTIZACION_ID)).toEqual(['CQ-004-1', 'CQ-018-1', 'CQ-018-2', 'CQ-005-1'])
    for (const [pp, id] of [['PP-004', 'EC-004'], ['PP-018', 'EC-018'], ['PP-005', 'EC-005']] as const) {
      const cmp = vista.tabulador.comparar(pp, id)
      expect(cmp.filas.length).toBeGreaterThan(0)
      expect(mejorCotizacion(cmp)).toBeNull()
    }
  })

  it('la carta trae los cinco casos con los nombres de RADAROS', () => {
    expect(vista.carta?.ids).toEqual([...CASOS])
    expect(CASOS.map((id) => tarjeta(id).carta.nombre)).toEqual([
      'Servidor de café de acero 1 L', 'Jarra de vidrio para té frío', 'Kit de espresso con tamper', 'Tetera de hierro fundido',
      'Taza dosificadora de café',
    ])
  })

  it('el costo máximo de la ficha es el COSTO_MAX_MXN del dictamen', () => {
    const p = foto.AMZ_DICTAMEN as Pestana
    const i = p.encabezados.indexOf('COSTO_MAX_MXN')
    expect(i).toBeGreaterThanOrEqual(0)
    for (const fila of p.filas) expect(tarjeta(String(fila[0])).ficha.pagar.conIva?.costoMax).toBe(fila[i])
  })

  it.each([
    ['EC-016', 'sinCosto', '🟡', 'Falta la cotización', 450, 54.95],
    ['EC-004', 'kill', '🔴', 'No conviene', 300, 19.97],
    // EC-018 tiene una cotización ELEGIDA, pero el 🟡 se debe a las columnas §14.1 que le faltan a PIPE_COTIZACIONES
    // en la foto (UNIDADES_POR_SET, CANTIDAD_COTIZADA, FLETE_CEDIS…): el tabulador no da costo por set. Lo retoma ORD-POS-232.
    ['EC-018', 'sinCosto', '🟡', 'Falta la cotización', 700, 106.59],
    ['EC-017', 'sinCosto', '🟡', 'Falta la cotización', 520, 68.61],
    ['EC-005', 'kill', '🔴', 'No conviene', 400, 56.62],
  ] as const)('%s: ficha %s y semáforo %s «%s» de hoy', (id, clase, color, texto, precio, costoMax) => {
    const { ficha, carta } = tarjeta(id)
    expect(ficha.veredicto.clase).toBe(clase)
    expect(carta.semaforo).toMatchObject({ color, texto })
    expect(carta.precio).toBe(precio)
    expect(carta.costoMax).toBe(costoMax)
    expect(carta.diasViejos).toBeNull()
  })
})

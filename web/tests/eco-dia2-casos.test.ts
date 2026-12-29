import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { OperationError } from '@/lib/operations/errors'
import { construirEco, type EcoRaw } from '@/lib/radaros/eco'
import { tarjetaCarta } from '@/lib/radaros/eco-carta'
import { COLUMNAS_EMBARQUES, COLUMNAS_PROVEEDORES } from '@/lib/radaros/pipeline'
import { construirBandeja } from '@/lib/radaros/pipeline-bandeja'
import { mejorCotizacion } from '@/lib/radaros/pipeline-compras'
import { COLUMNAS_AUDITORIA, EcoPipelineWriteService } from '@/lib/radaros/pipeline-escritura-service'
import { InMemoryEcoStore, type Celda } from '@/lib/radaros/pipeline-escritura-store'
import { parseBandejaConfirmar, parseEco, parseIdRuta, parseMover } from '@/lib/radaros/pipeline-escritura-validacion'
import { COLUMNAS_MIGRACION_COTIZACIONES, veredicto } from '@/lib/radaros/pipeline-tabulador'

/**
 * Día 2 del día de prueba de ECO del lado del dashboard (ORD-POS-237, POS-085; DEC-ECO-023 incisos d y f). Sustituye a
 * ORD-POS-236. Solo pruebas y fixtures: no cambia web/src. Las dos fotos de RADAROS se copian sin editar (fixtures/README.md).
 * Sin red ni hojas reales: el servicio escribe en el libro en memoria de eco-pipeline-escritura.test.ts (InMemoryEcoStore).
 * Todo es ficticio: productos, proveedores y cotizaciones del día de prueba.
 */

interface Pestana { encabezados: unknown[]; filas: unknown[][] }
const leer = (archivo: string) => JSON.parse(readFileSync(new URL(`./fixtures/${archivo}`, import.meta.url), 'utf8')) as Record<string, unknown>
const FOTO1 = leer('libro_eco_casos.json')
const FOTO2 = leer('libro_eco_casos_dia2.json')
const EJEMPLO = (leer('cotizacion_ejemplo.json').PIPE_COTIZACIONES ?? {}) as Record<string, Celda>

/** Cada pestaña de una foto como la entrega el lector de Sheets: la fila 1 de encabezados y luego las filas. */
const aRaw = (foto: Record<string, unknown>): EcoRaw => Object.fromEntries(
  Object.entries(foto)
    .filter((e): e is [string, Pestana] => typeof e[1] === 'object' && e[1] !== null && 'encabezados' in e[1])
    .map(([tab, p]) => [tab, [p.encabezados, ...p.filas]]),
)
const RAW1 = aRaw(FOTO1)
const RAW2 = aRaw(FOTO2)

// Los datos de las fotos son de 2026-W52 (lunes 2026-12-21). Mismo «ahora» que eco-contrato-casos.test.ts.
const NOW = Date.UTC(2026, 11, 27, 18, 0, 0)
const CASOS = ['EC-016', 'EC-004', 'EC-018', 'EC-017', 'EC-005'] as const
const OTROS = ['EC-004', 'EC-018', 'EC-017', 'EC-005'] as const
/** COSTO_MAX_MXN de EC-016 en AMZ_DICTAMEN del día 2 (101.5 = 450 × 0.37 − 65, según RADAROS 4fb54f3). */
const COSTO_MAX_EC016 = 101.5

/** Todos los bloques de la vista (objetos con `estado` y `tab`), como en eco-contrato-casos.test.ts. */
function bloques(o: unknown, out: Array<{ estado: string; tab: string }> = []) {
  if (o === null || typeof o !== 'object' || o instanceof Map) return out
  const r = o as Record<string, unknown>
  if (typeof r.estado === 'string' && typeof r.tab === 'string') out.push({ estado: r.estado, tab: r.tab })
  for (const [k, v] of Object.entries(r)) if (k !== 'datos') bloques(v, out)
  return out
}

/** Ficha y tarjeta de la carta como las arma la página: la ficha recibe la mejor cotización del tabulador. */
function tarjeta(vista: ReturnType<typeof construirEco>, id: string) {
  const p = vista.pipeline.productos
  if (p.estado !== 'ok') throw new Error(`PIPE_PRODUCTOS: ${p.estado}`)
  const t = p.datos.tarjetas.find((x) => x.fila.IDEA_ID === id)
  if (!t) throw new Error(`${id} sin producto en PIPE_PRODUCTOS`)
  const mejor = mejorCotizacion(vista.tabulador.comparar(t.id, id))
  const ficha = vista.fichas.de(id, mejor?.costo.porSetMxn ?? null)
  return { ficha, carta: tarjetaCarta(id, vista.carta!.nombre(id), ficha), mejor }
}
const resumen = (vista: ReturnType<typeof construirEco>, id: string) => {
  const { ficha, carta } = tarjeta(vista, id)
  return { clase: ficha.veredicto.clase, semaforo: carta.semaforo, precio: carta.precio, costoMax: carta.costoMax }
}

/* ------------------------------ Libro en memoria para el servicio ------------------------------ */

const enCelda = (v: unknown): Celda => (typeof v === 'number' ? v : v == null ? '' : String(v))
/** Encabezado de PIPE_COTIZACIONES de la foto más las columnas §14.1 y §16.1 (migración agregada en memoria, en su orden). */
const COT_HDR = [...(FOTO2.PIPE_COTIZACIONES as Pestana).encabezados.map(String), ...COLUMNAS_MIGRACION_COTIZACIONES]
const filaCot = (r: Record<string, Celda>) => COT_HDR.map((c) => r[c] ?? '')
const objeto = (p: Pestana, f: unknown[]): Record<string, Celda> => Object.fromEntries(p.encabezados.map((h, i) => [String(h), enCelda(f[i])]))

/**
 * PIPE_PROVEEDORES no viene en la foto: se agregan en memoria los tres proveedores ficticios que citan sus cotizaciones
 * (PRV-PRUEBA-01 a 03), ACTIVOS. Son IDs del día de prueba, que la validación de la API (PRV-NNNN) no admitiría.
 */
const PROVEEDORES = [[...COLUMNAS_PROVEEDORES], ...['PRV-PRUEBA-01', 'PRV-PRUEBA-02', 'PRV-PRUEBA-03'].map((id) =>
  COLUMNAS_PROVEEDORES.map((c) => ({ PROVEEDOR_ID: id, NOMBRE: `Proveedor ficticio ${id.slice(-2)}`, CANAL: 'ALIBABA', PAIS: 'CN', ESTADO: 'ACTIVO', VERSION: 1 } as Record<string, Celda>)[c] ?? ''))]

/**
 * Libro del día 2 para el servicio de escritura. PIPE_PRODUCTOS y PIPE_COTIZACIONES salen de la foto (con la migración
 * §14.1 en memoria). CQ-016-1 se siembra SOLICITADA, solo con lo de la solicitud (IDs, FECHA_SOLICITUD, NOTAS, CREADO):
 * la respuesta entra después por `editarCotizacion`.
 */
function libroDia2() {
  const pc = FOTO2.PIPE_COTIZACIONES as Pestana
  const cots = pc.filas.map((f) => objeto(pc, f)).map((r): Record<string, Celda> => r.COTIZACION_ID === 'CQ-016-1'
    ? { COTIZACION_ID: r.COTIZACION_ID, PRODUCTO_ID: r.PRODUCTO_ID, PROVEEDOR_ID: r.PROVEEDOR_ID, ESTADO: 'SOLICITADA', FECHA_SOLICITUD: r.FECHA_SOLICITUD,
        MUESTRA_ESTADO: 'NO_PEDIDA', NOTAS: r.NOTAS, CREADO: r.CREADO, ACTUALIZADO: r.CREADO, VERSION: 1 } as Record<string, Celda>
    : r)
  const pp = FOTO2.PIPE_PRODUCTOS as Pestana
  return {
    PIPE_PRODUCTOS: [pp.encabezados.map(String), ...pp.filas.map((f) => f.map(enCelda))],
    PIPE_PROVEEDORES: PROVEEDORES,
    PIPE_COTIZACIONES: [COT_HDR, ...cots.map(filaCot)],
    PIPE_EMBARQUES: [[...COLUMNAS_EMBARQUES]],
    PIPE_AUDITORIA: [[...COLUMNAS_AUDITORIA]],
  }
}

let seq = 0
const rid = () => `00000000-0000-4000-8237-${String(++seq).padStart(12, '0')}`
const CTX = { actor: 'dueno@example.com' }
// 2026-12-27 12:00 en Mérida: después de FECHA_RECIBIDA (2026-12-22), que no puede quedar en el futuro.
const servicio = (s: InMemoryEcoStore) => new EcoPipelineWriteService(s, { clock: () => new Date(NOW), randomHex: () => 'abcd1234' })
const registro = (s: InMemoryEcoStore, tab: string, id: string): Record<string, unknown> => {
  const [h, ...rows] = s.snapshot()[tab]!
  const row = rows.find((r) => r[0] === id)
  return row ? Object.fromEntries(h!.map((c, i) => [String(c), row[i] ?? ''])) : {}
}
async function codigo(p: Promise<unknown> | (() => unknown)) {
  const e = await (typeof p === 'function' ? Promise.resolve().then(p) : p).catch((x: unknown) => x)
  expect(e).toBeInstanceOf(OperationError)
  return { code: (e as OperationError).code, status: (e as OperationError).status }
}

/**
 * Cuerpo de «Recibir» de CQ-016-1, en las claves de la API. De cotizacion_ejemplo.json: ESTADO RECIBIDA, FECHA_RECIBIDA,
 * MONEDA MXN, MOQ 100, INCOTERM DDP y COSTO_ATERRIZADO_MXN 130. El JSON no trae PRECIO_UNIT ni PLAZO_PRODUCCION_DIAS
 * (ORD-POS-236 se detuvo por eso): los demás valores son FICTICIOS, puestos solo para esta prueba (ORD-POS-237, Contexto).
 */
const CUERPO_RECIBIR = {
  // — del JSON —
  estado: EJEMPLO.ESTADO, // RECIBIDA
  fechaRecibida: EJEMPLO.FECHA_RECIBIDA, // 2026-12-22
  moneda: EJEMPLO.MONEDA, // MXN
  moq: EJEMPLO.MOQ, // 100
  incoterm: EJEMPLO.INCOTERM, // DDP
  costoAterrizadoMxn: EJEMPLO.COSTO_ATERRIZADO_MXN, // 130 (capturado; el tabulador calcula el suyo aparte)
  notas: EJEMPLO.NOTAS, // «cotización ficticia»
  // — ficticios (ORD-POS-237) —
  precioUnit: 130, // ficticio: igual al costo aterrizado del JSON, porque en DDP no hay más componentes
  precioPor: 'PIEZA', // ficticio
  unidadesPorSet: 1, // ficticio: una pieza por set
  cantidadCotizada: 100, // ficticio: el MOQ del JSON
  plazoProduccionDias: 20, // ficticio
  fleteLocalExport: 0, fleteInternacional: 0, seguro: 0, // ficticios: DDP, ya incluidos
  igiPct: 0, dta: 0, agenteAduanal: 0, // ficticios: DDP, ya pagados por el proveedor
  fleteCedis: 0, // valor neutro: 0 = «incluye entrega en CEDIS» (sin él, el tabulador lo deja «Por confirmar»)
}

/** Recibe CQ-016-1 por el servicio con el cuerpo validado por parseEco; devuelve el store y el resultado. */
async function recibirCq016() {
  const s = new InMemoryEcoStore('LIBRO_RADAROS_SINTETICO_DIA2', libroDia2())
  const cmd = parseEco('eco.cotizacion.editar', { requestId: rid(), expectedVersion: 1, ...CUERPO_RECIBIR })
  const r = await servicio(s).editarCotizacion('CQ-016-1', cmd, CTX)
  return { s, r }
}

/**
 * Vista de /eco con la foto del día 2 más lo que el servicio escribió: PIPE_COTIZACIONES y PIPE_PROVEEDORES del libro en
 * memoria e IVA_ACREDITABLE = SI en PIPE_PARAMETROS (agregado en memoria, ficticio): con IVA acreditable el costo máximo
 * de la ficha es el del dictamen, sin recalcular (eco-ficha.ts, cuentaCosto).
 */
function vistaConServicio(s: InMemoryEcoStore) {
  const snap = s.snapshot()
  const raw: EcoRaw = {
    ...RAW2,
    PIPE_COTIZACIONES: snap.PIPE_COTIZACIONES,
    PIPE_PROVEEDORES: snap.PIPE_PROVEEDORES,
    PIPE_PARAMETROS: [...RAW2.PIPE_PARAMETROS!, ['IVA_ACREDITABLE', 'SI']],
  }
  return construirEco(raw, NOW)
}

/* ---------------------------------------- Criterio 1 ---------------------------------------- */

describe('criterio 1: las fotos del día 2 se copian de RADAROS 4fb54f3 sin editar', () => {
  it('cotizacion_ejemplo.json trae CQ-016-1 sin PRECIO_UNIT ni PLAZO_PRODUCCION_DIAS', () => {
    expect(EJEMPLO).toMatchObject({
      COTIZACION_ID: 'CQ-016-1', PRODUCTO_ID: 'PP-016', PROVEEDOR_ID: 'PRV-PRUEBA-01', ESTADO: 'RECIBIDA', MONEDA: 'MXN',
      INCOTERM: 'DDP', MOQ: 100, COSTO_ATERRIZADO_MXN: 130, PRECIO_UNIT: '', PLAZO_PRODUCCION_DIAS: '',
    })
    // Mismas columnas y en el mismo orden que PIPE_COTIZACIONES de la foto.
    expect(Object.keys(EJEMPLO)).toEqual((FOTO2.PIPE_COTIZACIONES as Pestana).encabezados)
  })

  it('libro_eco_casos_dia2.json es la del día 1 más CQ-016-1, con EC-016 en KILL por K2', () => {
    expect(FOTO2.ORDEN).toBe('ORD-ECO-075')
    expect(Object.keys(RAW2).sort()).toEqual(Object.keys(RAW1).sort())
    const ids = (r: EcoRaw) => r.PIPE_COTIZACIONES!.slice(1).map((f) => f[0])
    expect(ids(RAW2)).toEqual([...ids(RAW1), 'CQ-016-1'])
    const d = FOTO2.AMZ_DICTAMEN as Pestana
    const ec016 = objeto(d, d.filas.find((f) => f[0] === 'EC-016')!)
    expect(ec016).toMatchObject({ VEREDICTO: 'KILL', K2_ESTADO: 'FALLA', COSTO_MAX_MXN: COSTO_MAX_EC016 })
    const d1 = FOTO1.AMZ_DICTAMEN as Pestana
    expect(objeto(d1, d1.filas.find((f) => f[0] === 'EC-016')!).VEREDICTO).toBe('LISTO_PARA_RFQ')
  })
})

/* ---------------------------------------- Criterio 2 ---------------------------------------- */

describe('criterio 2: CQ-016-1 entra por el servicio de escritura', () => {
  it('se siembra SOLICITADA y editarCotizacion la deja RECIBIDA con los valores del cuerpo', async () => {
    const antes = new InMemoryEcoStore('LIBRO_RADAROS_SINTETICO_DIA2', libroDia2())
    expect(registro(antes, 'PIPE_COTIZACIONES', 'CQ-016-1')).toMatchObject({ ESTADO: 'SOLICITADA', PRECIO_UNIT: '', VERSION: 1 })

    const { s, r } = await recibirCq016()
    expect(r).toMatchObject({ operacion: 'eco.cotizacion.editar', id: 'CQ-016-1', version: 2, repetida: false })
    expect(registro(s, 'PIPE_COTIZACIONES', 'CQ-016-1')).toMatchObject({
      COTIZACION_ID: 'CQ-016-1', PRODUCTO_ID: 'PP-016', PROVEEDOR_ID: 'PRV-PRUEBA-01', ESTADO: 'RECIBIDA',
      FECHA_RECIBIDA: '2026-12-22', MONEDA: 'MXN', MOQ: 100, INCOTERM: 'DDP', COSTO_ATERRIZADO_MXN: 130,
      PRECIO_UNIT: 130, PRECIO_POR: 'PIEZA', UNIDADES_POR_SET: 1, CANTIDAD_COTIZADA: 100, PLAZO_PRODUCCION_DIAS: 20,
      FLETE_LOCAL_EXPORT: 0, FLETE_INTERNACIONAL: 0, SEGURO: 0, IGI_PCT: 0, DTA: 0, AGENTE_ADUANAL: 0, FLETE_CEDIS: 0,
      VERSION: 2,
    })
    // Queda auditada en PIPE_AUDITORIA, como toda escritura del servicio.
    expect(s.snapshot().PIPE_AUDITORIA!.length).toBeGreaterThan(1)
    // Las demás cotizaciones no cambian.
    const sin = (rows: unknown[][]) => rows.filter((f) => f[0] !== 'CQ-016-1')
    expect(sin(s.snapshot().PIPE_COTIZACIONES!)).toEqual(sin(libroDia2().PIPE_COTIZACIONES))
  })

  it('la bandeja y la API rechazan los IDs del día de prueba (422 validacion; en la ruta, 404)', async () => {
    // La orden pedía 400 por un error de redacción. El comportamiento correcto del sistema es 422 (errors.ts) y el
    // propietario lo aceptó el 2026-12-29 en POS · Ideas.
    const alta = { requestId: rid(), productoId: 'PP-016', proveedorId: 'PRV-PRUEBA-01', precioPor: 'PIEZA' }
    for (const op of ['eco.bandeja.cotizacion', 'eco.cotizacion.crear'] as const) {
      expect(await codigo(() => parseEco(op, alta)), op).toEqual({ code: 'validacion', status: 422 })
    }
    expect(await codigo(() => parseBandejaConfirmar({ tipo: 'COTIZACION', ...alta }))).toEqual({ code: 'validacion', status: 422 })
    // Un ID de ruta que no es COT-NNNN se trata como inexistente.
    expect((await codigo(() => parseIdRuta('COT', 'CQ-016-1'))).code).toBe('registro-inexistente')
  })
})

/* ---------------------------------------- Criterio 3 ---------------------------------------- */

describe('criterio 3: con CQ-016-1, el tabulador dice que EC-016 no cumple', () => {
  it('costo por set 130 MXN > 101.5 del dictamen; la bandeja dice lo mismo', async () => {
    const { s } = await recibirCq016()
    const vista = vistaConServicio(s)
    const cmp = vista.tabulador.comparar('PP-016', 'EC-016')
    expect(cmp.costoMaximo).toMatchObject({ mxn: COSTO_MAX_EC016, fuente: 'DICTAMEN', semanaDictamen: '2026-W52' })
    const f = cmp.filas.find((x) => x.id === 'CQ-016-1')!
    // De dónde sale: DDP solo suma mercancía y flete al CEDIS. Mercancía = PRECIO_UNIT 130 × CANTIDAD_COTIZADA 100 =
    // 13 000 MXN; FLETE_CEDIS 0. Total 13 000 ÷ (100 piezas ÷ 1 pieza por set) = 130 MXN por set. 130 − 101.5 = 28.5.
    expect(f.costo.porConfirmar).toEqual([])
    expect(f.costo.totalMxn).toBe(13_000)
    expect(f.costo.porSetMxn).toBe(130)
    expect(f.costo.porSetMxn!).toBeGreaterThan(COSTO_MAX_EC016)
    expect(f.diferenciaMxn).toBeCloseTo(28.5, 10)
    expect(veredicto(f.diferenciaMxn)).toBe('No cumple por 28.50 MXN')
    expect(mejorCotizacion(cmp)?.id).toBe('CQ-016-1')

    // Vista de lectura de la bandeja (/eco/cotizaciones): CQ-016-1 en «listas», con el mismo costo y veredicto.
    const b = construirBandeja(vista.pipeline, vista.tabulador)
    const t = b.listas.find((x) => x.id === 'CQ-016-1')
    expect(t, JSON.stringify(b.porCompletar.map((x) => [x.id, x.faltan]))).toBeDefined()
    expect(t!.fuenteMaximo).toBe('DICTAMEN')
    expect(t!.comparada?.costo.porSetMxn).toBe(130)
    expect(veredicto(t!.comparada!.diferenciaMxn)).toBe('No cumple por 28.50 MXN')
  })
})

/* ---------------------------------------- Criterio 4 ---------------------------------------- */

describe('criterio 4: con la foto del día 2, /eco muestra EC-016 como KILL', () => {
  const vista1 = construirEco(RAW1, NOW)
  const vista2 = construirEco(RAW2, NOW)

  it('ningún bloque queda en «columnas-faltantes», con la foto sola ni con la cotización del servicio', async () => {
    expect(bloques(vista2).filter((b) => b.estado === 'columnas-faltantes')).toEqual([])
    const { s } = await recibirCq016()
    expect(bloques(vistaConServicio(s)).filter((b) => b.estado === 'columnas-faltantes')).toEqual([])
  })

  it('EC-016: del 🟡 «Falta la cotización» del día 1 al 🔴 «No conviene» (ficha kill) del día 2', async () => {
    expect(resumen(vista1, 'EC-016')).toMatchObject({ clase: 'sinCosto', semaforo: { color: '🟡', texto: 'Falta la cotización' } })
    expect(resumen(vista2, 'EC-016')).toMatchObject({ clase: 'kill', semaforo: { color: '🔴', texto: 'No conviene' }, precio: 450 })
    const { s } = await recibirCq016()
    const conServicio = tarjeta(vistaConServicio(s), 'EC-016')
    expect(conServicio.ficha.veredicto.clase).toBe('kill')
    expect(conServicio.carta.semaforo).toMatchObject({ color: '🔴', texto: 'No conviene' })
    expect(conServicio.ficha.pagar.conIva?.costoMax).toBe(COSTO_MAX_EC016)
  })

  it.each(OTROS)('%s queda como en el día 1', (id) => {
    expect(resumen(vista2, id)).toEqual(resumen(vista1, id))
  })

  it('la carta sigue con los cinco casos', () => {
    expect(vista2.carta?.ids).toEqual([...CASOS])
  })
})

/* ---------------------------------------- Criterio 5 ---------------------------------------- */

describe('criterio 5: EC-018 (PP-018) llega a EN_VENTA siguiendo los pasos', () => {
  const mover = (s: InMemoryEcoStore, id: string, desde: string, a: string, version: number) =>
    servicio(s).moverProducto(id, parseMover({ requestId: rid(), expectedVersion: version, expectedEtapa: desde, etapa: a }), CTX)

  it('con la muestra PEDIDA da 409; tras APROBADA por el servicio, pasa a EN_VENTA', async () => {
    const s = new InMemoryEcoStore('LIBRO_RADAROS_SINTETICO_DIA2', libroDia2())
    expect(registro(s, 'PIPE_PRODUCTOS', 'PP-018')).toMatchObject({ ETAPA: 'MUESTRA', PROVEEDOR_ELEGIDO_ID: 'PRV-PRUEBA-02', VERSION: 1 })
    expect(registro(s, 'PIPE_COTIZACIONES', 'CQ-018-1')).toMatchObject({ ESTADO: 'ELEGIDA', PROVEEDOR_ID: 'PRV-PRUEBA-02', MUESTRA_ESTADO: 'PEDIDA' })

    const antes = s.snapshot()
    expect(await codigo(mover(s, 'PP-018', 'MUESTRA', 'EN_VENTA', 1))).toEqual({ code: 'requisito-faltante', status: 409 })
    expect(s.snapshot()).toEqual(antes)

    const cmd = parseEco('eco.cotizacion.editar', { requestId: rid(), expectedVersion: 1, muestraEstado: 'APROBADA' })
    await servicio(s).editarCotizacion('CQ-018-1', cmd, CTX)
    expect(registro(s, 'PIPE_COTIZACIONES', 'CQ-018-1')).toMatchObject({ ESTADO: 'ELEGIDA', MUESTRA_ESTADO: 'APROBADA', VERSION: 2 })

    const r = await mover(s, 'PP-018', 'MUESTRA', 'EN_VENTA', 1)
    expect(r).toMatchObject({ operacion: 'eco.producto.mover', id: 'PP-018', version: 2 })
    expect(registro(s, 'PIPE_PRODUCTOS', 'PP-018')).toMatchObject({ ETAPA: 'EN_VENTA', VERSION: 2 })
  })

  it('un salto (PP-004 de COTIZANDO a EN_VENTA) se rechaza con 422 transicion-no-permitida y no escribe', async () => {
    const s = new InMemoryEcoStore('LIBRO_RADAROS_SINTETICO_DIA2', libroDia2())
    expect(registro(s, 'PIPE_PRODUCTOS', 'PP-004')).toMatchObject({ ETAPA: 'COTIZANDO', VERSION: 1 })
    const antes = s.snapshot()
    // La orden pedía 409 por un error de redacción. El comportamiento correcto del sistema es 422 (errors.ts) y el
    // propietario lo aceptó el 2026-12-29 en POS · Ideas.
    expect(await codigo(mover(s, 'PP-004', 'COTIZANDO', 'EN_VENTA', 1))).toEqual({ code: 'transicion-no-permitida', status: 422 })
    expect(s.snapshot()).toEqual(antes)
  })
})

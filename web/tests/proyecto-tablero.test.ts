import { existsSync, readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import { ListaTareas } from '@/components/proyecto/lista-tareas'
import { Tablero } from '@/components/proyecto/tablero'
import { buildFixtureTabs } from '@/lib/fixtures'
import { resumenOrdenes } from '@/lib/ordenes'
import { listaProyecto } from '@/lib/proyecto-espacio'
import {
  accionDeOrden, COLUMNAS, columnaDeTarea, estadoMasAtrasado, iniciales, listoTodas, tableroProyecto, type ColumnaId,
} from '@/lib/proyecto-tablero'
import { TAB_HEADERS, type TabName } from '@/lib/schema'
import { buildDataset } from '@/lib/table'
import type { RawTabs } from '@/lib/types'

/** Tablero del espacio de proyecto (ORD-POS-235): asignación de columnas, «Te toca a ti», tarjetas y solo lectura. */

const estado = vi.hoisted(() => ({ data: null as unknown }))
vi.mock('@/lib/page-data', () => ({ privateData: async () => ({ user: { email: 'lector@example.com' }, result: { ok: true, data: estado.data } }) }))
vi.mock('@/components/operations/write-access', () => ({ writeAccess: () => ({ allowed: false }) }))
vi.mock('next/navigation', () => ({ notFound: () => { throw new Error('notFound') }, useRouter: () => ({ refresh: () => undefined }) }))
vi.mock('@/lib/dates', async (orig) => ({ ...(await orig<typeof import('@/lib/dates')>()), todayInMerida: () => '2026-12-27' }))

const HOY = '2026-12-27'
type Row = Record<string, string>

function ds(rows: Partial<Record<TabName, Row[]>>, sin: TabName[] = []) {
  const raw: RawTabs = {}
  for (const tab of Object.keys(TAB_HEADERS) as TabName[]) {
    if (sin.includes(tab)) continue
    const headers = TAB_HEADERS[tab] as readonly string[]
    raw[tab] = [[...headers], ...(rows[tab] ?? []).map((r) => headers.map((h) => r[h] ?? ''))]
  }
  return buildDataset(raw, { source: 'fixtures', fetchedAt: 0 })
}
// RESPONSABLE «Claude» por defecto: así la tarea no es del propietario salvo que la prueba lo pida.
const tarea = (id: string, extra: Row = {}): Row => ({ TAREA_ID: id, PROYECTO_ID: 'ECO', TITULO: `Tarea ${id}`, ESTADO: 'PENDIENTE', RESPONSABLE: 'Claude', ...extra })
const orden = (id: string, tareaId: string, extra: Row = {}): Row => ({ ORDEN_ID: id, PROYECTO_ID: 'ECO', TAREA_ID: tareaId, TITULO: `Orden ${id}`, ESTADO: 'ENVIADA', RIESGO: 'BAJO', ...extra })

/** Columna de una tarea con sus órdenes, por la función pura. */
function col(t: Row, ordenes: Row[] = []): ColumnaId {
  const d = ds({ TAREAS: [t], ORDENES_CODEX: ordenes })
  return columnaDeTarea(d.tareas[0]!, d.ordenes, 'ECO')
}
const ids = (t: ReturnType<typeof tableroProyecto>, c: ColumnaId) => t.columnas.find((x) => x.id === c)!.tarjetas.map((x) => x.id)

describe('asignación de columnas: estados de tarea', () => {
  it.each([
    ['PENDIENTE', 'por-hacer'],
    ['', 'por-hacer'],
    ['OTRO_ESTADO', 'por-hacer'],
    ['EN_PROGRESO', 'en-curso'],
    ['BLOQUEADO', 'bloqueadas'],
    ['COMPLETADO', 'listo'],
    ['CANCELADO', 'listo'],
  ] as const)('ESTADO %s → %s', (e, c) => {
    expect(col(tarea('T1', { ESTADO: e }))).toBe(c)
  })

  it('BLOQUEO escrito → Bloqueadas, con estado abierto o sin estado; cerrada sigue en Listo', () => {
    expect(col(tarea('T1', { BLOQUEO: 'Espera acceso' }))).toBe('bloqueadas')
    expect(col(tarea('T1', { ESTADO: 'EN_PROGRESO', BLOQUEO: 'Espera acceso' }))).toBe('bloqueadas')
    expect(col(tarea('T1', { ESTADO: '', BLOQUEO: 'Espera acceso' }))).toBe('bloqueadas')
    expect(col(tarea('T1', { ESTADO: 'COMPLETADO', BLOQUEO: 'Viejo' }))).toBe('listo')
  })
})

describe('asignación de columnas: estados de orden', () => {
  it.each([
    ['BORRADOR', 'te-toca'],
    ['APROBADA', 'te-toca'],
    ['ENVIADA', 'en-curso'],
    ['PR_ABIERTO', 'en-revision'],
    ['REVISADA', 'te-toca'],
    ['CERRADA', 'por-hacer'],
    ['CANCELADA', 'por-hacer'],
    ['INVENTADO', 'por-hacer'],
  ] as const)('orden %s en una tarea PENDIENTE → %s', (e, c) => {
    expect(col(tarea('T1'), [orden('ORD-ECO-001', 'T1', { ESTADO: e })])).toBe(c)
  })

  it('una orden «tu-turno» de otro proyecto no lleva la tarea a Te toca (igual que /ordenes por proyecto)', () => {
    expect(col(tarea('T1'), [orden('ORD-POS-001', 'T1', { PROYECTO_ID: 'POS', ESTADO: 'BORRADOR' })])).toBe('por-hacer')
  })

  it('bloqueo gana a PR_ABIERTO y PR_ABIERTO gana a EN_PROGRESO y a ENVIADA', () => {
    expect(col(tarea('T1', { BLOQUEO: 'x' }), [orden('ORD-ECO-001', 'T1', { ESTADO: 'PR_ABIERTO' })])).toBe('bloqueadas')
    expect(col(tarea('T1', { ESTADO: 'EN_PROGRESO' }), [
      orden('ORD-ECO-001', 'T1', { ESTADO: 'PR_ABIERTO' }), orden('ORD-ECO-002', 'T1', { ESTADO: 'ENVIADA' }),
    ])).toBe('en-revision')
  })
})

describe('prioridad de «Te toca a ti» sobre las demás', () => {
  it('una orden BORRADOR o REVISADA gana a Listo, Bloqueadas, En revisión y En curso', () => {
    const tuya = orden('ORD-ECO-009', 'T1', { ESTADO: 'REVISADA' })
    expect(col(tarea('T1', { ESTADO: 'COMPLETADO' }), [tuya])).toBe('te-toca')
    expect(col(tarea('T1', { BLOQUEO: 'x' }), [tuya])).toBe('te-toca')
    expect(col(tarea('T1', { ESTADO: 'EN_PROGRESO' }), [orden('ORD-ECO-001', 'T1', { ESTADO: 'PR_ABIERTO' }), tuya])).toBe('te-toca')
  })

  it('tarea abierta del propietario (RESPONSABLE que no es un agente) → Te toca, aunque esté bloqueada o en curso', () => {
    expect(col(tarea('T1', { RESPONSABLE: 'Persona demo' }))).toBe('te-toca')
    expect(col(tarea('T1', { RESPONSABLE: 'Persona demo', BLOQUEO: 'x' }))).toBe('te-toca')
    expect(col(tarea('T1', { RESPONSABLE: 'Persona demo', ESTADO: 'EN_PROGRESO' }))).toBe('te-toca')
  })

  it('no son del propietario: cerradas, sin RESPONSABLE, ni de Claude, Codex o Antigravity', () => {
    expect(col(tarea('T1', { RESPONSABLE: 'Persona demo', ESTADO: 'COMPLETADO' }))).toBe('listo')
    expect(col(tarea('T1', { RESPONSABLE: '' }))).toBe('por-hacer')
    expect(col(tarea('T1', { RESPONSABLE: 'Codex' }))).toBe('por-hacer')
    expect(col(tarea('T1', { RESPONSABLE: 'Antigravity' }))).toBe('por-hacer')
  })
})

describe('acciones de «Te toca a ti»', () => {
  const o = (extra: Row) => ds({ ORDENES_CODEX: [orden('ORD-ECO-005', 'T1', extra)] }).ordenes[0]!
  it('dice qué acción espera y enlaza a donde se hace', () => {
    expect(accionDeOrden(o({ ESTADO: 'BORRADOR' }))).toMatchObject({ texto: 'Aprobar ORD-ECO-005', href: '/ordenes#orden-ORD-ECO-005', externo: false })
    expect(accionDeOrden(o({ ESTADO: 'APROBADA' }))).toMatchObject({ texto: 'Enviar ORD-ECO-005', href: '/ordenes#orden-ORD-ECO-005' })
    expect(accionDeOrden(o({ ESTADO: 'REVISADA', PR_URL: 'https://github.com/o/r/pull/42' })))
      .toMatchObject({ texto: 'Fusionar PR #42', href: 'https://github.com/o/r/pull/42', externo: true })
    expect(accionDeOrden(o({ ESTADO: 'REVISADA' }))).toMatchObject({ texto: 'Fusionar o cerrar el PR de ORD-ECO-005', href: '/ordenes#orden-ORD-ECO-005' })
    // PR_URL que no es https de github.com: no se enlaza (urlGithub).
    expect(accionDeOrden(o({ ESTADO: 'REVISADA', PR_URL: 'https://otro.example.com/o/r/pull/42' })))
      .toMatchObject({ texto: 'Fusionar o cerrar el PR de ORD-ECO-005', href: '/ordenes#orden-ORD-ECO-005', externo: false })
    expect(accionDeOrden(o({ ESTADO: 'ENVIADA' }))).toBeNull()
    expect(accionDeOrden(o({ ESTADO: 'PR_ABIERTO' }))).toBeNull()
  })
})

describe('tablero del proyecto', () => {
  const datos = () => ds({
    TAREAS: [
      tarea('T1', { ESTADO: 'EN_PROGRESO', PRIORIDAD: 'ALTA', HITO_ID: 'H1' }),
      tarea('T2', { RESPONSABLE: 'Persona demo' }),
      tarea('T3', { ESTADO: 'COMPLETADO', ACTUALIZADO_EN: '2026-12-14' }), // hoy − 13: dentro
      tarea('T4', { ESTADO: 'COMPLETADO', ACTUALIZADO_EN: '2026-12-13' }), // hoy − 14: fuera
      tarea('T5', { ESTADO: 'CANCELADO' }), // sin fecha: fuera
      tarea('T6', { BLOQUEO: 'Falta acceso' }),
      tarea('T7'),
      tarea('X1', { PROYECTO_ID: 'POS' }),
    ],
    ORDENES_CODEX: [
      orden('ORD-ECO-001', 'T1', { ESTADO: 'CERRADA' }),
      orden('ORD-ECO-002', 'T1', { ESTADO: 'BORRADOR' }),
      orden('ORD-ECO-003', 'T7', { ESTADO: 'PR_ABIERTO', PR_URL: 'https://github.com/o/r/pull/7' }),
      orden('ORD-ECO-004', '', { ESTADO: 'REVISADA', PR_URL: 'https://github.com/o/r/pull/8' }),
      orden('ORD-ECO-005', 'NO-EXISTE', { ESTADO: 'APROBADA' }),
      orden('ORD-POS-001', 'X1', { PROYECTO_ID: 'POS', ESTADO: 'BORRADOR' }),
    ],
    DECISIONES: [
      { DECISION_ID: 'DEC-ECO-2', PROYECTO_ID: 'ECO', ASUNTO: 'Elegir proveedor', ESTADO: 'PENDIENTE' },
      { DECISION_ID: 'DEC-ECO-1', PROYECTO_ID: 'ECO', ASUNTO: 'Ya decidida', ESTADO: 'APROBADA' },
      { DECISION_ID: 'DEC-POS-1', PROYECTO_ID: 'POS', ASUNTO: 'Otra', ESTADO: 'PENDIENTE' },
    ],
    HITOS: [{ HITO_ID: 'H1', PROYECTO_ID: 'ECO', NOMBRE: 'Muestra pagada' }],
  })

  it('columnas en el orden de la orden, cada tarea en una sola', () => {
    const t = tableroProyecto('ECO', datos(), HOY)
    expect(t.columnas.map((c) => c.titulo)).toEqual(['Te toca a ti', 'Por hacer', 'En curso', 'En revisión', 'Bloqueadas', 'Listo'])
    expect(t.columnas.map((c) => c.id)).toEqual([...COLUMNAS])
    expect(ids(t, 'te-toca')).toEqual(['T1', 'T2', 'ORD-ECO-004', 'ORD-ECO-005', 'DEC-ECO-2'])
    expect(ids(t, 'por-hacer')).toEqual([])
    expect(ids(t, 'en-revision')).toEqual(['T7'])
    expect(ids(t, 'bloqueadas')).toEqual(['T6'])
    expect(ids(t, 'listo')).toEqual(['T3'])
    expect(t.columnas.find((c) => c.id === 'listo')!.ocultas).toBe(2)
    expect(t.columnas.map((c) => c.cuenta)).toEqual([5, 0, 0, 1, 1, 1])
    expect(t.total).toBe(7)
  })

  it('«Te toca a ti» trae las mismas órdenes que «Te toca» de /ordenes para el proyecto, más decisiones y tareas', () => {
    const d = datos()
    const t = tableroProyecto('ECO', d, HOY)
    const deOrdenes = resumenOrdenes(d, 'ECO').grupos['tu-turno'].map((v) => v.orden.id).sort()
    const teToca = t.columnas[0]!.tarjetas.flatMap((x) => x.acciones.map((a) => a.texto))
    const ordenesDelTablero = teToca.map((s) => /ORD-ECO-\d+/.exec(s)?.[0] ?? null).filter(Boolean)
    // ORD-ECO-004 tiene PR: su acción dice «Fusionar PR #8».
    expect([...ordenesDelTablero, ...(teToca.includes('Fusionar PR #8') ? ['ORD-ECO-004'] : [])].sort()).toEqual(deOrdenes)
    expect(teToca).toEqual(['Aprobar ORD-ECO-002', 'Tarea a tu nombre', 'Fusionar PR #8', 'Enviar ORD-ECO-005', 'Decidir DEC-ECO-2'])
    const dec = t.columnas[0]!.tarjetas.find((x) => x.id === 'DEC-ECO-2')!
    expect(dec.acciones[0]!.href).toBe('/proyectos/ECO?vista=resumen#decision-DEC-ECO-2')
  })

  it('con ?listo=todas, Listo muestra también las viejas y sin fecha', () => {
    expect(listoTodas('todas')).toBe(true)
    expect(listoTodas(undefined)).toBe(false)
    const t = tableroProyecto('ECO', datos(), HOY, true)
    expect(ids(t, 'listo')).toEqual(['T3', 'T4', 'T5'])
  })

  it('la tarjeta lleva hito, prioridad, responsable, conteo y el estado más atrasado', () => {
    const t = tableroProyecto('ECO', datos(), HOY)
    const t1 = t.columnas[0]!.tarjetas[0]!
    expect(t1).toMatchObject({ tipo: 'tarea', hito: { id: 'H1', nombre: 'Muestra pagada' }, prioridad: 'ALTA', responsable: 'Claude', estadoAtrasado: 'BORRADOR' })
    if (t1.tipo === 'tarea') expect(t1.ordenes.map((o) => o.id)).toEqual(['ORD-ECO-001', 'ORD-ECO-002'])
  })

  it('sin pestañas, la cuenta es «sin datos» y no 0', () => {
    const t = tableroProyecto('ECO', ds({}, ['TAREAS', 'ORDENES_CODEX', 'DECISIONES']), HOY)
    expect(t.columnas.map((c) => c.cuenta)).toEqual([null, null, null, null, null, null])
    expect(t.columnas[0]!.avisos).toHaveLength(3)
    expect(t.total).toBeNull()
  })

  // Las órdenes deciden la columna de todas las tareas; las decisiones, solo «Te toca a ti».
  it.each([
    ['TAREAS', [...COLUMNAS]],
    ['ORDENES_CODEX', [...COLUMNAS]],
    ['DECISIONES', ['te-toca']],
  ] as Array<[TabName, ColumnaId[]]>)('si solo falta %s, las columnas que dependen de ella dicen «sin datos» con aviso, con y sin tarjetas', (tab, afectadas) => {
    for (const filas of [[], [tarea('T1'), tarea('T2', { RESPONSABLE: 'Persona demo' })]]) {
      const t = tableroProyecto('ECO', ds({ TAREAS: filas }, [tab]), HOY)
      for (const c of t.columnas) {
        const falta = afectadas.includes(c.id)
        expect(c.cuenta, c.id).toBe(falta ? null : c.tarjetas.length)
        expect(c.avisos, c.id).toEqual(falta ? [`La pestaña ${tab} no está disponible: esta columna puede estar incompleta.`] : [])
      }
      const html = renderToStaticMarkup(createElement(Tablero, { columnas: t.columnas, enlaceListo: '/x', todasListo: false }))
      expect(html.match(/>sin datos</g)).toHaveLength(afectadas.length)
      expect(html.match(/role="note"/g)).toHaveLength(afectadas.length)
      if (afectadas.length === COLUMNAS.length) expect(html).not.toMatch(/aria-label="\d+ tarjetas?"|Nada aquí/)
    }
  })
})

/** ¿Hay una página de Next (`page.tsx`) para esta ruta? Recorre src/app: `(grupo)` no cuenta y `[id]` acepta un segmento. */
function existePagina(ruta: string): boolean {
  const buscar = (dir: string, seg: string[]): boolean => {
    if (!seg.length && existsSync(path.join(dir, 'page.tsx'))) return true
    return readdirSync(dir, { withFileTypes: true }).filter((e) => e.isDirectory()).some((e) => {
      const sub = path.join(dir, e.name)
      if (/^\(.+\)$/.test(e.name)) return buscar(sub, seg)
      return seg.length > 0 && (e.name === seg[0] || /^\[[^.\]]+\]$/.test(e.name)) && buscar(sub, seg.slice(1))
    })
  }
  return buscar(path.join(__dirname, '..', 'src', 'app'), ruta.split(/[?#]/)[0]!.split('/').filter(Boolean))
}

describe('los enlaces llevan a una página que existe', () => {
  const internos = (html: string) => [...html.matchAll(/href="(\/[^"]*)"/g)].map((m) => m[1]!)
  const d = ds({
    TAREAS: [tarea('T1', { RESPONSABLE: 'Persona demo' }), tarea('T2'), tarea('T3', { ESTADO: 'COMPLETADO', ACTUALIZADO_EN: HOY })],
    ORDENES_CODEX: [orden('ORD-ECO-001', 'T2', { ESTADO: 'BORRADOR' })],
    DECISIONES: [{ DECISION_ID: 'DEC-ECO-1', PROYECTO_ID: 'ECO', ASUNTO: 'x', ESTADO: 'PENDIENTE' }],
  })

  it('el buscador de páginas distingue las que existen de las que no', () => {
    expect(existePagina('/tareas/T1/editar')).toBe(true)
    expect(existePagina('/ordenes#orden-x')).toBe(true)
    expect(existePagina('/tareas/T1')).toBe(false)
  })

  it('Tablero: título, «Tarea a tu nombre», órdenes y decisiones', () => {
    const t = tableroProyecto('ECO', d, HOY)
    const hrefs = internos(renderToStaticMarkup(createElement(Tablero, { columnas: t.columnas, enlaceListo: '/proyectos/ECO?vista=tablero', todasListo: false })))
    expect(hrefs.filter((h) => h === '/tareas/T1/editar')).toHaveLength(2)
    expect(hrefs).toEqual(expect.arrayContaining(['/tareas/T2/editar', '/tareas/T3/editar']))
    expect(hrefs.filter((h) => !existePagina(h))).toEqual([])
  })

  it('Lista: el nombre de cada tarea', () => {
    const { filas } = listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, { estado: undefined, responsable: undefined })
    const hrefs = internos(renderToStaticMarkup(createElement(ListaTareas, { filas })))
    expect([...hrefs].sort()).toEqual(['/tareas/T1/editar', '/tareas/T2/editar', '/tareas/T3/editar'])
    expect(hrefs.filter((h) => !existePagina(h))).toEqual([])
  })
})

describe('auxiliares', () => {
  it('estado más atrasado: el primero del flujo, sin CANCELADA salvo que todas lo estén', () => {
    const o = (e: string) => ds({ ORDENES_CODEX: [orden('ORD-ECO-001', 'T1', { ESTADO: e })] }).ordenes[0]!
    expect(estadoMasAtrasado([o('CERRADA'), o('PR_ABIERTO'), o('CANCELADA')])).toBe('PR_ABIERTO')
    expect(estadoMasAtrasado([o('CANCELADA')])).toBe('CANCELADA')
    expect(estadoMasAtrasado([o('RARO')])).toBeNull()
    expect(estadoMasAtrasado([])).toBeNull()
  })
  it('iniciales', () => {
    expect(iniciales('persona demo extra')).toBe('PD')
    expect(iniciales('Claude')).toBe('C')
    expect(iniciales(null)).toBe('?')
  })
})

describe('render accesible', () => {
  it('columnas con encabezado y conteo, región desplazable con teclado y órdenes en <details>', () => {
    const t = tableroProyecto('ECO', ds({
      TAREAS: [tarea('T1', { PRIORIDAD: 'ALTA', HITO_ID: 'H1' })],
      ORDENES_CODEX: [orden('ORD-ECO-001', 'T1', { ESTADO: 'PR_ABIERTO' }), orden('ORD-ECO-002', 'T1', { ESTADO: 'CERRADA' })],
      HITOS: [{ HITO_ID: 'H1', PROYECTO_ID: 'ECO', NOMBRE: 'Hito corto' }],
    }), HOY)
    const html = renderToStaticMarkup(createElement(Tablero, { columnas: t.columnas, enlaceListo: '/x', todasListo: false }))
    expect(html).toMatch(/role="region" aria-label="Tablero del proyecto, columnas por estado" tabindex="0"/)
    expect(html.match(/<section /g)).toHaveLength(6)
    expect(html).toMatch(/aria-labelledby="columna-en-revision"/)
    expect(html).toMatch(/id="columna-en-revision"[^>]*>En revisión <span[^>]*>1<span class="visually-hidden"> (?:<!-- -->)?tarjeta<\/span><\/span>/)
    expect(html).toContain('<summary>2 órdenes</summary>')
    expect(html).toContain('Prioridad alta')
    expect(html).toContain('Responsable: Claude')
    expect(html).toContain('Hito: </span>Hito corto')
    expect(html).toMatch(/Más atrasada: [^<]+<\/span>/)
    expect(html).not.toContain('draggable')
  })

  it('con tarjetas en la última columna, su texto oculto queda dentro de un marco que lo recorta (no ensancha la página)', () => {
    const t = tableroProyecto('ECO', ds({ TAREAS: [tarea('T1', { ESTADO: 'COMPLETADO', PRIORIDAD: 'ALTA', ACTUALIZADO_EN: HOY })] }), HOY)
    expect(ids(t, 'listo')).toEqual(['T1'])
    const html = renderToStaticMarkup(createElement(Tablero, { columnas: t.columnas, enlaceListo: '/x', todasListo: false }))
    // La tarjeta de Listo trae .visually-hidden, que es absoluto: sin un marco posicionado escapa de su overflow.
    expect(html.slice(html.indexOf('data-columna="listo"'))).toContain('<span class="visually-hidden">Prioridad alta</span>')
    const css = readFileSync(path.join(__dirname, '..', 'src', 'components', 'proyecto', 'espacio.module.css'), 'utf8')
    const marco = /^\.tablero \{([^}]*)\}/m.exec(css)![1]!
    expect(marco).toMatch(/position:\s*relative/)
    expect(marco).toMatch(/overflow-x:\s*auto/)
  })
})

describe('«Ver issue» en las tarjetas (ORD-POS-240)', () => {
  it('con issue y sin PR, con los dos, sin ninguno y con issue inválido', () => {
    const issue = 'https://github.com/o/r/issues/462'
    const t = tableroProyecto('ECO', ds({
      TAREAS: [tarea('T1')],
      ORDENES_CODEX: [
        orden('ORD-ECO-1', 'T1', { ISSUE_URL: issue }),
        orden('ORD-ECO-2', 'T1', { ESTADO: 'PR_ABIERTO', ISSUE_URL: 'https://github.com/o/r/issues/2', PR_URL: 'https://github.com/o/r/pull/3' }),
        orden('ORD-ECO-3', 'T1'),
        orden('ORD-ECO-4', 'T1', { ISSUE_URL: 'https://example.com/o/r/issues/4' }),
      ],
    }), HOY)
    const tarjeta = t.columnas.flatMap((c) => c.tarjetas).find((x) => x.id === 'T1')!
    if (tarjeta.tipo !== 'tarea') throw new Error('se esperaba una tarjeta de tarea')
    expect(tarjeta.ordenes.map((o) => [o.id, o.prUrl, o.issueUrl])).toEqual([
      ['ORD-ECO-1', null, issue],
      ['ORD-ECO-2', 'https://github.com/o/r/pull/3', null],
      ['ORD-ECO-3', null, null],
      ['ORD-ECO-4', null, null],
    ])
    const html = renderToStaticMarkup(createElement(Tablero, { columnas: t.columnas, enlaceListo: '/x', todasListo: false }))
    const items = html.split('<li>').slice(1).map((x) => x.split('</li>')[0]!).filter((x) => /ORD-ECO-\d/.test(x))
    expect(items).toHaveLength(4)
    expect(items[0]).toContain(`href="${issue}"`)
    expect(items[0]).toContain('Ver issue')
    expect(items[0]).toMatch(/target="_blank"/)
    expect(items[1]).toContain('Ver PR')
    expect(items[1]).not.toContain('Ver issue')
    expect(items[1]).not.toContain('issues/2')
    for (const i of [2, 3]) {
      expect(items[i]).not.toContain('Ver issue')
      expect(items[i]).not.toContain('Ver PR')
      expect(items[i]).not.toContain('<a ')
    }
    expect(items[3]).not.toContain('example.com')
  })
})

describe('página', () => {
  it('con los datos de prueba, /proyectos/ECO?vista=tablero pinta la pestaña activa y el tablero', async () => {
    estado.data = buildDataset(buildFixtureTabs(HOY), { source: 'fixtures', fetchedAt: 0 })
    const { default: ProjectPage } = await import('@/app/(private)/proyectos/[id]/page')
    const html = renderToStaticMarkup(await ProjectPage({
      params: Promise.resolve({ id: 'ECO' }), searchParams: Promise.resolve({ vista: 'tablero' }),
    }))
    expect(html).toContain('<a aria-current="page" href="/proyectos/ECO?vista=tablero">Tablero</a>')
    expect(html).toContain('Te toca a ti')
    expect(html).toContain('Tarea demo pendiente')
    expect(html).toContain('href="/proyectos/ECO?vista=tablero&amp;listo=todas"')
    expect(html).not.toContain('próximamente')
  })
})

describe('solo lectura', () => {
  const leer = (...p: string[]) => readFileSync(path.join(__dirname, '..', 'src', ...p), 'utf8')
  it('el tablero no escribe, no tiene formularios ni arrastre', () => {
    for (const src of [leer('lib', 'proyecto-tablero.ts'), leer('components', 'proyecto', 'tablero.tsx')]) {
      expect(src).not.toMatch(/fetch\(|<form|'use server'|"use server"|'use client'|append|batchUpdate|\.update\(|\/api\/operaciones|operations\/service|write-credentials|table-store|draggable|onDrag/i)
    }
  })
})

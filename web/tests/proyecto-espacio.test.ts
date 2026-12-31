import { readFileSync } from 'node:fs'
import path from 'node:path'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import { ListaTareas } from '@/components/proyecto/lista-tareas'
import { DonaEstados, TarjetasResumen } from '@/components/proyecto/resumen'
import { buildFixtureTabs } from '@/lib/fixtures'
import {
  filtrosLista, listaProyecto, ordenesPorTarea, resumenProyecto, SIN_ESTADO, tareasPorEstado, vistaProyecto,
} from '@/lib/proyecto-espacio'
import { TAB_HEADERS, type TabName } from '@/lib/schema'
import { buildDataset } from '@/lib/table'
import type { RawTabs } from '@/lib/types'

/** Espacio de proyecto de /proyectos/[id] (ORD-POS-234): Resumen, Lista y que la página no escriba. */

const estado = vi.hoisted(() => ({ data: null as unknown }))
vi.mock('@/lib/page-data', () => ({ privateData: async () => ({ user: { email: 'lector@example.com' }, result: { ok: true, data: estado.data } }) }))
vi.mock('@/components/operations/write-access', () => ({ writeAccess: () => ({ allowed: false }) }))
vi.mock('next/navigation', () => ({ notFound: () => { throw new Error('notFound') }, useRouter: () => ({ refresh: () => undefined }) }))

const HOY = '2026-12-27'
type Row = Record<string, string>

function ds(rows: Partial<Record<TabName, Row[]>>) {
  const raw: RawTabs = {}
  for (const tab of Object.keys(TAB_HEADERS) as TabName[]) {
    const headers = TAB_HEADERS[tab] as readonly string[]
    raw[tab] = [[...headers], ...(rows[tab] ?? []).map((r) => headers.map((h) => r[h] ?? ''))]
  }
  return buildDataset(raw, { source: 'fixtures', fetchedAt: 0 })
}
const tarea = (id: string, extra: Row = {}): Row => ({ TAREA_ID: id, PROYECTO_ID: 'ECO', TITULO: `Tarea ${id}`, ESTADO: 'PENDIENTE', ...extra })
const orden = (id: string, tareaId: string, extra: Row = {}): Row => ({ ORDEN_ID: id, PROYECTO_ID: 'ECO', TAREA_ID: tareaId, TITULO: `Orden ${id}`, ESTADO: 'ENVIADA', RIESGO: 'BAJO', ...extra })

describe('vista por enlace', () => {
  it('Resumen por defecto; lista solo con ?vista=lista', () => {
    expect(vistaProyecto(undefined)).toBe('resumen')
    expect(vistaProyecto('')).toBe('resumen')
    expect(vistaProyecto('tablero')).toBe('tablero')
    expect(vistaProyecto('calendario')).toBe('resumen')
    expect(vistaProyecto('LISTA')).toBe('lista')
    expect(vistaProyecto(['lista', 'resumen'])).toBe('lista')
    expect(vistaProyecto('resumen')).toBe('resumen')
  })
})

describe('Resumen: tarjetas', () => {
  it('bordes de 7 días en la zona de Mérida (ACTUALIZADO_EN)', () => {
    const d = ds({ TAREAS: [
      tarea('T1', { ACTUALIZADO_EN: '2026-12-21' }), // hoy − 6: dentro
      tarea('T2', { ACTUALIZADO_EN: '2026-12-20' }), // hoy − 7: fuera
      tarea('T3', { ACTUALIZADO_EN: '2026-12-21T05:30:00Z' }), // 20 dic, 23:30 en Mérida: fuera
      tarea('T4', { ACTUALIZADO_EN: '2026-12-21T06:00:00Z' }), // 21 dic, 00:00 en Mérida: dentro
      tarea('T5', { ACTUALIZADO_EN: '2026-12-27 23:59' }), // hoy: dentro
      tarea('T6', { ACTUALIZADO_EN: '2026-12-28T05:59:00Z' }), // 27 dic, 23:59 en Mérida: dentro
      tarea('T7', { ACTUALIZADO_EN: '2026-12-28T06:00:00Z' }), // mañana en Mérida: fuera
    ] })
    const r = resumenProyecto(d.tareas, HOY)
    expect(r.actualizadas).toEqual({ estado: 'ok', valor: 4, notas: [] })
  })

  it('terminadas: COMPLETADO con ACTUALIZADO_EN en la ventana; CANCELADO no cuenta', () => {
    const d = ds({ TAREAS: [
      tarea('T1', { ESTADO: 'COMPLETADO', ACTUALIZADO_EN: '2026-12-21' }),
      tarea('T2', { ESTADO: 'COMPLETADO', ACTUALIZADO_EN: '2026-12-20' }),
      tarea('T3', { ESTADO: 'CANCELADO', ACTUALIZADO_EN: '2026-12-26' }),
      tarea('T4', { ESTADO: 'COMPLETADO' }),
    ] })
    const r = resumenProyecto(d.tareas, HOY)
    expect(r.terminadas).toEqual({ estado: 'ok', valor: 1, notas: ['1 completada sin ACTUALIZADO_EN.'] })
    expect(r.actualizadas).toEqual({ estado: 'ok', valor: 2, notas: ['1 tarea sin ACTUALIZADO_EN.'] })
  })

  it('vencen (hoy a hoy + 6) y vencidas (antes de hoy), sin estado final', () => {
    const d = ds({ TAREAS: [
      tarea('T1', { FECHA_LIMITE: '2026-12-27' }), // hoy: vence
      tarea('T2', { FECHA_LIMITE: '2027-01-02' }), // hoy + 6: vence
      tarea('T3', { FECHA_LIMITE: '2027-01-03' }), // hoy + 7: fuera
      tarea('T4', { FECHA_LIMITE: '2026-12-26' }), // ayer: vencida
      tarea('T5', { FECHA_LIMITE: '2026-12-01', ESTADO: 'COMPLETADO' }), // cerrada: no cuenta
      tarea('T6', { FECHA_LIMITE: '2026-12-28', ESTADO: 'CANCELADO' }), // cerrada: no cuenta
      tarea('T7', { FECHA_LIMITE: '2026-12-20', ESTADO: '' }), // sin estado: abierta, vencida
      tarea('T8'), // sin fecha límite
    ] })
    const r = resumenProyecto(d.tareas, HOY)
    expect(r.vencen).toEqual({ estado: 'ok', valor: 2, notas: ['1 tarea abierta sin FECHA_LIMITE.'] })
    expect(r.vencidas).toEqual({ estado: 'ok', valor: 2, notas: ['1 tarea abierta sin FECHA_LIMITE.'] })
  })

  it('sin datos, nunca 0: sin tareas, sin pestaña y sin fechas', () => {
    const vacio = resumenProyecto([], HOY)
    for (const t of Object.values(vacio)) expect(t.estado).toBe('sin-datos')
    for (const t of Object.values(resumenProyecto([], HOY, false))) {
      expect(t).toEqual({ estado: 'sin-datos', motivo: 'La pestaña TAREAS no está disponible.' })
    }
    const sinFechas = resumenProyecto(ds({ TAREAS: [tarea('T1'), tarea('T2', { ESTADO: 'COMPLETADO' })] }).tareas, HOY)
    expect(sinFechas.actualizadas).toEqual({ estado: 'sin-datos', motivo: 'Ninguna tarea tiene ACTUALIZADO_EN.' })
    expect(sinFechas.terminadas.estado).toBe('sin-datos')
    expect(sinFechas.vencen).toEqual({ estado: 'sin-datos', motivo: 'Ninguna tarea abierta tiene FECHA_LIMITE.' })
    const cerradas = resumenProyecto(ds({ TAREAS: [tarea('T1', { ESTADO: 'COMPLETADO', FECHA_LIMITE: '2026-12-01' })] }).tareas, HOY)
    expect(cerradas.vencidas).toEqual({ estado: 'sin-datos', motivo: 'No hay tareas abiertas.' })
  })

  it('una fecha inválida cuenta como sin fecha', () => {
    const r = resumenProyecto(ds({ TAREAS: [tarea('T1', { ACTUALIZADO_EN: '27/12/2026' })] }).tareas, HOY)
    expect(r.actualizadas.estado).toBe('sin-datos')
  })

  it('el render dice «Sin datos» y no pinta 0', () => {
    const html = renderToStaticMarkup(createElement(TarjetasResumen, { r: resumenProyecto([], HOY) }))
    expect(html.match(/Sin datos/g)).toHaveLength(4)
    expect(html).not.toMatch(/>0</)
    expect(html).toContain('ACTUALIZADO_EN en los últimos 7 días')
  })
})

describe('Resumen: dona por estado', () => {
  it('estados del código primero, otros de la hoja después y «sin estado» al final', () => {
    const d = ds({ TAREAS: [
      tarea('T1', { ESTADO: 'COMPLETADO' }), tarea('T2'), tarea('T3', { ESTADO: 'EN_PROGRESO' }), tarea('T4'),
      tarea('T5', { ESTADO: 'ESPERA' }), tarea('T6', { ESTADO: '' }),
    ] })
    expect(tareasPorEstado(d.tareas)).toEqual([
      { estado: 'PENDIENTE', cuenta: 2 }, { estado: 'EN_PROGRESO', cuenta: 1 }, { estado: 'COMPLETADO', cuenta: 1 },
      { estado: 'ESPERA', cuenta: 1 }, { estado: SIN_ESTADO, cuenta: 1 },
    ])
  })

  it('leyenda con conteos y SVG decorativo; sin tareas, «Sin datos»', () => {
    const html = renderToStaticMarkup(createElement(DonaEstados, { porciones: [{ estado: 'PENDIENTE', cuenta: 3 }, { estado: SIN_ESTADO, cuenta: 1 }] }))
    expect(html).toContain('aria-hidden="true"')
    expect(html).toContain('aria-label="Tareas por estado, 4 en total"')
    expect(html).toMatch(/Pendiente<\/span><strong>3<\/strong>/)
    expect(html).toMatch(/Sin estado<\/span><strong>1<\/strong>/)
    expect(renderToStaticMarkup(createElement(DonaEstados, { porciones: [] }))).toContain('Sin datos')
  })
})

describe('Lista: tarea → órdenes', () => {
  const d = ds({
    HITOS: [{ HITO_ID: 'H1', PROYECTO_ID: 'ECO', NOMBRE: 'Épica uno' }],
    TAREAS: [
      tarea('T1', { HITO_ID: 'H1', RESPONSABLE: 'Ana', PRIORIDAD: 'ALTA', FECHA_LIMITE: '2026-12-30' }),
      tarea('T2', { ESTADO: 'COMPLETADO', RESPONSABLE: 'Beto' }),
      tarea('T3', { PROYECTO_ID: 'POS' }),
    ],
    ORDENES_CODEX: [
      orden('ORD-ECO-10', 'T1'), orden('ORD-ECO-9', 'T1', { PR_URL: 'https://github.com/o/r/pull/9', ESTADO: 'PR_ABIERTO' }),
      orden('ORD-ECO-11', 'T9'), orden('ORD-POS-1', 'T3', { PROYECTO_ID: 'POS' }), orden('ORD-ECO-12', ''),
    ],
  })

  it('agrupa por TAREA_ID en orden natural de ORDEN_ID y descarta las órdenes sin tarea', () => {
    const g = ordenesPorTarea(d.ordenes)
    expect(g.get('T1')!.map((o) => o.id)).toEqual(['ORD-ECO-9', 'ORD-ECO-10'])
    expect(g.has('')).toBe(false)
  })

  it('filas del proyecto con nombre, hito y órdenes; las demás quedan fuera', () => {
    const l = listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, {})
    expect(l.total).toBe(2)
    expect(l.filas.map((f) => f.id)).toEqual(['T1', 'T2'])
    expect(l.filas[0]).toMatchObject({ nombre: 'Tarea T1', hitoNombre: 'Épica uno', responsable: 'Ana', fechaLimite: '2026-12-30' })
    expect(l.filas[0]!.ordenes.map((o) => o.id)).toEqual(['ORD-ECO-9', 'ORD-ECO-10'])
    expect(l.filas[0]!.ordenes[0]).toMatchObject({ estado: 'PR_ABIERTO', riesgo: 'BAJO', prUrl: 'https://github.com/o/r/pull/9' })
    expect(l.filas[1]!.ordenes).toEqual([])
    expect(l.ordenesSinTarea).toBe(2) // ORD-ECO-11 (tarea ajena) y ORD-ECO-12 (sin tarea)
  })

  it('filtros por estado y responsable, desde la URL', () => {
    expect(filtrosLista({ estado: 'completado', responsable: ' Beto ', q: 'x' })).toEqual({ estado: 'COMPLETADO', responsable: 'Beto' })
    expect(listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, filtrosLista({ estado: 'COMPLETADO' })).filas.map((f) => f.id)).toEqual(['T2'])
    expect(listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, filtrosLista({ responsable: 'ana' })).filas.map((f) => f.id)).toEqual(['T1'])
    expect(listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, filtrosLista({ responsable: '__SIN__' })).filas).toEqual([])
  })

  it('render: sin JavaScript las órdenes se ven; las tareas sin órdenes no llevan «>»', () => {
    const l = listaProyecto('ECO', d.tareas, d.ordenes, d.hitos, {})
    const html = renderToStaticMarkup(createElement(ListaTareas, { filas: l.filas }))
    expect(html).not.toContain('<button') // botón solo tras hidratar
    expect(html).toContain('id="ordenes-T1"')
    expect(html).not.toContain('id="ordenes-T2"')
    expect(html).not.toMatch(/id="ordenes-T1"[^>]*hidden/)
    expect(html).toMatch(/Tarea T1<\/a> <span class="[^"]*">T1<\/span>/) // nombre primero, ID chico al lado
    expect(html).toContain('href="https://github.com/o/r/pull/9"')
  })

  it('PR_URL pasa por urlGithub: solo https://github.com/… se enlaza (ORD-POS-239)', () => {
    const malos = ['javascript:alert(1)', 'http://github.com/o/r/pull/1', 'https://github.com.evil.test/o/r/pull/1']
    const d2 = ds({
      TAREAS: [tarea('T1')],
      ORDENES_CODEX: [
        orden('ORD-ECO-1', 'T1', { PR_URL: 'https://github.com/o/r/pull/1' }),
        ...malos.map((u, i) => orden(`ORD-ECO-${i + 2}`, 'T1', { PR_URL: u })),
      ],
    })
    const l = listaProyecto('ECO', d2.tareas, d2.ordenes, d2.hitos, {})
    expect(l.filas[0]!.ordenes.map((o) => [o.id, o.prUrl])).toEqual([
      ['ORD-ECO-1', 'https://github.com/o/r/pull/1'], ['ORD-ECO-2', null], ['ORD-ECO-3', null], ['ORD-ECO-4', null],
    ])
    const html = renderToStaticMarkup(createElement(ListaTareas, { filas: l.filas }))
    expect(html.match(/Ver PR/g)).toHaveLength(1)
    expect(html.match(/Sin PR/g)).toHaveLength(3)
    expect(html).toContain('href="https://github.com/o/r/pull/1"')
    for (const u of malos) expect(html).not.toContain(u)
  })

  it('el botón lleva aria-expanded y aria-controls (componente con estado)', () => {
    const src = readFileSync(path.join(__dirname, '..', 'src', 'components', 'proyecto', 'lista-tareas.tsx'), 'utf8')
    expect(src).toMatch(/aria-expanded=\{visible\} aria-controls=\{subId\}/)
    expect(src).toMatch(/type="button"/)
  })

  it('«Ver issue» (ORD-POS-240): con issue y sin PR, con los dos, sin ninguno y con issue inválido', () => {
    const issue = 'https://github.com/o/r/issues/462'
    const e = ds({
      TAREAS: [tarea('T1')],
      ORDENES_CODEX: [
        orden('ORD-ECO-1', 'T1', { ISSUE_URL: issue }),
        orden('ORD-ECO-2', 'T1', { ESTADO: 'PR_ABIERTO', ISSUE_URL: 'https://github.com/o/r/issues/2', PR_URL: 'https://github.com/o/r/pull/3' }),
        orden('ORD-ECO-3', 'T1'),
        orden('ORD-ECO-4', 'T1', { ISSUE_URL: 'https://example.com/o/r/issues/4' }),
      ],
    })
    const l = listaProyecto('ECO', e.tareas, e.ordenes, e.hitos, {})
    expect(l.filas[0]!.ordenes.map((o) => [o.id, o.prUrl, o.issueUrl])).toEqual([
      ['ORD-ECO-1', null, issue],
      ['ORD-ECO-2', 'https://github.com/o/r/pull/3', null],
      ['ORD-ECO-3', null, null],
      ['ORD-ECO-4', null, null],
    ])
    const items = renderToStaticMarkup(createElement(ListaTareas, { filas: l.filas })).split('<li>').slice(1).map((x) => x.split('</li>')[0]!)
    expect(items[0]).toContain(`href="${issue}"`)
    expect(items[0]).toContain('Ver issue')
    expect(items[0]).not.toContain('Sin PR')
    expect(items[0]).toMatch(/target="_blank"/)
    expect(items[1]).toContain('Ver PR')
    expect(items[1]).not.toContain('Ver issue')
    expect(items[1]).not.toContain('issues/2')
    for (const i of [2, 3]) {
      expect(items[i]).toContain('Sin PR')
      expect(items[i]).not.toContain('Ver issue')
      expect(items[i]).not.toContain('<a ')
    }
    expect(items[3]).not.toContain('example.com')
  })

  it('un PR_URL que no es de GitHub no cuenta como PR: con issue sale «Ver issue» y sin issue, «Sin PR» (ORD-POS-240)', () => {
    const issue = 'https://github.com/o/r/issues/462'
    const e = ds({
      TAREAS: [tarea('T1')],
      ORDENES_CODEX: [
        orden('ORD-ECO-1', 'T1', { ISSUE_URL: issue, PR_URL: 'https://example.com/pr/1' }),
        orden('ORD-ECO-2', 'T1', { ISSUE_URL: issue, PR_URL: 'http://github.com/o/r/pull/1' }),
        orden('ORD-ECO-3', 'T1', { PR_URL: 'https://example.com/pr/3' }),
      ],
    })
    const l = listaProyecto('ECO', e.tareas, e.ordenes, e.hitos, {})
    const items = renderToStaticMarkup(createElement(ListaTareas, { filas: l.filas })).split('<li>').slice(1).map((x) => x.split('</li>')[0]!)
    expect(items).toHaveLength(3)
    for (const i of [0, 1]) {
      expect(items[i]).toContain(`href="${issue}"`)
      expect(items[i]).toContain('Ver issue')
      expect(items[i]).not.toContain('Ver PR')
      expect(items[i]).not.toMatch(/example\.com|pull\/1/)
    }
    expect(items[2]).toContain('Sin PR')
    expect(items[2]).not.toContain('<a ')
  })

  it('con los datos de prueba del repositorio, ECO tiene su tarea con su orden', () => {
    const f = buildDataset(buildFixtureTabs(HOY), { source: 'fixtures', fetchedAt: 0 })
    const l = listaProyecto('ECO', f.tareas, f.ordenes, f.hitos, {})
    expect(l.filas.map((x) => [x.id, x.ordenes.map((o) => o.id)])).toEqual([['DEMO-005', ['ORD-ECO-901']]])
  })
})

describe('avisos de la página', () => {
  async function pagina(cambiar: (raw: RawTabs) => void) {
    const raw = buildFixtureTabs(HOY)
    cambiar(raw)
    estado.data = buildDataset(raw, { source: 'fixtures', fetchedAt: 0 })
    const { default: ProjectPage } = await import('@/app/(private)/proyectos/[id]/page')
    return renderToStaticMarkup(await ProjectPage({
      params: Promise.resolve({ id: 'ECO' }), searchParams: Promise.resolve({ vista: 'lista' }),
    }))
  }

  it('la Lista avisa si ORDENES_CODEX no se pudo leer', async () => {
    const html = await pagina((raw) => { delete raw.ORDENES_CODEX })
    expect(html).toContain('Tarea demo pendiente')
    expect(html).not.toContain('ORD-ECO-901')
    expect(html).toMatch(/role="alert".*Datos incompletos.*<code>ORDENES_CODEX<\/code>/)
  })

  it('con ORDENES_CODEX completa no hay aviso', async () => {
    const html = await pagina(() => {})
    expect(html).toContain('ORD-ECO-901')
    expect(html).not.toContain('Datos incompletos')
  })
})

describe('solo lectura', () => {
  const leer = (...p: string[]) => readFileSync(path.join(__dirname, '..', 'src', ...p), 'utf8')
  const fuentes = [
    leer('app', '(private)', 'proyectos', '[id]', 'page.tsx'),
    leer('lib', 'proyecto-espacio.ts'),
    leer('components', 'proyecto', 'lista-tareas.tsx'),
    leer('components', 'proyecto', 'resumen.tsx'),
  ]

  it('la página y sus módulos no escriben, no llaman a la API de operaciones ni tienen formularios POST', () => {
    for (const src of fuentes) {
      expect(src).not.toMatch(/fetch\(|method="post"|'use server'|"use server"|server-actions|append|batchUpdate|\.update\(|\/api\/operaciones|operations\/service|write-credentials|table-store/i)
    }
  })

  it('el único formulario de la página es el de filtros, por GET', () => {
    const page = fuentes[0]!
    expect(page.match(/<form /g)).toHaveLength(1)
    expect(page).toMatch(/<form className="filters" method="get"/)
  })
})

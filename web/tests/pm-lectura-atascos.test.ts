import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { NextRequest } from 'next/server'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import { decide, respond } from '@/lib/authz'
import { BANDERAS, estadoBandera } from '@/lib/banderas'
import { parseTimestamp } from '@/lib/dates'
import { esTokenDelPmParaAtascos, ordenesAtascadas, pmLecturaAtascosHabilitada } from '@/lib/pm-lectura-atascos'
import { TAB_HEADERS } from '@/lib/schema'
import { buildDataset } from '@/lib/table'
import type { Orden } from '@/lib/types'

/** Lectura de órdenes atascadas para el PM (ORD-POS-241, POS-090), 404 sin PM_LECTURA_ATASCOS. Datos sintéticos. */

const ORIGIN = 'http://127.0.0.1:3000'
const RUTA = '/api/operaciones/ordenes/atascos'
const PM = 'token-pm-sintetico-0123456789'
const TIEMPOS = 'token-tiempos-sintetico-0123456789'
const FINANZAS = 'token-finanzas-sintetico-0123456789'
const MKT = 'token-mkt-sintetico-0123456789'
const AG = 'token-antigravity-sintetico-0123456789'
const sha = (t: string) => createHash('sha256').update(t).digest('hex')
const SECRET = 'secreto-de-prueba-0123456789abcdef'
const env = (extra: Record<string, string | undefined>) => extra as unknown as NodeJS.ProcessEnv

const HASHES = {
  PM_AGENT_TOKEN_SHA256: sha(PM), FINANZAS_AGENTE_TOKEN_SHA256: sha(FINANZAS), TIEMPOS_AGENTE_TOKEN_SHA256: sha(TIEMPOS),
  DIRECTOR_MKT_TOKEN_SHA256: sha(MKT), ANTIGRAVITY_TOKEN_SHA256: sha(AG),
}
const OTROS = { ...HASHES, TIEMPOS_AGENTE: 'true', DIRECTOR_MKT_LECTURA: 'true', ANTIGRAVITY_LECTURA: 'true' }
const APAGADA = env(OTROS)
const ENCENDIDA = env({ ...OTROS, PM_LECTURA_ATASCOS: 'true' })
const AJENOS = [TIEMPOS, MKT, FINANZAS, AG]

// 2026-12-31 12:00 en Mérida (UTC-6).
const AHORA = Date.parse('2026-12-31T12:00:00-06:00')
const instante = (texto: string) => parseTimestamp(texto).value
const orden = (id: string, extra: Partial<Orden> = {}): Orden => ({
  id, proyectoId: 'POS', tareaId: 'POS-090', titulo: `Título secreto ${id}`, objetivo: 'Objetivo libre', contexto: 'Contexto libre',
  criterios: 'Criterios libres', fueraDeAlcance: 'Fuera libre', comoProbar: 'Probar libre', riesgo: 'MEDIO', sensible: 'SI', bandera: null,
  estado: 'ENVIADA', issueUrl: `https://github.com/jlpulido107-bit/PROJECT-OS/issues/${id.slice(-3)}`, prUrl: null, notas: 'Notas libres',
  actualizadoEn: '2026-12-29', actualizadoEnInstante: instante('2026-12-29T12:00:00-06:00'), ...extra,
})
const ORDENES = [
  orden('ORD-POS-301'), // 48 h
  orden('ORD-POS-302', { actualizadoEnInstante: instante('2026-12-30T11:59:00-06:00') }), // 24 h y 1 min → 24
  orden('ORD-POS-303', { actualizadoEnInstante: instante('2026-12-30T12:00:00-06:00') }), // exactamente 24 h: no sale
  orden('ORD-POS-304', { actualizadoEnInstante: instante('2026-12-31T09:00:00-06:00') }), // 3 h: no sale
  orden('ORD-POS-305', { actualizadoEnInstante: instante('2027-01-02T09:00:00-06:00') }), // futura: no sale
  orden('ORD-SIG-306', { actualizadoEn: null, actualizadoEnInstante: null }), // sin fecha
  orden('ORD-ECO-307', { actualizadoEnInstante: instante('2026-12-28') }), // solo el día, hace 3 días: 84 h desde su inicio
  orden('ORD-POS-308', { actualizadoEnInstante: undefined }), // fila sin el campo
  orden('ORD-POS-309', { prUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/pull/9' }), // con PR
  orden('ORD-POS-310', { estado: 'PR_ABIERTO' }),
  orden('ORD-POS-311', { estado: 'APROBADA' }),
  orden('ORD-POS-312', { estado: null }),
  orden('Texto libre de la hoja'), // ID fuera de formato: no sale
  orden('ORD-POS-313', { issueUrl: 'https://evil.example.com/issues/1' }), // 48 h, issue fuera de GitHub → null
]

const req = (method: string, ruta: string, token: string | null, extra: Record<string, string> = {}) =>
  new NextRequest(new URL(ruta, ORIGIN), { method, headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...extra } })
const decision = (r: NextRequest, e: NodeJS.ProcessEnv) => decide(r, {
  secret: SECRET, agentTokenSha256: e.PM_AGENT_TOKEN_SHA256, finanzasAgenteTokenSha256: e.FINANZAS_AGENTE_TOKEN_SHA256, tiemposEnv: e,
  directorMktEnv: e, antigravityEnv: e, atascosEnv: e,
})

describe('función pura (criterio 1)', () => {
  it('solo ENVIADA, sin PR_URL y con más de 24 h; sin ACTUALIZADO_EN sale como «sin fecha»', () => {
    expect(ordenesAtascadas(ORDENES, AHORA)).toEqual([
      { ordenId: 'ORD-ECO-307', tipo: 'atascada (precisión de día)', horas: 84, issueUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/307' },
      { ordenId: 'ORD-POS-301', tipo: 'atascada', horas: 48, issueUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/301' },
      { ordenId: 'ORD-POS-313', tipo: 'atascada', horas: 48, issueUrl: null },
      { ordenId: 'ORD-POS-302', tipo: 'atascada', horas: 24, issueUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/302' },
      { ordenId: 'ORD-POS-308', tipo: 'sin fecha', horas: null, issueUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/308' },
      { ordenId: 'ORD-SIG-306', tipo: 'sin fecha', horas: null, issueUrl: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/306' },
    ])
    expect(ordenesAtascadas([], AHORA)).toEqual([])
  })

  it('la hora decide: la misma orden sale o no según «ahora»', () => {
    const o = orden('ORD-POS-320', { actualizadoEnInstante: instante('2026-12-30T12:00:00-06:00') })
    expect(ordenesAtascadas([o], AHORA)).toEqual([])
    // Un milisegundo después de las 24 h ya es «más de 24 h».
    expect(ordenesAtascadas([o], AHORA + 1)).toEqual([{ ordenId: 'ORD-POS-320', tipo: 'atascada', horas: 24, issueUrl: o.issueUrl }])
    expect(ordenesAtascadas([o], AHORA + 3_600_000)).toEqual([{ ordenId: 'ORD-POS-320', tipo: 'atascada', horas: 25, issueUrl: o.issueUrl }])
  })

  it('cada filtro decide por sí solo (caso negativo)', () => {
    const base = orden('ORD-POS-330')
    expect(ordenesAtascadas([base], AHORA)).toHaveLength(1)
    for (const cambio of [{ estado: 'PR_ABIERTO' }, { estado: 'REVISADA' }, { estado: 'CERRADA' }, { prUrl: 'https://github.com/x/y/pull/1' }, { id: 'ord-pos-330' }] satisfies Array<Partial<Orden>>) {
      expect(ordenesAtascadas([{ ...base, ...cambio }], AHORA), JSON.stringify(cambio)).toEqual([])
    }
  })

  it('solo el día (lo que escribe el dashboard): atascada únicamente con más de 24 h desde el final de ese día en Mérida', () => {
    const o = orden('ORD-POS-350', { actualizadoEnInstante: instante('2026-12-28') })
    const en = (ahora: string, extraMs = 0) => ordenesAtascadas([o], Date.parse(ahora) + extraMs).map(({ tipo, horas }) => [tipo, horas])
    // Recién enviada, a cualquier hora del mismo día o del siguiente: no sale, ni como «sin fecha».
    for (const ahora of ['2026-12-28T00:00:00-06:00', '2026-12-28T23:59:59-06:00', '2026-12-29T12:00:00-06:00', '2026-12-29T23:59:59-06:00']) {
      expect(en(ahora), ahora).toEqual([])
    }
    // El día 28 termina a las 00:00 del 29 en Mérida; 24 h después son las 00:00 del 30: ahí todavía no, un milisegundo más sí.
    expect(en('2026-12-30T00:00:00-06:00')).toEqual([])
    expect(en('2026-12-30T00:00:00-06:00', 1)).toEqual([['atascada (precisión de día)', 48]])
    expect(en('2026-12-31T12:00:00-06:00')).toEqual([['atascada (precisión de día)', 84]])
  })

  it('de la hoja a la lista: un PR_URL que no es URL cuenta como sin PR', () => {
    const headers = [...TAB_HEADERS.ORDENES_CODEX]
    const fila = (id: string, pr: string) => headers.map((h) => (
      { ORDEN_ID: id, PROYECTO_ID: 'POS', ESTADO: 'ENVIADA', PR_URL: pr, ACTUALIZADO_EN: '2026-12-28' } as Record<string, string>)[h] ?? '')
    const ds = buildDataset({
      ORDENES_CODEX: [headers, fila('ORD-POS-360', 'pendiente'), fila('ORD-POS-361', '#521'), fila('ORD-POS-362', ''),
        fila('ORD-POS-363', 'https://github.com/jlpulido107-bit/PROJECT-OS/pull/363')],
    }, { source: 'fixtures', fetchedAt: 0 })
    expect(ordenesAtascadas(ds.ordenes, AHORA).map((o) => o.ordenId)).toEqual(['ORD-POS-360', 'ORD-POS-361', 'ORD-POS-362'])
  })

  it('de la hoja a la lista: ACTUALIZADO_EN con hora, solo con día (hoy y hace 3 días), vacío o basura', () => {
    const headers = [...TAB_HEADERS.ORDENES_CODEX]
    const fila = (celdas: Record<string, string>) => headers.map((h) => celdas[h] ?? '')
    const base = { ORDEN_ID: 'ORD-POS-340', PROYECTO_ID: 'POS', TAREA_ID: 'POS-090', TITULO: 'Título que no sale', ESTADO: 'enviada', RIESGO: 'MEDIO',
      ISSUE_URL: 'https://github.com/jlpulido107-bit/PROJECT-OS/issues/340', ACTUALIZADO_EN: '2026-12-29T10:15:00-06:00' }
    const ds = buildDataset({
      ORDENES_CODEX: [headers, fila(base), fila({ ...base, ORDEN_ID: 'ORD-POS-341', ACTUALIZADO_EN: '2026-12-28' }),
        fila({ ...base, ORDEN_ID: 'ORD-POS-342', ACTUALIZADO_EN: '' }), fila({ ...base, ORDEN_ID: 'ORD-POS-343', ACTUALIZADO_EN: 'ayer' }),
        fila({ ...base, ORDEN_ID: 'ORD-POS-344', PR_URL: 'https://github.com/jlpulido107-bit/PROJECT-OS/pull/344' }),
        fila({ ...base, ORDEN_ID: 'ORD-POS-345', ACTUALIZADO_EN: '2026-12-31' }), fila({ ...base, ORDEN_ID: 'ORD-POS-346', ACTUALIZADO_EN: '2026-02-30' })],
    }, { source: 'fixtures', fetchedAt: 0 })
    expect(ds.ordenes.map((o) => o.actualizadoEn)).toEqual(['2026-12-29', '2026-12-28', null, null, '2026-12-29', '2026-12-31', null])
    expect(ordenesAtascadas(ds.ordenes, AHORA).map(({ ordenId, tipo, horas }) => [ordenId, tipo, horas])).toEqual([
      ['ORD-POS-341', 'atascada (precisión de día)', 84], ['ORD-POS-340', 'atascada', 49],
      ['ORD-POS-342', 'sin fecha', null], ['ORD-POS-343', 'sin fecha', null], ['ORD-POS-346', 'sin fecha', null],
    ])
  })
})

describe('bandera y token', () => {
  it('solo «true» exacto enciende', async () => {
    expect(pmLecturaAtascosHabilitada(ENCENDIDA)).toBe(true)
    for (const valor of [undefined, '', 'TRUE', 'True', ' true', 'true ', '1', 'on', 'yes']) {
      const e = env({ ...OTROS, PM_LECTURA_ATASCOS: valor })
      expect(pmLecturaAtascosHabilitada(e), String(valor)).toBe(false)
      expect(await esTokenDelPmParaAtascos(new Headers({ authorization: `Bearer ${PM}` }), e), String(valor)).toBe(false)
    }
  })

  it('solo el token del PM, sin cookie de sesión y con Bearer exacto', async () => {
    const h = (headers: Record<string, string>) => new Headers(headers)
    expect(await esTokenDelPmParaAtascos(h({ authorization: `Bearer ${PM}` }), ENCENDIDA)).toBe(true)
    expect(await esTokenDelPmParaAtascos(h({ authorization: `Bearer ${PM}`, cookie: 'next-auth.session-token=x' }), ENCENDIDA)).toBe(false)
    for (const cabecera of [`Basic ${PM}`, `bearer ${PM}`, PM, `Bearer ${PM} extra`, 'Bearer ', '']) {
      expect(await esTokenDelPmParaAtascos(h({ authorization: cabecera }), ENCENDIDA), cabecera).toBe(false)
    }
    for (const otro of [...AJENOS, `${PM}x`, sha(PM)]) expect(await esTokenDelPmParaAtascos(h({ authorization: `Bearer ${otro}` }), ENCENDIDA), otro).toBe(false)
    expect(await esTokenDelPmParaAtascos(h({ authorization: `Bearer ${PM}` }), env({ PM_LECTURA_ATASCOS: 'true', PM_AGENT_TOKEN_SHA256: 'abc' }))).toBe(false)
  })

  it('está en BANDERAS con su nombre en palabras (criterio 7), apagada con el entorno vacío', () => {
    expect(BANDERAS.PM_LECTURA_ATASCOS?.nombre).toBe('Lectura de órdenes atascadas por el PM')
    expect(estadoBandera('PM_LECTURA_ATASCOS', env({}))?.tipo).toBe('apagada')
    expect(estadoBandera('PM_LECTURA_ATASCOS', APAGADA)?.tipo).toBe('apagada')
    expect(estadoBandera('PM_LECTURA_ATASCOS', ENCENDIDA)?.tipo).toBe('encendida')
  })
})

describe('proxy (criterios 3 y 4)', () => {
  it('inerte: sin la bandera, 404 con o sin token, cualquier método, también con el entorno de hoy', async () => {
    for (const e of [APAGADA, env({}), env(HASHES), env({ ...OTROS, PM_LECTURA_ATASCOS: 'TRUE' })]) {
      for (const token of [PM, ...AJENOS, null]) {
        for (const method of ['GET', 'POST', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']) {
          for (const ruta of [RUTA, `${RUTA}/`]) {
            const r = req(method, ruta, token)
            const d = await decision(r, e)
            expect(d.action, `${method} ${ruta} ${token}`).toBe('not-found')
            const res = respond(d, r)
            expect(res.status).toBe(404)
            expect(res.headers.get('cache-control')).toContain('no-store')
          }
        }
      }
    }
    expect((await decision(req('GET', RUTA, null, { cookie: 'next-auth.session-token=x' }), APAGADA)).action).toBe('not-found')
  })

  it('encendida: GET con el token del PM pasa; otro método → 405 con Allow: GET', async () => {
    expect((await decision(req('GET', RUTA, PM), ENCENDIDA)).action).toBe('agent')
    expect((await decision(req('GET', `${RUTA}/`, PM), ENCENDIDA)).action).toBe('agent')
    for (const method of ['POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']) {
      const r = req(method, RUTA, PM)
      const d = await decision(r, ENCENDIDA)
      expect(d.action, method).toBe('method-not-allowed')
      const res = respond(d, r)
      expect(res.status, method).toBe(405)
      expect(res.headers.get('allow')).toBe('GET')
    }
  })

  it('encendida: sin token, con el de otro agente o con cookie → 401', async () => {
    for (const token of [...AJENOS, 'otro-token', null]) {
      const r = req('GET', RUTA, token)
      const d = await decision(r, ENCENDIDA)
      expect(d.action, String(token)).toBe('unauthenticated')
      expect(respond(d, r).status).toBe(401)
    }
    expect((await decision(req('GET', RUTA, PM, { cookie: 'next-auth.session-token=manipulada' }), ENCENDIDA)).action).toBe('unauthenticated')
  })

  it('no cambia qué alcanza el token del PM en las rutas de siempre, con la bandera apagada o encendida', async () => {
    for (const e of [APAGADA, ENCENDIDA]) {
      for (const [method, ruta, esperado] of [
        ['PATCH', '/api/operaciones/ordenes/ORD-POS-241', 'agent'], ['POST', '/api/operaciones/ordenes', 'agent'],
        ['PATCH', '/api/operaciones/tareas/POS-090', 'agent'], ['POST', '/api/operaciones/tareas', 'agent'],
        ['GET', '/api/operaciones/ordenes', 'unauthenticated'], ['GET', '/api/operaciones/ordenes/ORD-POS-241', 'unauthenticated'],
        ['GET', '/api/operaciones/ordenes/atascos/otra', 'unauthenticated'], ['GET', '/api/resumen', 'unauthenticated'],
        ['PATCH', '/api/operaciones/ordenes/atascos/otra', 'unauthenticated'],
      ] as const) {
        expect((await decision(req(method, ruta, PM), e)).action, `${method} ${ruta}`).toBe(esperado)
      }
    }
  })
})

describe('sin escritura ni secreto nuevo (criterio 5)', () => {
  const src = (rel: string) => readFileSync(path.join(__dirname, '..', 'src', rel), 'utf8')
  const imports = (texto: string) => [...texto.matchAll(/^import [^\n]*? from '([^']+)'$/gm)].map((m) => m[1])

  it('la ruta y su módulo solo importan lectura: nada de operaciones, AUDITORIA ni escritura', () => {
    const ruta = src('app/api/operaciones/ordenes/atascos/route.ts')
    const modulo = src('lib/pm-lectura-atascos.ts')
    expect(imports(ruta)).toEqual(['next/server', '@/lib/pm-lectura-atascos', '@/lib/data'])
    expect(imports(modulo)).toEqual(['./estado', './ordenes', './types'])
    for (const texto of [ruta, modulo]) {
      expect(texto).not.toMatch(/\bimport\(|\brequire\(|\bfetch\(/)
    }
    // Los módulos de los que lee tampoco importan escritura.
    for (const rel of ['lib/estado.ts', 'lib/ordenes.ts']) {
      for (const dep of imports(src(rel))) expect(dep, rel).not.toMatch(/operations|escritura|write|sheets-client/i)
    }
  })

  it('solo usa PM_AGENT_TOKEN_SHA256 y su bandera: ninguna otra variable de entorno', () => {
    const variables = [...src('lib/pm-lectura-atascos.ts').matchAll(/env\.([A-Z0-9_]+)/g)].map((m) => m[1])
    expect([...new Set(variables)].sort()).toEqual(['PM_AGENT_TOKEN_SHA256', 'PM_LECTURA_ATASCOS'])
  })
})

const hoja = vi.hoisted(() => ({ falla: false }))
vi.mock('@/lib/data', () => ({
  getDataset: async () => hoja.falla
    ? { ok: false, error: { code: 'unavailable', message: 'No se pudieron leer los datos.' }, at: 0 }
    : { ok: true, data: { source: 'fixtures', ordenes: ORDENES, tareas: [{ id: 'POS-090', titulo: 'tarea que no debe salir' }] } },
}))

describe('ruta GET /api/operaciones/ordenes/atascos (criterios 2 a 4)', () => {
  const KEYS = ['PM_LECTURA_ATASCOS', 'TIEMPOS_AGENTE', 'DIRECTOR_MKT_LECTURA', 'ANTIGRAVITY_LECTURA', ...Object.keys(HASHES)]
  const saved: Record<string, string | undefined> = {}
  beforeAll(() => {
    for (const key of KEYS) saved[key] = process.env[key]
    Object.assign(process.env, OTROS)
    vi.useFakeTimers({ now: AHORA, toFake: ['Date'] })
  })
  afterAll(() => {
    vi.useRealTimers()
    for (const key of KEYS) {
      if (saved[key] === undefined) delete process.env[key]
      else process.env[key] = saved[key]
    }
  })
  const get = async (token: string | null, extra: Record<string, string> = {}) => {
    const { GET } = await import('@/app/api/operaciones/ordenes/atascos/route')
    return GET(new Request(`${ORIGIN}${RUTA}`, { headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...extra } }))
  }

  it('apagada: 404 con o sin token, sin leer la hoja', async () => {
    hoja.falla = true // si leyera la hoja antes de mirar la bandera, respondería 503
    try {
      for (const valor of [undefined, '', 'TRUE', 'on', '1']) {
        if (valor === undefined) delete process.env.PM_LECTURA_ATASCOS
        else process.env.PM_LECTURA_ATASCOS = valor
        for (const token of [PM, ...AJENOS, null]) {
          const res = await get(token)
          expect(res.status, `${valor} ${token}`).toBe(404)
          expect(await res.json()).toEqual({ error: 'No encontrado' })
        }
      }
    } finally {
      hoja.falla = false
    }
  })

  it('encendida: 200 solo con el token del PM y cuatro campos por orden; 401 con otro token, sin token o con cookie', async () => {
    process.env.PM_LECTURA_ATASCOS = 'true'
    const ok = await get(PM)
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
    const texto = await ok.text()
    const cuerpo = JSON.parse(texto) as { atascos: Array<Record<string, unknown>> }
    expect(Object.keys(cuerpo)).toEqual(['atascos'])
    expect(cuerpo.atascos).toEqual(ordenesAtascadas(ORDENES, AHORA))
    for (const a of cuerpo.atascos) expect(Object.keys(a).sort()).toEqual(['horas', 'issueUrl', 'ordenId', 'tipo'])
    expect(texto).not.toMatch(/Título|libre|Notas|tarea que no|evil|fixtures|MEDIO/i)
    for (const token of [...AJENOS, 'otro-token', null]) expect((await get(token)).status, String(token)).toBe(401)
    expect((await get(PM, { cookie: 'next-auth.session-token=x' })).status).toBe(401)
  })

  it('token ajeno: 401 sin leer la hoja; hoja caída: 503 sin detalle', async () => {
    process.env.PM_LECTURA_ATASCOS = 'true'
    hoja.falla = true
    try {
      for (const token of [...AJENOS, null]) expect((await get(token)).status, String(token)).toBe(401)
      const sinHoja = await get(PM)
      expect(sinHoja.status).toBe(503)
      expect(Object.keys(await sinHoja.json()).sort()).toEqual(['code', 'error'])
    } finally {
      hoja.falla = false
    }
  })

  it('solo exporta GET (Next responde 405 a los demás métodos)', async () => {
    const mod = await import('@/app/api/operaciones/ordenes/atascos/route')
    expect(Object.keys(mod).filter((k) => /^[A-Z]+$/.test(k))).toEqual(['GET'])
  })
})

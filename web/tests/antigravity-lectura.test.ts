import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { NextRequest } from 'next/server'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import { render } from '../deploy/cloudrun/render.mjs'
import { antigravityLecturaHabilitada, antigravityTokenHash, encargosDeAntigravity, esTokenDeAntigravity } from '@/lib/antigravity-lectura'
import { decide, respond } from '@/lib/authz'
import { BANDERAS, estadoBandera } from '@/lib/banderas'
import { evaluateWriteRequest } from '@/lib/operations/guard'
import { OperationError } from '@/lib/operations/errors'
import { RateLimiter } from '@/lib/operations/rate-limit'
import { TAB_HEADERS, TAREAS_INSTRUCCIONES } from '@/lib/schema'
import { buildDataset } from '@/lib/table'
import type { Tarea } from '@/lib/types'

/** Antigravity (ORD-POS-185, DEC-POS-052): lectura de sus encargos con token propio, 404 sin bandera. Datos sintéticos. */

const ORIGIN = 'http://127.0.0.1:3000'
const RUTA = '/api/antigravity/encargos'
const AG = 'token-antigravity-sintetico-0123456789'
const PM = 'token-pm-sintetico-0123456789'
const TIEMPOS = 'token-tiempos-sintetico-0123456789'
const FINANZAS = 'token-finanzas-sintetico-0123456789'
const MKT = 'token-mkt-sintetico-0123456789'
const ICS = 'secreto-calendario-sintetico-0123456789'
const sha = (t: string) => createHash('sha256').update(t).digest('hex')
const SECRET = 'secreto-de-prueba-0123456789abcdef'
const env = (extra: Record<string, string | undefined>) => extra as unknown as NodeJS.ProcessEnv

const HASHES = {
  PM_AGENT_TOKEN_SHA256: sha(PM), FINANZAS_AGENTE_TOKEN_SHA256: sha(FINANZAS), TIEMPOS_AGENTE_TOKEN_SHA256: sha(TIEMPOS),
  DIRECTOR_MKT_TOKEN_SHA256: sha(MKT), CALENDARIO_ICS_TOKEN_SHA256: sha(ICS), ANTIGRAVITY_TOKEN_SHA256: sha(AG),
}
// Los demás roles encendidos en los dos casos: sus tokens nunca deben ganar la ruta de Antigravity.
const OTROS = { ...HASHES, TIEMPOS_AGENTE: 'true', DIRECTOR_MKT_LECTURA: 'true', PLANIFICACION_ICS: 'true' }
const APAGADA = env(OTROS)
const ENCENDIDA = env({ ...OTROS, ANTIGRAVITY_LECTURA: 'true' })
/** Los tokens de los otros roles (criterio 1: PM, Tiempos, Marketing y finanzas) y el secreto del calendario. */
const AJENOS = [PM, TIEMPOS, MKT, FINANZAS, ICS]

const tarea = (id: string, proyectoId: string | null, responsable: string | null, extra: Partial<Tarea> = {}): Tarea => ({
  id, proyectoId, hitoId: 'H-interno', titulo: `Título ${id}`, descripcion: `Descripción ${id}`, tipo: 'TIPO-INTERNO', estado: 'PENDIENTE',
  prioridad: 'ALTA', responsable, fechaPlan: '2026-01-02', fechaLimite: '2026-12-15', horasEstimadas: 7, criterioTerminado: `Criterio ${id}`,
  bloqueo: null, version: 'version-interna', actualizadoEn: null, instrucciones: `skill: investigar\nentregar_en: Drive «Entregas»\nObjetivo ${id}`,
  ...extra,
})
const TAREAS = [
  tarea('ECO-041', 'ECO', 'Antigravity'),
  tarea('POS-090', 'POS', ' antigravity ', { estado: 'EN_PROGRESO' }),
  tarea('BOT-007', ' bot ', 'ANTIGRAVITY', { estado: ' en_progreso ', bloqueo: '  ' }),
  // SIG nunca sale, aunque el responsable sea Antigravity: por PROYECTO_ID o por un TAREA_ID de SIG en una fila mal puesta.
  tarea('SIG-120', 'SIG', 'Antigravity'),
  tarea('SIG-121', ' sig ', 'Antigravity'),
  tarea('SIG-122', null, 'Antigravity'),
  tarea('sig-123', 'SIGSAH', 'Antigravity'),
  // Otro responsable: nadie, otra persona, otro agente o un texto que nombra a Antigravity junto con algo más.
  tarea('ECO-042', 'ECO', 'Usuario'),
  tarea('ECO-043', 'ECO', null),
  tarea('MES-001', 'MESALENTA', 'Director de Marketing'),
  tarea('POS-091', 'POS', 'Claude Code'),
  tarea('POS-092', 'POS', 'Antigravity (taller)'),
  tarea('POS-093', 'POS', 'Usuario y Antigravity'),
  tarea('POS-094', 'POS', 'Antigravity2'),
  // Cerradas, o con un estado que no es abierto.
  tarea('ECO-044', 'ECO', 'Antigravity', { estado: 'COMPLETADO' }),
  tarea('ECO-045', 'ECO', 'Antigravity', { estado: 'CANCELADO' }),
  tarea('ECO-046', 'ECO', 'Antigravity', { estado: 'EN_REVISION' }),
  tarea('ECO-047', 'ECO', 'Antigravity', { estado: null }),
  // Bloqueadas: por estado o por la columna BLOQUEO.
  tarea('ECO-048', 'ECO', 'Antigravity', { estado: 'BLOQUEADO' }),
  tarea('ECO-049', 'ECO', 'Antigravity', { bloqueo: 'Espera la respuesta del proveedor' }),
  tarea('ECO-050', 'ECO', 'Antigravity', { estado: 'EN_PROGRESO', bloqueo: 'Falta la carpeta de entrega' }),
]
const IDS = ['ECO-041', 'POS-090', 'BOT-007']
const CAMPOS = ['bloqueo', 'criterioTerminado', 'descripcion', 'estado', 'fechaLimite', 'id', 'instrucciones', 'prioridad', 'proyectoId', 'responsable', 'titulo']

const hoja = vi.hoisted(() => ({ falla: false }))
vi.mock('@/lib/data', () => ({
  getDataset: async () => hoja.falla
    ? { ok: false, error: { code: 'unavailable', message: 'No se pudieron leer los datos.' }, at: 0 }
    : {
        ok: true,
        data: {
          source: 'fixtures', tareas: TAREAS,
          decisiones: [{ id: 'DEC-SECRETA-1', asunto: 'decisión que no debe salir' }],
          proyectos: [{ id: 'SIG', nombre: 'proyecto que no debe salir' }],
        },
      },
}))

const req = (method: string, ruta: string, token: string | null, extra: Record<string, string> = {}) =>
  new NextRequest(new URL(ruta, ORIGIN), { method, headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...extra } })
const decision = (r: NextRequest, e: NodeJS.ProcessEnv) => decide(r, {
  secret: SECRET, agentTokenSha256: e.PM_AGENT_TOKEN_SHA256, finanzasAgenteTokenSha256: e.FINANZAS_AGENTE_TOKEN_SHA256, tiemposEnv: e,
  directorMktEnv: e, antigravityEnv: e,
})

describe('bandera y hash (criterio 1)', () => {
  it('solo «true» exacto enciende; el hash debe ser válido y distinto de los demás tokens', () => {
    expect(antigravityLecturaHabilitada(ENCENDIDA)).toBe(true)
    expect(antigravityTokenHash(ENCENDIDA)).toBe(sha(AG))
    for (const valor of [undefined, '', 'TRUE', 'True', ' true', 'true ', '1', 'on', 'yes']) {
      expect(antigravityLecturaHabilitada(env({ ...OTROS, ANTIGRAVITY_LECTURA: valor })), String(valor)).toBe(false)
      expect(antigravityTokenHash(env({ ...OTROS, ANTIGRAVITY_LECTURA: valor })), String(valor)).toBeNull()
    }
    for (const hash of [undefined, '', 'abc', `${sha(AG)}0`, ...AJENOS.map(sha), sha(PM).toUpperCase(), ` ${sha(MKT)} `]) {
      expect(antigravityTokenHash(env({ ...OTROS, ANTIGRAVITY_LECTURA: 'true', ANTIGRAVITY_TOKEN_SHA256: hash })), String(hash)).toBeNull()
    }
  })

  it('el token con cookie de sesión, otro esquema, de otro rol o sin bandera no cuenta', async () => {
    const h = (headers: Record<string, string>) => new Headers(headers)
    expect(await esTokenDeAntigravity(h({ authorization: `Bearer ${AG}` }), ENCENDIDA)).toBe(true)
    expect(await esTokenDeAntigravity(h({ authorization: `Bearer ${AG}` }), APAGADA)).toBe(false)
    expect(await esTokenDeAntigravity(h({ authorization: `Bearer ${AG}`, cookie: 'next-auth.session-token=x' }), ENCENDIDA)).toBe(false)
    for (const cabecera of [`Basic ${AG}`, `bearer ${AG}`, AG, `Bearer ${AG} extra`, `Token Bearer ${AG}`, `xBearer ${AG}`, 'Bearer ', '']) {
      expect(await esTokenDeAntigravity(h({ authorization: cabecera }), ENCENDIDA), cabecera).toBe(false)
    }
    expect(await esTokenDeAntigravity(h({}), ENCENDIDA)).toBe(false)
    for (const otro of [...AJENOS, `${AG}x`, sha(AG)]) expect(await esTokenDeAntigravity(h({ authorization: `Bearer ${otro}` }), ENCENDIDA), otro).toBe(false)
  })

  it('está en BANDERAS, apagada con el entorno vacío', () => {
    expect(BANDERAS.ANTIGRAVITY_LECTURA?.nombre).toBe('Lectura de encargos por Antigravity')
    expect(estadoBandera('ANTIGRAVITY_LECTURA', env({}))?.tipo).toBe('apagada')
    expect(estadoBandera('ANTIGRAVITY_LECTURA', APAGADA)?.tipo).toBe('apagada')
    expect(estadoBandera('ANTIGRAVITY_LECTURA', ENCENDIDA)?.tipo).toBe('encendida')
  })
})

describe('proxy (criterios 1 y 3)', () => {
  it('bandera apagada: 404 para cualquier token, método o sesión', async () => {
    for (const token of [AG, ...AJENOS, null]) {
      for (const method of ['GET', 'POST', 'DELETE', 'HEAD', 'OPTIONS']) {
        const r = req(method, RUTA, token)
        const d = await decision(r, APAGADA)
        expect(d.action, `${method} ${token}`).toBe('not-found')
        const res = respond(d, r)
        expect(res.status, `${method} ${token}`).toBe(404)
        expect(res.headers.get('cache-control')).toContain('no-store')
      }
    }
    for (const ruta of [RUTA, `${RUTA}/`]) {
      const conCookie = req('GET', ruta, null, { cookie: 'next-auth.session-token=x' })
      expect((await decision(conCookie, APAGADA)).action, ruta).toBe('not-found')
    }
    // Sin ninguna variable (el entorno de hoy): también 404.
    expect((await decision(req('GET', RUTA, AG), env({}))).action).toBe('not-found')
  })

  it('bandera encendida: GET pasa; cualquier otro método → 405 con Allow: GET', async () => {
    expect((await decision(req('GET', RUTA, AG), ENCENDIDA)).action).toBe('agent')
    expect((await decision(req('GET', `${RUTA}/`, AG), ENCENDIDA)).action).toBe('agent')
    for (const method of ['POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']) {
      const r = req(method, RUTA, AG)
      const d = await decision(r, ENCENDIDA)
      expect(d.action, method).toBe('method-not-allowed')
      const res = respond(d, r)
      expect(res.status, method).toBe(405)
      expect(res.headers.get('allow')).toBe('GET')
    }
  })

  it('los tokens del PM, de Tiempos, de Marketing y de finanzas, el secreto del calendario o ninguno reciben 401', async () => {
    for (const token of [...AJENOS, 'otro-token', null]) {
      for (const method of ['GET', 'POST']) {
        const r = req(method, RUTA, token)
        const d = await decision(r, ENCENDIDA)
        expect(d.action, `${method} ${token}`).toBe('unauthenticated')
        const res = respond(d, r)
        expect(res.status, `${method} ${token}`).toBe(401)
        expect(await res.json()).toEqual({ error: 'No autenticado' })
      }
    }
  })

  it('si el hash es el de otro rol, ese token tampoco lee', async () => {
    for (const otro of AJENOS) {
      const mismo = env({ ...OTROS, ANTIGRAVITY_LECTURA: 'true', ANTIGRAVITY_TOKEN_SHA256: sha(otro) })
      expect((await decision(req('GET', RUTA, otro), mismo)).action, otro).toBe('unauthenticated')
    }
  })

  it('el token de Antigravity no alcanza ninguna otra ruta ni página', async () => {
    for (const [method, ruta] of [
      ['GET', '/api/resumen'], ['GET', '/api/planificacion'], ['GET', '/api/control'], ['GET', '/api/marketing/encargos'], ['GET', '/api/antigravity'],
      ['GET', '/api/antigravity/encargos/otra'], ['GET', '/api/antigravity/encargos.json'], ['POST', '/api/operaciones/tareas'],
      ['PATCH', '/api/operaciones/tareas/DEMO-002'], ['POST', '/api/operaciones/tiempos'], ['POST', '/api/finanzas/agente/rendimiento'],
      ['GET', '/tareas'], ['GET', '/decisiones'], ['GET', '/finanzas'],
    ] as const) {
      const r = req(method, ruta, AG)
      const d = await decision(r, ENCENDIDA)
      expect(d.action, ruta).toBe('unauthenticated')
      expect(respond(d, r).status, ruta).toBe(ruta.startsWith('/api/') ? 401 : 307)
    }
    // El calendario ICS es público para el proxy y decide su secreto en la URL: el token de Antigravity no es ese secreto.
    expect(sha(AG)).not.toBe(ENCENDIDA.CALENDARIO_ICS_TOKEN_SHA256)
  })

  it('con cookie de sesión el token no cuenta: decide la sesión', async () => {
    const r = req('GET', RUTA, AG, { cookie: 'next-auth.session-token=manipulada' })
    expect((await decision(r, ENCENDIDA)).action).toBe('unauthenticated')
  })

  it('encender Antigravity no abre la ruta de Marketing ni al revés', async () => {
    const soloAntigravity = env({ ...HASHES, ANTIGRAVITY_LECTURA: 'true' })
    expect((await decision(req('GET', '/api/marketing/encargos', MKT), soloAntigravity)).action).toBe('not-found')
    expect((await decision(req('GET', RUTA, AG), soloAntigravity)).action).toBe('agent')
    const soloMarketing = env({ ...HASHES, DIRECTOR_MKT_LECTURA: 'true' })
    expect((await decision(req('GET', RUTA, AG), soloMarketing)).action).toBe('not-found')
    expect((await decision(req('GET', '/api/marketing/encargos', MKT), soloMarketing)).action).toBe('agent')
  })
})

describe('sin permisos de escritura (criterio 3)', () => {
  it('el guard de operaciones rechaza el token de Antigravity', async () => {
    const e = env({ ...OTROS, ANTIGRAVITY_LECTURA: 'true', PROJECT_OS_WRITE_MODE: 'mock', DASHBOARD_DATA_SOURCE: 'fixtures' })
    for (const operation of ['tarea.crear', 'tiempo.crear', 'decision.crear'] as const) {
      const r = new Request(`${ORIGIN}/api/operaciones/tareas`, {
        method: 'POST', body: JSON.stringify({ requestId: '00000000-0000-4000-8000-000000000001' }),
        headers: { 'content-type': 'application/json', authorization: `Bearer ${AG}` },
      })
      const error = await evaluateWriteRequest(r, { email: null, env: e, limiter: new RateLimiter(), agentLimiter: new RateLimiter(5, 60_000), operation })
        .then(() => undefined, (x: unknown) => x)
      expect(error instanceof OperationError ? error.code : undefined, operation).toBe('no-autenticado')
    }
  })

  it('la ruta y su módulo solo importan la lectura: nada de operaciones, AUDITORIA ni escritura', () => {
    const src = (rel: string) => readFileSync(path.join(__dirname, '..', 'src', rel), 'utf8')
    const imports = (texto: string) => [...texto.matchAll(/^import [^\n]*? from '([^']+)'$/gm)].map((m) => m[1])
    const ruta = src('app/api/antigravity/encargos/route.ts')
    const modulo = src('lib/antigravity-lectura.ts')
    expect(imports(ruta)).toEqual(['next/server', '@/lib/antigravity-lectura', '@/lib/data'])
    expect(imports(modulo)).toEqual(['./types'])
    for (const texto of [ruta, modulo]) expect(texto).not.toMatch(/\bimport\(|\brequire\(|\bfetch\(/)
  })
})

describe('filtro (criterios 2 y 4)', () => {
  it('solo RESPONSABLE «Antigravity», abiertas y sin bloqueo; nunca SIG, otro responsable, cerradas ni bloqueadas', () => {
    expect(encargosDeAntigravity(TAREAS).map((t) => t.id)).toEqual(IDS)
    expect(encargosDeAntigravity([])).toEqual([])
  })

  it.each([
    ['SIG', ['SIG-120', 'SIG-121', 'SIG-122', 'sig-123']],
    ['otro responsable', ['ECO-042', 'ECO-043', 'MES-001', 'POS-091', 'POS-092', 'POS-093', 'POS-094']],
    ['cerrada', ['ECO-044', 'ECO-045', 'ECO-046', 'ECO-047']],
    ['bloqueada', ['ECO-048', 'ECO-049', 'ECO-050']],
  ])('filtro %s: ninguna sale, ni sola ni junto a una válida', (_nombre, ids) => {
    const fuera = TAREAS.filter((t) => ids.includes(t.id))
    expect(fuera.map((t) => t.id)).toEqual(ids)
    for (const t of fuera) {
      expect(encargosDeAntigravity([t]), t.id).toEqual([])
      expect(encargosDeAntigravity([TAREAS[0]!, t]).map((x) => x.id), t.id).toEqual(['ECO-041'])
    }
  })

  it('cada filtro decide por sí solo: la misma tarea sale al quitarle el motivo (caso negativo)', () => {
    const base = tarea('ECO-060', 'ECO', 'Antigravity')
    expect(encargosDeAntigravity([base]).map((t) => t.id)).toEqual(['ECO-060'])
    for (const cambio of [
      { proyectoId: 'SIG' }, { id: 'SIG-060' }, { responsable: 'Usuario' }, { responsable: null }, { estado: 'COMPLETADO' }, { estado: 'CANCELADO' },
      { estado: 'BLOQUEADO' }, { bloqueo: 'bloqueada' },
    ] satisfies Array<Partial<Tarea>>) {
      expect(encargosDeAntigravity([{ ...base, ...cambio }]), JSON.stringify(cambio)).toEqual([])
    }
  })

  it('cada encargo lleva solo los once campos de la skill encargos', () => {
    const [primero, segundo, tercero] = encargosDeAntigravity(TAREAS)
    expect(primero).toEqual({
      id: 'ECO-041', proyectoId: 'ECO', responsable: 'Antigravity', estado: 'PENDIENTE', bloqueo: null, titulo: 'Título ECO-041',
      descripcion: 'Descripción ECO-041', instrucciones: 'skill: investigar\nentregar_en: Drive «Entregas»\nObjetivo ECO-041',
      criterioTerminado: 'Criterio ECO-041', prioridad: 'ALTA', fechaLimite: '2026-12-15',
    })
    for (const encargo of [primero, segundo, tercero]) expect(Object.keys(encargo!).sort()).toEqual(CAMPOS)
    // Los valores salen tal cual: la skill vuelve a comprobar «exactamente Antigravity» y el estado.
    expect([segundo!.responsable, segundo!.estado, tercero!.responsable]).toEqual([' antigravity ', 'EN_PROGRESO', 'ANTIGRAVITY'])
  })

  it('de la hoja a la lista: las columnas de TAREAS llegan a su campo y las demás no salen', () => {
    const headers = [...TAB_HEADERS.TAREAS, TAREAS_INSTRUCCIONES]
    const fila = (celdas: Record<string, string>) => headers.map((h) => celdas[h] ?? '')
    const encargo = {
      TAREA_ID: 'ECO-070', PROYECTO_ID: 'ECO', HITO_ID: 'ECO-H9', TITULO: 'Comparar proveedores', DESCRIPCION: 'Origen: «entrega anterior»',
      TIPO: 'INVESTIGACION', ESTADO: 'pendiente', PRIORIDAD: 'media', RESPONSABLE: 'Antigravity', FECHA_PLAN: '2026-12-02',
      FECHA_LIMITE: '2026-12-20', HORAS_ESTIMADAS: '3', CRITERIO_TERMINADO: 'Tabla con fuentes', BLOQUEO: '', VERSION: '4',
      ACTUALIZADO_EN: '2026-12-01', [TAREAS_INSTRUCCIONES]: 'skill: investigar-proveedores\nentregar_en: Drive «ECO»\nObjetivo: comparar',
    }
    const ds = buildDataset({
      TAREAS: [headers, fila(encargo), fila({ ...encargo, TAREA_ID: 'SIG-070', PROYECTO_ID: 'SIG' }), fila({ ...encargo, TAREA_ID: 'ECO-071', RESPONSABLE: 'Usuario' }),
        fila({ ...encargo, TAREA_ID: 'ECO-072', ESTADO: 'COMPLETADO' }), fila({ ...encargo, TAREA_ID: 'ECO-073', BLOQUEO: 'Espera al proveedor' }),
        fila({ ...encargo, TAREA_ID: 'ECO-074', ESTADO: 'BLOQUEADO' })],
    }, { source: 'fixtures', fetchedAt: 0 })
    expect(ds.tabs.TAREAS.ok).toBe(true)
    expect(ds.tareas).toHaveLength(6)
    expect(encargosDeAntigravity(ds.tareas)).toEqual([{
      id: 'ECO-070', proyectoId: 'ECO', responsable: 'Antigravity', estado: 'PENDIENTE', bloqueo: null, titulo: 'Comparar proveedores',
      descripcion: 'Origen: «entrega anterior»', instrucciones: 'skill: investigar-proveedores\nentregar_en: Drive «ECO»\nObjetivo: comparar',
      criterioTerminado: 'Tabla con fuentes', prioridad: 'MEDIA', fechaLimite: '2026-12-20',
    }])
  })
})

describe('ruta GET /api/antigravity/encargos (criterios 1 a 4)', () => {
  const KEYS = ['ANTIGRAVITY_LECTURA', 'TIEMPOS_AGENTE', 'DIRECTOR_MKT_LECTURA', 'PLANIFICACION_ICS', ...Object.keys(HASHES)]
  const saved: Record<string, string | undefined> = {}
  beforeAll(() => {
    for (const key of KEYS) saved[key] = process.env[key]
    Object.assign(process.env, OTROS)
  })
  afterAll(() => {
    for (const key of KEYS) {
      if (saved[key] === undefined) delete process.env[key]
      else process.env[key] = saved[key]
    }
  })
  const get = async (token: string | null, extra: Record<string, string> = {}) => {
    const { GET } = await import('@/app/api/antigravity/encargos/route')
    return GET(new Request(`${ORIGIN}${RUTA}`, { headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...extra } }))
  }

  it('bandera apagada: 404 aunque el token sea el de Antigravity, sin leer la hoja', async () => {
    hoja.falla = true // si la ruta leyera la hoja antes de mirar la bandera, respondería 503
    try {
      for (const valor of [undefined, '', 'TRUE', 'on', '1']) {
        if (valor === undefined) delete process.env.ANTIGRAVITY_LECTURA
        else process.env.ANTIGRAVITY_LECTURA = valor
        for (const token of [AG, ...AJENOS, null]) {
          const res = await get(token)
          expect(res.status, `${valor} ${token}`).toBe(404)
          expect(await res.json()).toEqual({ error: 'No encontrado' })
        }
      }
    } finally {
      hoja.falla = false
    }
  })

  it('bandera encendida: el token propio lee solo sus encargos; los demás tokens y la sesión, 401', async () => {
    process.env.ANTIGRAVITY_LECTURA = 'true'
    const ok = await get(AG)
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
    const texto = await ok.text()
    const cuerpo = JSON.parse(texto) as { encargos: Array<Record<string, unknown>> }
    expect(Object.keys(cuerpo)).toEqual(['encargos'])
    expect(cuerpo.encargos.map((t) => t.id)).toEqual(IDS)
    for (const t of cuerpo.encargos) expect(Object.keys(t).sort()).toEqual(CAMPOS)
    expect(texto).not.toMatch(/SIG|DEC-|decisi|intern|Usuario|Director|Claude|taller|COMPLETADO|CANCELADO|BLOQUEADO|Espera|Falta|fixtures/i)
    for (const token of [...AJENOS, 'otro-token', null]) {
      const res = await get(token)
      expect(res.status, String(token)).toBe(401)
      expect(await res.json()).toEqual({ error: 'No autenticado' })
    }
    expect((await get(AG, { cookie: 'next-auth.session-token=x' })).status).toBe(401)
  })

  it('token ajeno: 401 sin leer la hoja', async () => {
    process.env.ANTIGRAVITY_LECTURA = 'true'
    hoja.falla = true
    try {
      for (const token of [...AJENOS, null]) expect((await get(token)).status, String(token)).toBe(401)
      const sinHoja = await get(AG)
      expect(sinHoja.status).toBe(503)
      expect(Object.keys(await sinHoja.json()).sort()).toEqual(['code', 'error'])
    } finally {
      hoja.falla = false
    }
  })

  it('solo exporta GET (Next responde 405 a los demás métodos)', async () => {
    const mod = await import('@/app/api/antigravity/encargos/route')
    expect(Object.keys(mod).filter((k) => /^[A-Z]+$/.test(k))).toEqual(['GET'])
  })
})

describe('render.mjs (la bandera solo la pone el propietario)', () => {
  const template = readFileSync(path.join(__dirname, '..', 'deploy', 'cloudrun', 'service.template.yaml'), 'utf8')
  const VARS = {
    SERVICE_NAME: 'project-os-dashboard', PROJECT_ID: 'project-os-511102', REGION: 'northamerica-south1',
    IMAGE: `us-docker.pkg.dev/proj-os-1/repo/dash@sha256:${'a'.repeat(64)}`, RUNTIME_SA: 'runtime@project-os-511102.iam.gserviceaccount.com',
    SERVICE_URL: 'https://dash.example.com', OAUTH_CLIENT_ID: '123-abc.apps.googleusercontent.com', SECRET_VERSION_NEXTAUTH: '1',
    SECRET_VERSION_OAUTH: '1', SECRET_VERSION_ALLOWLIST: '1',
  }
  const ON = { ...VARS, ANTIGRAVITY_LECTURA: 'true', SECRET_VERSION_ANTIGRAVITY: '3' }

  it('sin la bandera el YAML no cambia; con ella agrega la bandera y el hash desde Secret Manager', () => {
    const sin = render(template, VARS)
    expect(sin).not.toContain('ANTIGRAVITY')
    expect(render(template, { ...VARS, ANTIGRAVITY_LECTURA: ' ', SECRET_VERSION_ANTIGRAVITY: '' })).toBe(sin)
    const con = render(template, ON)
    expect(con).toMatch(new RegExp(
      "- name: ANTIGRAVITY_LECTURA\\n\\s+value: 'true'\\n\\s+- name: ANTIGRAVITY_TOKEN_SHA256\\n\\s+valueFrom:\\n\\s+secretKeyRef:\\n" +
      "\\s+name: project-os-antigravity-token-sha256\\n\\s+key: '3'\\n",
    ))
    // Solo añade su bloque: al quitarlo queda, byte a byte, el YAML sin la bandera.
    expect(con.replace(/ +- name: ANTIGRAVITY_LECTURA\n[\s\S]*?key: '3'\n/, '')).toBe(sin)
  })

  it.each([
    [{ ANTIGRAVITY_LECTURA: 'TRUE' }, 'ANTIGRAVITY_LECTURA solo admite true'],
    [{ ANTIGRAVITY_LECTURA: 'on' }, 'ANTIGRAVITY_LECTURA solo admite true'],
    [{ ANTIGRAVITY_LECTURA: '' }, 'van juntas'],
    [{ SECRET_VERSION_ANTIGRAVITY: '' }, 'van juntas'],
    [{ SECRET_VERSION_ANTIGRAVITY: 'latest' }, 'SECRET_VERSION_ANTIGRAVITY no tiene el formato esperado'],
  ])('rechaza %o', (cambio, mensaje) => {
    expect(() => render(template, { ...ON, ...cambio })).toThrow(mensaje)
  })
})

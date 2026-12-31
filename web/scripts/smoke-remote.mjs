#!/usr/bin/env node
/**
 * Smoke test SIN SESIÓN contra un despliegue (p. ej. Cloud Run), para ejecutar manualmente
 * solo después de que el usuario autorice el despliegue:
 *
 *   node scripts/smoke-remote.mjs --url https://SERVICIO-NUMERO.REGION.run.app
 *
 * - No inicia sesión, no emite cookies y no lee datos: solo verifica que lo privado está cerrado.
 * - Solo usa GET: nunca envía un método de escritura, ni siquiera a las APIs de operaciones (V1.4), que
 *   el proxy rechaza sin sesión antes de llegar al manejador.
 * - Cubre todas las páginas privadas y APIs de V1.2–V1.6 (la lista se valida en tests/deploy-docs.test.ts).
 * - Imprime únicamente códigos de estado y OK/FALLA; nunca cuerpos de respuesta.
 * - No se ejecuta en CI.
 * - Es una prueba de acceso SIN SESIÓN: no sustituye el login real con OAuth, la validación de los datos de Sheets
 *   ni la revisión de la facturación (docs/operacion-v1-6/README.md).
 */
const arg = process.argv.indexOf('--url')
const raw = arg > -1 ? process.argv[arg + 1] : undefined
if (!raw) {
  console.error('Uso: node scripts/smoke-remote.mjs --url https://…')
  process.exit(2)
}
const base = new URL(raw)
if (base.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(base.hostname)) {
  console.error('La URL debe ser HTTPS.')
  process.exit(2)
}
const origin = base.origin

const results = []
const check = (name, ok, detail) => results.push({ name, ok, detail })
const get = (path) => fetch(origin + path, { redirect: 'manual', headers: { 'user-agent': 'project-os-smoke' } })

const health = await get('/api/health')
const healthBody = await health.json().catch(() => ({}))
check('/api/health → 200 {"status":"ok"}', health.status === 200 && healthBody.status === 'ok', health.status)

const PRIVATE_PAGES = [
  '/', '/estado', '/ordenes', '/metricas', '/agentes', '/proyectos', '/proyectos/POS', '/tareas', '/actividad', '/capacidad', '/planificacion', '/control', '/operaciones', '/eco', '/eco/semana', '/eco/pipeline', '/eco/cotizaciones', '/finanzas',
  '/tareas/nueva', '/tareas/POS-001/editar', '/tiempos/nuevo', '/decisiones/nueva', '/ordenes/nueva',
]
const PRIVATE_APIS = [
  '/api/resumen', '/api/planificacion', '/api/control', '/api/operaciones/tareas', '/api/operaciones/tareas/POS-001', '/api/operaciones/tareas/POS-001/completar',
  '/api/operaciones/tiempos', '/api/operaciones/ideas', '/api/operaciones/capacidad', '/api/operaciones/plan-dia', '/api/operaciones/escenarios', '/api/operaciones/escenarios/archivar', '/api/operaciones/decisiones', '/api/operaciones/ordenes', '/api/operaciones/ordenes/ORD-POS-001',
  '/api/operaciones/ordenes/atascos', '/api/operaciones/ordenes/ORD-POS-001/ejecutar', '/api/operaciones/ordenes/ORD-POS-001/supervision', '/api/operaciones/ordenes/ORD-POS-001/modelo-sesion',
  '/api/finanzas/movimientos', '/api/finanzas/recurrentes/confirmar',
  '/api/finanzas/agente/rendimiento', '/api/finanzas/agente/cargo-extra',
  '/api/eco/pipeline/productos', '/api/eco/pipeline/productos/PRD-0001', '/api/eco/pipeline/productos/PRD-0001/etapa',
  '/api/eco/pipeline/proveedores', '/api/eco/pipeline/proveedores/PRV-0001', '/api/eco/pipeline/cotizaciones', '/api/eco/pipeline/cotizaciones/pedir',
  '/api/eco/pipeline/cotizaciones/COT-0001', '/api/eco/pipeline/embarques', '/api/eco/pipeline/embarques/EMB-0001',
  '/api/eco/pipeline/bandeja/BAN-0001/confirmar', '/api/eco/pipeline/bandeja/BAN-0001/rechazar',
]

for (const path of PRIVATE_PAGES) {
  const res = await get(path)
  const location = res.headers.get('location') ?? ''
  check(`${path} sin sesión → redirección a /login`, res.status >= 300 && res.status < 400 && location.includes('/login'), res.status)
  await res.body?.cancel()
}

// ORD-POS-241: la lectura de atascos del PM no usa sesión; sin token, 404 (apagada) o 401 (encendida), sin datos.
const ATASCOS = '/api/operaciones/ordenes/atascos'
for (const path of PRIVATE_APIS) {
  const api = await get(path)
  const apiBody = await api.json().catch(() => ({}))
  const sinDatos = Object.keys(apiBody).join() === 'error'
  if (path === ATASCOS) check(`${path} sin token → 404 o 401 sin datos`, [401, 404].includes(api.status) && sinDatos, api.status)
  else check(`${path} sin sesión → 401 sin datos`, api.status === 401 && sinDatos, api.status)
}

// ORD-POS-142: el calendario ICS no pide sesión; sin token responde 404 (encendido o apagado) y nunca el calendario.
const ics = await get('/api/planificacion/calendario.ics')
const icsBody = await ics.text().catch(() => '')
check('/api/planificacion/calendario.ics sin token → 404 sin calendario', ics.status === 404 && !icsBody.includes('BEGIN:VCALENDAR'), ics.status)

// ORD-POS-170: los encargos del Director de Marketing no usan sesión; sin token, 404 (apagada) o 401 (encendida), sin datos.
const mkt = await get('/api/marketing/encargos')
const mktBody = await mkt.json().catch(() => ({}))
check('/api/marketing/encargos sin token → 404 o 401 sin datos', [401, 404].includes(mkt.status) && Object.keys(mktBody).join() === 'error', mkt.status)

// ORD-POS-185: los encargos de Antigravity tampoco usan sesión; sin token, 404 (apagada) o 401 (encendida), sin datos.
const antigravity = await get('/api/antigravity/encargos')
const antigravityBody = await antigravity.json().catch(() => ({}))
check('/api/antigravity/encargos sin token → 404 o 401 sin datos', [401, 404].includes(antigravity.status) && Object.keys(antigravityBody).join() === 'error', antigravity.status)

const login = await get('/login')
check('/login → 200', login.status === 200, login.status)
check('Strict-Transport-Security', (login.headers.get('strict-transport-security') ?? '').includes('max-age='), '')
check('Cache-Control no-store', (login.headers.get('cache-control') ?? '').includes('no-store'), '')
check('X-Frame-Options DENY', login.headers.get('x-frame-options') === 'DENY', '')
await login.body?.cancel()

const session = await get('/api/auth/session')
check('/api/auth/session sin sesión → {}', (await session.text()).trim() === '{}', session.status)

for (const r of results) console.log(`${r.ok ? 'OK   ' : 'FALLA'} ${r.name}${r.ok ? '' : ` (HTTP ${r.detail})`}`)
const failed = results.filter((r) => !r.ok).length
console.log(`\n${results.length - failed}/${results.length} comprobaciones correctas.`)
process.exit(failed ? 1 : 0)

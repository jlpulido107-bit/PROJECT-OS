import type { Tarea } from './types'

/**
 * Antigravity (ORD-POS-185, DEC-POS-052): lectura de sus encargos por GET /api/antigravity/encargos con un token propio.
 * Apagado por defecto: la ruta responde 404 sin ANTIGRAVITY_LECTURA=true exacto, que pone únicamente el propietario con
 * deploy.sh, y el token solo entra con ANTIGRAVITY_TOKEN_SHA256 (montado desde Secret Manager) distinto de los hashes del
 * PM, de Tiempos, del agente de finanzas, del calendario ICS y del Director de Marketing. No da ningún permiso de
 * escritura. Solo Web Crypto: lo usan el proxy y la ruta. Mismo patrón que director-mkt-lectura.ts (ORD-POS-170).
 */

/** Única ruta del token de Antigravity; cualquier método distinto de GET recibe 405. */
export const ANTIGRAVITY_RUTA = /^\/api\/antigravity\/encargos\/?$/

const HEX64 = /^[0-9a-f]{64}$/
const NEXTAUTH_SESSION_COOKIE = /next-auth\.session-token/
const normal = (hash: string | undefined) => (hash ?? '').trim().toLowerCase()

/** Bandera del propietario: solo el valor exacto `true`. */
export function antigravityLecturaHabilitada(env: NodeJS.ProcessEnv = process.env): boolean {
  return env.ANTIGRAVITY_LECTURA === 'true'
}

/** Hash esperado del token, o null: bandera apagada, hash sin formato o igual al de otro token (ese token entraría aquí). */
export function antigravityTokenHash(env: NodeJS.ProcessEnv = process.env): string | null {
  if (!antigravityLecturaHabilitada(env)) return null
  const hash = normal(env.ANTIGRAVITY_TOKEN_SHA256)
  if (!HEX64.test(hash)) return null
  for (const otro of [
    env.PM_AGENT_TOKEN_SHA256, env.TIEMPOS_AGENTE_TOKEN_SHA256, env.FINANZAS_AGENTE_TOKEN_SHA256, env.CALENDARIO_ICS_TOKEN_SHA256,
    env.DIRECTOR_MKT_TOKEN_SHA256,
  ]) {
    if (hash === normal(otro)) return null
  }
  return hash
}

/** Comparación en tiempo constante de dos cadenas hex del mismo largo. */
function sameHex(a: string, b: string): boolean {
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return diff === 0
}

/**
 * La petición trae `Authorization: Bearer` con el token de Antigravity, sin cookie de sesión y con la bandera encendida.
 * No mira ruta ni método: eso lo deciden el proxy y la ruta.
 */
export async function esTokenDeAntigravity(headers: Headers, env: NodeJS.ProcessEnv = process.env): Promise<boolean> {
  const expected = antigravityTokenHash(env)
  if (!expected) return false
  if (NEXTAUTH_SESSION_COOKIE.test(headers.get('cookie') ?? '')) return false
  const token = /^Bearer (\S+)$/.exec(headers.get('authorization') ?? '')?.[1]
  if (!token) return false
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token))
  const actual = Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('')
  return sameHex(actual, expected)
}

/**
 * Lo único que sale de cada tarea (criterio 2): los campos que usa la skill `encargos` de Antigravity
 * (docs/antigravity/skill-encargos.md). Sin hito, tipo, fecha de plan, horas, versión ni marcas de tiempo.
 */
export interface EncargoAntigravity {
  id: string
  proyectoId: string | null
  responsable: string | null
  estado: string | null
  bloqueo: string | null
  titulo: string | null
  descripcion: string | null
  instrucciones: string | null
  criterioTerminado: string | null
  prioridad: string | null
  fechaLimite: string | null
}

const RESPONSABLE = 'antigravity'
/** SIG nunca sale (docs/encargos-antigravity.md): trata datos clínicos y nutricionales. */
const PROYECTO_EXCLUIDO = 'SIG'
/** Abierta, como la define la skill `encargos`: cualquier otro estado, o ninguno, no sale. */
const ESTADOS_ABIERTOS = new Set(['PENDIENTE', 'EN_PROGRESO'])
const clave = (v: string | null) => (v ?? '').trim()

/**
 * Encargos que Antigravity puede trabajar: RESPONSABLE «Antigravity» y nada más en la celda (sin distinguir mayúsculas ni
 * espacios al borde), fuera de SIG, abiertas y sin bloqueo. No usa `esDeAntigravity` (planning/rules.ts): esa regla es
 * amplia a propósito, para no contar como del propietario una tarea que nombre a Antigravity; aquí se entrega el
 * contenido de la tarea, y solo sale la que la convención llama encargo. SIG se descarta por PROYECTO_ID y, por si una
 * fila lo trae mal, también por un TAREA_ID que empiece por `SIG-`.
 */
export function encargosDeAntigravity(tareas: readonly Tarea[]): EncargoAntigravity[] {
  return tareas
    .filter((t) => clave(t.responsable).toLowerCase() === RESPONSABLE
      && clave(t.proyectoId).toUpperCase() !== PROYECTO_EXCLUIDO && !/^SIG-/i.test(clave(t.id))
      && ESTADOS_ABIERTOS.has(clave(t.estado).toUpperCase())
      && clave(t.bloqueo) === '')
    .map((t) => ({
      id: t.id, proyectoId: t.proyectoId, responsable: t.responsable, estado: t.estado, bloqueo: t.bloqueo, titulo: t.titulo,
      descripcion: t.descripcion, instrucciones: t.instrucciones, criterioTerminado: t.criterioTerminado, prioridad: t.prioridad,
      fechaLimite: t.fechaLimite,
    }))
}

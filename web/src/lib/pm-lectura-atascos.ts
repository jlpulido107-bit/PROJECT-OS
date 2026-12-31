import { urlGithub } from './estado'
import { estadoOrden } from './ordenes'
import type { Orden } from './types'

/**
 * Lectura de órdenes atascadas para el PM (ORD-POS-241, POS-090; DEC-POS-014): GET /api/operaciones/ordenes/atascos con
 * el token que el PM ya tiene (PM_AGENT_TOKEN_SHA256). Apagada por defecto: la ruta responde 404 a todos sin
 * PM_LECTURA_ATASCOS=true exacto, que pone únicamente el propietario con deploy.sh y con una DEC-POS aprobada. Sin token
 * ni secreto nuevos y sin escritura: no importa nada de operaciones. Solo Web Crypto: lo usan el proxy y la ruta.
 */

/** Única ruta de esta lectura; con la bandera, cualquier método distinto de GET recibe 405. */
export const PM_ATASCOS_RUTA = /^\/api\/operaciones\/ordenes\/atascos\/?$/

/** Horas en ENVIADA sin PR a partir de las cuales una orden se cuenta como atascada (parte diario: «24 h ENVIADA sin PR»). */
export const HORAS_ATASCO = 24

const HEX64 = /^[0-9a-f]{64}$/
const NEXTAUTH_SESSION_COOKIE = /next-auth\.session-token/
/** Formato de ORDEN_ID (ordenes.ts): una fila con otro texto en el ID no sale, para no devolver texto libre. */
const ORDEN_ID = /^ORD-[A-Z]{2,5}-\d{3,}$/
const HORA_MS = 3_600_000

/** Bandera del propietario: solo el valor exacto `true`. */
export function pmLecturaAtascosHabilitada(env: NodeJS.ProcessEnv = process.env): boolean {
  return env.PM_LECTURA_ATASCOS === 'true'
}

/** Comparación en tiempo constante de dos cadenas hex del mismo largo. */
function sameHex(a: string, b: string): boolean {
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return diff === 0
}

/**
 * La petición trae `Authorization: Bearer` con el token del PM, sin cookie de sesión y con la bandera encendida. No mira
 * ruta ni método: eso lo deciden el proxy y la ruta.
 */
export async function esTokenDelPmParaAtascos(headers: Headers, env: NodeJS.ProcessEnv = process.env): Promise<boolean> {
  if (!pmLecturaAtascosHabilitada(env)) return false
  const expected = (env.PM_AGENT_TOKEN_SHA256 ?? '').trim().toLowerCase()
  if (!HEX64.test(expected)) return false
  if (NEXTAUTH_SESSION_COOKIE.test(headers.get('cookie') ?? '')) return false
  const token = /^Bearer (\S+)$/.exec(headers.get('authorization') ?? '')?.[1]
  if (!token) return false
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token))
  const actual = Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('')
  return sameHex(actual, expected)
}

/** Lo único que sale de cada orden (criterio 2): sin título, notas ni otro texto libre de la hoja. */
export interface OrdenAtascada {
  ordenId: string
  /**
   * `atascada`: más de 24 h desde ACTUALIZADO_EN. `atascada (precisión de día)`: la celda solo trae el día y ya pasaron
   * más de 24 h desde que ese día terminó. `sin fecha`: ACTUALIZADO_EN vacío o no reconocido. La precisión va aquí y no
   * en un campo aparte porque el criterio 2 fija cuatro campos.
   */
  tipo: 'atascada' | 'atascada (precisión de día)' | 'sin fecha'
  /**
   * Horas enteras (hacia abajo) desde ACTUALIZADO_EN; null si es `sin fecha`. Con precisión de día se cuentan desde el
   * inicio de ese día en Mérida: es el máximo posible, y el valor real puede ser hasta 24 h menor.
   */
  horas: number | null
  /** Solo https://github.com/… (urlGithub); cualquier otra, null. */
  issueUrl: string | null
}

/**
 * Órdenes en ENVIADA, sin PR_URL y con ACTUALIZADO_EN de hace más de 24 h, respecto de `ahoraMs`. El dashboard escribe esa
 * celda solo con el día (todayInMerida): como no dice a qué hora cambió, las 24 h se cuentan desde el final de ese día en
 * Mérida, para no adelantar nunca una alarma. Las de 24 h o menos (o futuras) no salen; las de fecha vacía o no reconocida
 * salen como `sin fecha`. Orden: más horas primero; las `sin fecha`, al final, por ID.
 *
 * «Sin PR_URL» es sin una URL http(s) válida: un texto que no lo es («pendiente», «#521») llega como null (parseSafeUrl) y
 * cuenta como sin PR, porque no lleva a ningún PR. Así la orden sale en la lista en vez de ocultarse por una celda mal escrita.
 */
export function ordenesAtascadas(ordenes: readonly Orden[], ahoraMs: number): OrdenAtascada[] {
  const lista: OrdenAtascada[] = []
  for (const o of ordenes) {
    if (!ORDEN_ID.test(o.id) || estadoOrden(o.estado) !== 'ENVIADA' || o.prUrl) continue
    const instante = o.actualizadoEnInstante
    const issueUrl = urlGithub(o.issueUrl)
    if (!instante) {
      lista.push({ ordenId: o.id, tipo: 'sin fecha', horas: null, issueUrl })
      continue
    }
    const transcurrido = ahoraMs - instante.epochMs
    // Solo el día: epochMs es su inicio en Mérida, así que se suman las 24 h del propio día (Mérida no tiene horario de verano).
    const umbral = instante.hasTime ? HORAS_ATASCO : 24 + HORAS_ATASCO
    if (transcurrido > umbral * HORA_MS) {
      const tipo = instante.hasTime ? 'atascada' : 'atascada (precisión de día)'
      lista.push({ ordenId: o.id, tipo, horas: Math.floor(transcurrido / HORA_MS), issueUrl })
    }
  }
  return lista.sort((a, b) => (b.horas ?? -1) - (a.horas ?? -1) || a.ordenId.localeCompare(b.ordenId))
}

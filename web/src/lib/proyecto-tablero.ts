import { isBlocked, sortTasks, taskState } from './aggregate'
import { addDays } from './dates'
import { urlGithub } from './estado'
import { esDelPropietario } from './inicio'
import { ESTADOS_ORDEN, estadoOrden, SIGUIENTE_PASO, vistaOrden } from './ordenes'
import { issueSinPr, ordenesPorTarea } from './proyecto-espacio'
import type { Dataset, Decision, Orden, Tarea } from './types'

/**
 * Tablero del espacio de proyecto (ORD-POS-235, DEC-POS-061): columnas por estado al estilo de Jira y «Te toca a ti».
 * Funciones puras sobre lo que la página ya leyó (TAREAS, ORDENES_CODEX, DECISIONES, HITOS): no leen ni escriben.
 *
 * Reglas, de la primera que aplica a la última (una tarea va en una sola columna):
 * 1. Te toca a ti: alguna orden del proyecto de la tarea está en el grupo «tu-turno» de /ordenes (SIGUIENTE_PASO de
 *    lib/ordenes.ts: BORRADOR, APROBADA o REVISADA, del propietario), o la tarea está abierta y es del propietario
 *    (`esDelPropietario` de Inicio, con RESPONSABLE escrito). Además: las órdenes «tu-turno» del proyecto sin tarea del
 *    proyecto y las DECISIONES en PENDIENTE del proyecto, cada una con su tarjeta.
 * 2. Listo: tarea con ESTADO COMPLETADO o CANCELADO (`taskState` = cerrada). Se muestran las de ACTUALIZADO_EN en los
 *    últimos DIAS_LISTO días (hora de Mérida); las demás, con el enlace a todas.
 * 3. Bloqueadas: BLOQUEO no vacío o ESTADO BLOQUEADO, sin cerrar (`isBlocked`, y también con BLOQUEO y sin ESTADO).
 * 4. En revisión: alguna orden de la tarea en PR_ABIERTO.
 * 5. En curso: ESTADO EN_PROGRESO, o alguna orden de la tarea en ENVIADA (Claude la ejecuta: grupo «en-curso» de /ordenes).
 * 6. Por hacer: lo demás (PENDIENTE, sin ESTADO u otro estado abierto).
 */

export const COLUMNAS = ['te-toca', 'por-hacer', 'en-curso', 'en-revision', 'bloqueadas', 'listo'] as const
export type ColumnaId = (typeof COLUMNAS)[number]

export const TITULO_COLUMNA: Record<ColumnaId, string> = {
  'te-toca': 'Te toca a ti',
  'por-hacer': 'Por hacer',
  'en-curso': 'En curso',
  'en-revision': 'En revisión',
  bloqueadas: 'Bloqueadas',
  listo: 'Listo',
}

export const REGLA_COLUMNA: Record<ColumnaId, string> = {
  'te-toca': 'Órdenes que esperan tu aprobación, envío o fusión; decisiones pendientes y tareas a tu nombre.',
  'por-hacer': 'Tareas abiertas sin trabajo en curso.',
  'en-curso': 'ESTADO EN_PROGRESO u orden ENVIADA.',
  'en-revision': 'Orden en PR_ABIERTO.',
  bloqueadas: 'BLOQUEO escrito o ESTADO BLOQUEADO.',
  listo: 'COMPLETADO o CANCELADO.',
}

/** Días de la ventana de Listo: hoy y los 13 anteriores. */
export const DIAS_LISTO = 14

/** `?listo=todas` muestra todas las tareas de Listo; cualquier otro valor, solo las de la ventana. */
export const listoTodas = (raw: string | string[] | undefined) => (Array.isArray(raw) ? raw[0] : raw)?.trim().toLowerCase() === 'todas'

const enTuTurno = (o: Orden) => vistaOrden(o, { tareas: [] }).grupo === 'tu-turno'
const delProyecto = (proyectoId: string) => (o: Orden) => o.proyectoId === proyectoId

/** La columna de una tarea según la regla de arriba. `ordenes` son las de su TAREA_ID. */
export function columnaDeTarea(t: Tarea, ordenes: Orden[], proyectoId: string): ColumnaId {
  if (ordenes.some((o) => delProyecto(proyectoId)(o) && enTuTurno(o))) return 'te-toca'
  if (taskState(t) === 'abierta' && t.responsable !== null && esDelPropietario(t)) return 'te-toca'
  if (taskState(t) === 'cerrada') return 'listo'
  if (isBlocked(t) || t.bloqueo !== null) return 'bloqueadas'
  if (ordenes.some((o) => o.estado === 'PR_ABIERTO')) return 'en-revision'
  if (t.estado === 'EN_PROGRESO' || ordenes.some((o) => o.estado === 'ENVIADA')) return 'en-curso'
  return 'por-hacer'
}

export interface Accion {
  texto: string
  href: string
  externo: boolean
  /** Lo que dice SIGUIENTE_PASO, para el lector de pantalla y el título. */
  detalle?: string
}

const numeroPr = (url: string | null) => (url ? /\/pull\/(\d+)(?:[/?#]|$)/.exec(url)?.[1] ?? null : null)
const anclaOrden = (id: string) => `/ordenes#orden-${encodeURIComponent(id)}`

/** Qué acción espera una orden en «tu-turno» y dónde se hace. */
export function accionDeOrden(o: Orden): Accion | null {
  const estado = estadoOrden(o.estado)
  if (!estado || SIGUIENTE_PASO[estado].quien !== 'propietario') return null
  const detalle = SIGUIENTE_PASO[estado].texto
  if (estado === 'BORRADOR') return { texto: `Aprobar ${o.id}`, href: anclaOrden(o.id), externo: false, detalle }
  if (estado === 'APROBADA') return { texto: `Enviar ${o.id}`, href: anclaOrden(o.id), externo: false, detalle }
  const pr = urlGithub(o.prUrl)
  const n = numeroPr(pr)
  return n && pr
    ? { texto: `Fusionar PR #${n}`, href: pr, externo: true, detalle: `${detalle} (${o.id})` }
    : { texto: `Fusionar o cerrar el PR de ${o.id}`, href: anclaOrden(o.id), externo: false, detalle }
}

/**
 * Estado más atrasado de las órdenes de una tarea: el primero en el orden de ESTADOS_ORDEN, sin contar CANCELADA
 * (salvo que todas lo estén). Las órdenes con ESTADO no válido no cuentan; si no queda ninguna, null.
 */
export function estadoMasAtrasado(ordenes: Orden[]): string | null {
  const validos = ordenes.map((o) => estadoOrden(o.estado)).filter((e) => e !== null)
  const vivos = validos.filter((e) => e !== 'CANCELADA')
  const lista = vivos.length ? vivos : validos
  if (!lista.length) return null
  return lista.reduce((a, b) => (ESTADOS_ORDEN.indexOf(b) < ESTADOS_ORDEN.indexOf(a) ? b : a))
}

export interface OrdenTarjeta { id: string; nombre: string | null; estado: string | null; prUrl: string | null; issueUrl: string | null }

export type TarjetaTablero =
  | {
      tipo: 'tarea'
      id: string
      nombre: string | null
      estado: string | null
      prioridad: string | null
      responsable: string | null
      hito: { id: string; nombre: string | null } | null
      ordenes: OrdenTarjeta[]
      estadoAtrasado: string | null
      acciones: Accion[]
    }
  | { tipo: 'orden'; id: string; nombre: string | null; estado: string | null; tareaId: string | null; acciones: Accion[] }
  | { tipo: 'decision'; id: string; nombre: string | null; fecha: string | null; acciones: Accion[] }

export interface Columna {
  id: ColumnaId
  titulo: string
  regla: string
  tarjetas: TarjetaTablero[]
  /** Tarjetas de la columna; null si falta alguna de sus fuentes (nunca 0 ni un conteo parcial por falta de datos). */
  cuenta: number | null
  /** Fuentes que faltan para esta columna. */
  avisos: string[]
  /** Solo Listo: tareas cerradas fuera de la ventana que no se muestran. */
  ocultas?: number
}

export interface Tablero {
  columnas: Columna[]
  /** Tareas del proyecto; null si falta la pestaña TAREAS. */
  total: number | null
}

type Fuentes = Pick<Dataset, 'tareas' | 'ordenes' | 'decisiones' | 'hitos' | 'tabs'>

const sinPestana = (tab: string) => `La pestaña ${tab} no está disponible: esta columna puede estar incompleta.`

/** Las seis columnas del tablero del proyecto. `hoy` es la fecha civil de Mérida (todayInMerida). */
export function tableroProyecto(proyectoId: string, ds: Fuentes, hoy: string, todasListo = false): Tablero {
  const tareasOk = ds.tabs.TAREAS.ok
  const ordenesOk = ds.tabs.ORDENES_CODEX.ok
  const decisionesOk = ds.tabs.DECISIONES.ok
  const tareas = sortTasks(ds.tareas.filter((t) => t.proyectoId === proyectoId))
  const ids = new Set(tareas.map((t) => t.id))
  const grupos = ordenesPorTarea(ds.ordenes.filter((o) => o.tareaId !== null && ids.has(o.tareaId)))
  const nombreHito = new Map(ds.hitos.map((h) => [h.id, h.nombre]))
  const desde = addDays(hoy, -(DIAS_LISTO - 1))

  const porColumna = new Map<ColumnaId, TarjetaTablero[]>(COLUMNAS.map((c) => [c, []]))
  let ocultas = 0
  for (const t of tareas) {
    const ordenes = grupos.get(t.id) ?? []
    const columna = columnaDeTarea(t, ordenes, proyectoId)
    if (columna === 'listo' && !todasListo) {
      const fecha = t.actualizadoEn?.date ?? null
      if (fecha === null || fecha < desde || fecha > hoy) {
        ocultas++
        continue
      }
    }
    const acciones: Accion[] = columna !== 'te-toca' ? [] : [
      ...ordenes.filter((o) => delProyecto(proyectoId)(o) && enTuTurno(o)).map(accionDeOrden).filter((a) => a !== null),
      ...(taskState(t) === 'abierta' && t.responsable !== null && esDelPropietario(t)
        ? [{ texto: 'Tarea a tu nombre', href: `/tareas/${encodeURIComponent(t.id)}/editar`, externo: false }]
        : []),
    ]
    porColumna.get(columna)!.push({
      tipo: 'tarea',
      id: t.id,
      nombre: t.titulo,
      estado: t.estado,
      prioridad: t.prioridad,
      responsable: t.responsable,
      hito: t.hitoId ? { id: t.hitoId, nombre: nombreHito.get(t.hitoId) ?? null } : null,
      ordenes: ordenes.map((o) => ({ id: o.id, nombre: o.titulo, estado: o.estado, prUrl: urlGithub(o.prUrl), issueUrl: issueSinPr(o) })),
      estadoAtrasado: estadoMasAtrasado(ordenes),
      acciones,
    })
  }

  // Órdenes «tu-turno» del proyecto sin tarea del proyecto: /ordenes las muestra en «Te toca», aquí también.
  const sueltas = ds.ordenes
    .filter((o) => delProyecto(proyectoId)(o) && enTuTurno(o) && !(o.tareaId !== null && ids.has(o.tareaId)))
    .sort((a, b) => a.id.localeCompare(b.id, 'es', { numeric: true }))
  for (const o of sueltas) {
    porColumna.get('te-toca')!.push({
      tipo: 'orden', id: o.id, nombre: o.titulo, estado: o.estado, tareaId: o.tareaId, acciones: [accionDeOrden(o)!],
    })
  }
  const pendientes: Decision[] = ds.decisiones
    .filter((d) => d.proyectoId === proyectoId && d.estado === 'PENDIENTE')
    .sort((a, b) => a.id.localeCompare(b.id, 'es', { numeric: true }))
  for (const d of pendientes) {
    porColumna.get('te-toca')!.push({
      tipo: 'decision', id: d.id, nombre: d.asunto, fecha: d.fecha,
      acciones: [{
        texto: `Decidir ${d.id}`,
        href: `/proyectos/${encodeURIComponent(proyectoId)}?vista=resumen#decision-${encodeURIComponent(d.id)}`,
        externo: false,
      }],
    })
  }

  const columnas = COLUMNAS.map((id): Columna => {
    const tarjetas = porColumna.get(id)!
    // Las órdenes deciden la columna de cada tarea (regla 1), así que sin ellas ninguna columna es fiable.
    const avisos: string[] = []
    if (!tareasOk) avisos.push(sinPestana('TAREAS'))
    if (!ordenesOk) avisos.push(sinPestana('ORDENES_CODEX'))
    if (!decisionesOk && id === 'te-toca') avisos.push(sinPestana('DECISIONES'))
    return {
      id, titulo: TITULO_COLUMNA[id], regla: REGLA_COLUMNA[id], tarjetas,
      cuenta: avisos.length ? null : tarjetas.length, avisos,
      ...(id === 'listo' ? { ocultas } : {}),
    }
  })
  return { columnas, total: tareasOk ? tareas.length : null }
}

/** Iniciales para el círculo del responsable: la primera letra de las dos primeras palabras. */
export function iniciales(nombre: string | null): string {
  if (!nombre) return '?'
  const palabras = nombre.trim().split(/\s+/).filter(Boolean)
  return palabras.slice(0, 2).map((p) => [...p][0]!.toLocaleUpperCase('es')).join('') || '?'
}

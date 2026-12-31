import { filterTasks, parseTaskFilters, sortTasks } from './aggregate'
import { addDays } from './dates'
import { WRITABLE_TASK_STATES, CLOSING_TASK_STATES } from './operations/constants'
import { CLOSED_TASK_STATES, COMPLETED_STATE } from './schema'
import { urlGithub } from './estado'
import type { Hito, Orden, Tarea } from './types'

/**
 * Espacio de proyecto de /proyectos/[id] (ORD-POS-234, DEC-POS-061 puntos 1, 2, 4 y 5): pestañas Resumen y Lista al
 * estilo de Jira. Funciones puras sobre lo que la página ya leyó (TAREAS, ORDENES_CODEX, HITOS): no leen ni escriben.
 * Equivalencias: hito = épica; tarea = historia; orden = subtarea de su tarea; RESPONSABLE = persona asignada.
 * Regla de Inicio (inicio-tablero.ts): una tarjeta sin datos dice «sin datos», nunca 0.
 */

export const VISTAS_PROYECTO = ['resumen', 'lista', 'tablero'] as const
export type VistaProyecto = (typeof VISTAS_PROYECTO)[number]

/** `?vista=resumen|lista|tablero` (Tablero: ORD-POS-235); cualquier otro valor o ninguno es Resumen. */
export function vistaProyecto(raw: string | string[] | undefined): VistaProyecto {
  const v = (Array.isArray(raw) ? raw[0] : raw)?.trim().toLowerCase()
  return (VISTAS_PROYECTO as readonly string[]).includes(v ?? '') ? (v as VistaProyecto) : 'resumen'
}

/* --------------------------------- Resumen --------------------------------- */

export type Tarjeta =
  | { estado: 'ok'; valor: number; notas: string[] }
  | { estado: 'sin-datos'; motivo: string }

export interface ResumenProyecto {
  actualizadas: Tarjeta
  terminadas: Tarjeta
  vencen: Tarjeta
  vencidas: Tarjeta
}

/** Días de cada ventana: los últimos 7 días civiles con hoy, o los próximos 7 con hoy (hora de Mérida). */
export const DIAS_VENTANA = 7

const sinDatos = (motivo: string): Tarjeta => ({ estado: 'sin-datos', motivo })
const esFinal = (t: Tarea) => t.estado !== null && CLOSED_TASK_STATES.has(t.estado)
const plural = (n: number, uno: string, varios: string) => `${n} ${n === 1 ? uno : varios}`

/**
 * Las cuatro tarjetas del Resumen. `hoy` es la fecha civil de Mérida (todayInMerida). Reglas:
 * - Actualizadas: ACTUALIZADO_EN (su fecha en Mérida) entre hoy − 6 y hoy, ambos incluidos.
 * - Terminadas: ESTADO = COMPLETADO (el estado final; CANCELADO no cuenta como terminada) y ACTUALIZADO_EN en esa
 *   misma ventana. La hoja no guarda la fecha de cierre: ACTUALIZADO_EN es la última edición de la fila.
 * - Vencen: sin estado final (COMPLETADO ni CANCELADO) y FECHA_LIMITE entre hoy y hoy + 6, ambos incluidos.
 * - Vencidas: sin estado final y FECHA_LIMITE antes de hoy.
 * Sin tareas, sin la pestaña o sin ninguna fecha con la que medir, la tarjeta es «sin datos».
 */
export function resumenProyecto(tareas: Tarea[], hoy: string, tareasLeidas = true): ResumenProyecto {
  if (!tareasLeidas) {
    const t = sinDatos('La pestaña TAREAS no está disponible.')
    return { actualizadas: t, terminadas: t, vencen: t, vencidas: t }
  }
  if (tareas.length === 0) {
    const t = sinDatos('Este proyecto no tiene tareas registradas.')
    return { actualizadas: t, terminadas: t, vencen: t, vencidas: t }
  }
  const desde = addDays(hoy, -(DIAS_VENTANA - 1))
  const hasta = addDays(hoy, DIAS_VENTANA - 1)

  const conFecha = tareas.filter((t) => t.actualizadoEn !== null)
  const sinFechaAct = tareas.length - conFecha.length
  const notaAct = sinFechaAct ? [`${plural(sinFechaAct, 'tarea', 'tareas')} sin ACTUALIZADO_EN.`] : []
  const recientes = conFecha.filter((t) => t.actualizadoEn!.date >= desde && t.actualizadoEn!.date <= hoy)
  const actualizadas: Tarjeta = conFecha.length === 0
    ? sinDatos('Ninguna tarea tiene ACTUALIZADO_EN.')
    : { estado: 'ok', valor: recientes.length, notas: notaAct }

  const completadas = tareas.filter((t) => t.estado === COMPLETED_STATE)
  const completadasSinFecha = completadas.filter((t) => t.actualizadoEn === null).length
  const terminadas: Tarjeta = conFecha.length === 0
    ? sinDatos('Ninguna tarea tiene ACTUALIZADO_EN.')
    : {
        estado: 'ok',
        valor: recientes.filter((t) => t.estado === COMPLETED_STATE).length,
        notas: completadasSinFecha ? [`${plural(completadasSinFecha, 'completada', 'completadas')} sin ACTUALIZADO_EN.`] : [],
      }

  const abiertas = tareas.filter((t) => !esFinal(t))
  const conLimite = abiertas.filter((t) => t.fechaLimite !== null)
  const sinLimite = abiertas.length - conLimite.length
  const notaLim = sinLimite ? [`${plural(sinLimite, 'tarea abierta', 'tareas abiertas')} sin FECHA_LIMITE.`] : []
  const motivoLim = abiertas.length === 0
    ? 'No hay tareas abiertas.'
    : 'Ninguna tarea abierta tiene FECHA_LIMITE.'
  const vencen: Tarjeta = conLimite.length === 0 ? sinDatos(motivoLim)
    : { estado: 'ok', valor: conLimite.filter((t) => t.fechaLimite! >= hoy && t.fechaLimite! <= hasta).length, notas: notaLim }
  const vencidas: Tarjeta = conLimite.length === 0 ? sinDatos(motivoLim)
    : { estado: 'ok', valor: conLimite.filter((t) => t.fechaLimite! < hoy).length, notas: notaLim }

  return { actualizadas, terminadas, vencen, vencidas }
}

/** Estados de tarea que define el código (operations/constants.ts), en este orden; los demás van después. */
export const ESTADOS_TAREA: readonly string[] = [...WRITABLE_TASK_STATES, ...CLOSING_TASK_STATES]
/** Clave de la porción de tareas sin ESTADO. */
export const SIN_ESTADO = '__SIN__'

export interface PorcionEstado { estado: string; cuenta: number }

/**
 * Tareas por estado para la dona: los estados de ESTADOS_TAREA primero, luego los que traiga la hoja (sin inventar
 * otros, en orden alfabético) y al final «sin estado». Solo porciones con tareas.
 */
export function tareasPorEstado(tareas: Tarea[]): PorcionEstado[] {
  const cuenta = new Map<string, number>()
  for (const t of tareas) cuenta.set(t.estado ?? SIN_ESTADO, (cuenta.get(t.estado ?? SIN_ESTADO) ?? 0) + 1)
  const otros = [...cuenta.keys()].filter((e) => e !== SIN_ESTADO && !ESTADOS_TAREA.includes(e)).sort((a, b) => a.localeCompare(b, 'es'))
  return [...ESTADOS_TAREA, ...otros, SIN_ESTADO]
    .filter((e) => cuenta.has(e))
    .map((estado) => ({ estado, cuenta: cuenta.get(estado)! }))
}

/* ---------------------------------- Lista ---------------------------------- */

export interface FiltrosLista { estado?: string; responsable?: string }

/** Filtros de la Lista desde la URL: solo estado y responsable (mismo formato que /tareas). */
export function filtrosLista(params: Record<string, string | string[] | undefined>): FiltrosLista {
  const f = parseTaskFilters({ estado: params.estado, responsable: params.responsable })
  return { estado: f.estado, responsable: f.responsable }
}

export interface OrdenFila {
  id: string
  nombre: string | null
  estado: string | null
  riesgo: string | null
  prUrl: string | null
  /** ISSUE_URL validado con urlGithub, solo si la orden no tiene un PR_URL válido (ORD-POS-240); si no, null. */
  issueUrl: string | null
}

export interface TareaFila {
  id: string
  nombre: string | null
  estado: string | null
  prioridad: string | null
  responsable: string | null
  hitoId: string | null
  hitoNombre: string | null
  fechaLimite: string | null
  ordenes: OrdenFila[]
}

export interface Lista {
  filas: TareaFila[]
  /** Tareas del proyecto antes de filtrar. */
  total: number
  /** Órdenes del proyecto cuya TAREA_ID no es una tarea de este proyecto. */
  ordenesSinTarea: number
}

/**
 * Enlace al issue de una orden que aún no tiene PR (ORD-POS-240): ISSUE_URL pasa por urlGithub y solo cuenta si
 * PR_URL no es una URL válida de GitHub. Con PR válido, o sin issue válido, null.
 */
export const issueSinPr = (o: Pick<Orden, 'issueUrl' | 'prUrl'>): string | null =>
  urlGithub(o.prUrl) ? null : urlGithub(o.issueUrl)

/** Órdenes agrupadas por TAREA_ID, cada grupo por ORDEN_ID (orden natural). Las órdenes sin TAREA_ID no entran. */
export function ordenesPorTarea(ordenes: Orden[]): Map<string, Orden[]> {
  const grupos = new Map<string, Orden[]>()
  for (const o of ordenes) {
    if (!o.tareaId) continue
    const g = grupos.get(o.tareaId)
    if (g) g.push(o)
    else grupos.set(o.tareaId, [o])
  }
  for (const g of grupos.values()) g.sort((a, b) => a.id.localeCompare(b.id, 'es', { numeric: true }))
  return grupos
}

/** Filas de la Lista: las tareas del proyecto (ya filtradas por proyecto), con sus órdenes como subtareas. */
export function listaProyecto(
  proyectoId: string, tareas: Tarea[], ordenes: Orden[], hitos: Hito[], filtros: FiltrosLista,
): Lista {
  const delProyecto = tareas.filter((t) => t.proyectoId === proyectoId)
  const ids = new Set(delProyecto.map((t) => t.id))
  const grupos = ordenesPorTarea(ordenes.filter((o) => o.tareaId !== null && ids.has(o.tareaId)))
  const nombreHito = new Map(hitos.map((h) => [h.id, h.nombre]))
  const filas = sortTasks(filterTasks(delProyecto, filtros)).map((t): TareaFila => ({
    id: t.id,
    nombre: t.titulo,
    estado: t.estado,
    prioridad: t.prioridad,
    responsable: t.responsable,
    hitoId: t.hitoId,
    hitoNombre: t.hitoId ? nombreHito.get(t.hitoId) ?? null : null,
    fechaLimite: t.fechaLimite,
    ordenes: (grupos.get(t.id) ?? []).map((o) => ({ id: o.id, nombre: o.titulo, estado: o.estado, riesgo: o.riesgo, prUrl: urlGithub(o.prUrl), issueUrl: issueSinPr(o) })),
  }))
  const ordenesSinTarea = ordenes.filter((o) => o.proyectoId === proyectoId && !(o.tareaId !== null && ids.has(o.tareaId))).length
  return { filas, total: delProyecto.length, ordenesSinTarea }
}

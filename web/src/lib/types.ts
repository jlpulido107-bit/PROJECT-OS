import type { Timestamp } from './dates'
import type { OptionalTabName, TabName } from './schema'

export interface Proyecto {
  id: string
  nombre: string | null
  objetivo: string | null
  fase: string | null
  estado: string | null
  prioridad: string | null
  fechaInicio: string | null
  fechaObjetivo: string | null
  repositorioUrl: string | null
  responsable: string | null
  notas: string | null
  actualizadoEn: Timestamp | null
}

export interface Hito {
  id: string
  proyectoId: string | null
  nombre: string | null
  resultadoEsperado: string | null
  fechaObjetivo: string | null
  estado: string | null
  criterioAceptacion: string | null
  actualizadoEn: Timestamp | null
}

export interface Tarea {
  id: string
  proyectoId: string | null
  hitoId: string | null
  titulo: string | null
  descripcion: string | null
  tipo: string | null
  estado: string | null
  prioridad: string | null
  responsable: string | null
  fechaPlan: string | null
  fechaLimite: string | null
  horasEstimadas: number | null
  criterioTerminado: string | null
  bloqueo: string | null
  version: string | null
  actualizadoEn: Timestamp | null
  /** Columna opcional INSTRUCCIONES (ORD-POS-105): null si está vacía o la hoja aún no la tiene. */
  instrucciones: string | null
}

export interface Capacidad {
  id: string
  fechaInicio: string | null
  horasDisponibles: number | null
  reservaPct: number | null
  estado: string | null
  notas: string | null
  actualizadoEn: Timestamp | null
  /** Columna VERSION de la migración de ORD-POS-139 (docs/escritura-v1-8.md §11.2); null si falta o está vacía. */
  version: string | null
}

/** Fila de ESCENARIOS (ORD-POS-141, DEC-POS-029 d). PARAMETROS es JSON y se valida al cargar, nunca se confía en él. */
export interface EscenarioGuardado {
  id: string
  nombre: string | null
  semanaId: string | null
  parametros: string | null
  creadoEn: Timestamp | null
  huella: string | null
  estado: string | null
  version: string | null
}

export interface Asignacion {
  id: string
  semanaId: string | null
  proyectoId: string | null
  horasObjetivo: number | null
  prioridad: string | null
  actualizadoEn: Timestamp | null
}

export interface PlanDiario {
  id: string
  fecha: string | null
  semanaId: string | null
  estado: string | null
  horasObjetivo: number | null
  notas: string | null
  actualizadoEn: Timestamp | null
  /** Columna VERSION de la migración (docs/escritura-v1-8.md §11.2, ORD-POS-140); null si falta o está vacía. */
  version: string | null
}

export interface PlanItem {
  id: string
  planId: string | null
  tareaId: string | null
  orden: number | null
  minutosPlan: number | null
  resultadoEsperado: string | null
  actualizadoEn: Timestamp | null
}

export interface Tiempo {
  id: string
  tareaId: string | null
  fecha: string | null
  responsable: string | null
  minutosReales: number | null
  tipoTrabajo: string | null
  notas: string | null
  creadoEn: Timestamp | null
}

export interface Evidencia {
  id: string
  tareaId: string | null
  proyectoId: string | null
  tipo: string | null
  fuente: string | null
  referenciaUrl: string | null
  referenciaExternaId: string | null
  fecha: string | null
  verificacion: string | null
  descripcion: string | null
}

export interface Dependencia {
  id: string
  tareaId: string | null
  dependeDeTareaId: string | null
  tipo: string | null
  estado: string | null
}

export interface Decision {
  id: string
  proyectoId: string | null
  fecha: string | null
  asunto: string | null
  decision: string | null
  justificacion: string | null
  responsable: string | null
  estado: string | null
  evidenciaUrl: string | null
}

export interface SyncRun {
  id: string
  fuente: string | null
  inicio: Timestamp | null
  fin: Timestamp | null
  estado: string | null
  registrosProcesados: number | null
  errorResumen: string | null
}

export interface Orden {
  id: string
  proyectoId: string | null
  tareaId: string | null
  titulo: string | null
  objetivo: string | null
  contexto: string | null
  criterios: string | null
  fueraDeAlcance: string | null
  comoProbar: string | null
  riesgo: string | null
  /** Columna SENSIBLE (DEC-POS-019): `SI`, `NO` o null si está vacía o falta; solo `NO` es no sensible. */
  sensible: string | null
  /** Columna opcional BANDERA (ORD-POS-125): la bandera que la orden deja inerte; null si está vacía o falta. */
  bandera?: string | null
  estado: string | null
  issueUrl: string | null
  prUrl: string | null
  notas: string | null
  actualizadoEn: string | null
  /**
   * La misma celda ACTUALIZADO_EN con su hora (ORD-POS-241), o null si está vacía o no se reconoce. Opcional: solo la usa
   * la lectura de atascos del PM (pm-lectura-atascos.ts); `actualizadoEn` sigue siendo la fecha civil de siempre.
   */
  actualizadoEnInstante?: Timestamp | null
}

/** Fila de SUPERVISION (V1.9, opcional). Sin texto libre del reporte: solo veredicto, referencia y motivo corto. */
export interface Supervision {
  id: string
  ordenId: string | null
  proyectoId: string | null
  tareaId: string | null
  repo: string | null
  issue: string | null
  pr: string | null
  headSha: string | null
  baseSha: string | null
  hashCriterios: string | null
  versionContrato: string | null
  versionPolitica: string | null
  clave: string | null
  revisionId: string | null
  ejecucionId: string | null
  intento: number | null
  ronda: number | null
  estado: string | null
  veredicto: string | null
  origen: string | null
  reporteRef: string | null
  motivo: string | null
  version: string | null
  actualizadoEn: Timestamp | null
}

export type TabProblem = 'pestana-ausente' | 'encabezados-faltantes' | 'encabezados-duplicados' | 'sin-encabezados'

export interface TabStatus {
  tab: TabName
  ok: boolean
  problem: TabProblem | null
  missingColumns: string[]
  /** Filas de datos con ID leídas (después de omitir filas en blanco). */
  rows: number
  /** Se alcanzó el límite de filas: los totales de esta pestaña pueden estar incompletos. */
  truncated: boolean
  /** Filas con contenido pero sin ID primario: se excluyen de los cálculos. */
  rowsWithoutId: number
  duplicateIds: string[]
}

export interface DataIssue {
  tab: TabName
  /** Número de fila en la hoja (1 = encabezados). */
  row: number
  column: string
  message: string
}

export type DataSource = 'sheets' | 'fixtures'

export interface Dataset {
  source: DataSource
  /** Instante en que se leyeron los datos (epoch ms). */
  fetchedAt: number
  /** Las pestañas opcionales ausentes no tienen entrada (no son un problema). */
  tabs: Record<Exclude<TabName, OptionalTabName>, TabStatus> & Partial<Record<OptionalTabName, TabStatus>>
  proyectos: Proyecto[]
  hitos: Hito[]
  tareas: Tarea[]
  capacidad: Capacidad[]
  asignaciones: Asignacion[]
  planes: PlanDiario[]
  planItems: PlanItem[]
  tiempos: Tiempo[]
  evidencias: Evidencia[]
  dependencias: Dependencia[]
  decisiones: Decision[]
  syncRuns: SyncRun[]
  ordenes: Orden[]
  /** ORDENES_CODEX tiene la columna opcional BANDERA (ORD-POS-125); sin ella, Activada y 6.4 quedan apagadas. */
  ordenesConBandera: boolean
  /** CAPACIDAD_SEMANAL ya tiene la columna VERSION (migración de ORD-POS-139); sin ella, la capacidad no se edita. */
  capacidadConVersion: boolean
  /** Filas de ESCENARIOS (ORD-POS-141, pestaña opcional de la migración §11.2); vacía si falta. */
  escenarios: EscenarioGuardado[]
  /** PLAN_DIARIO ya tiene la columna VERSION (migración de §11.2); sin ella, el plan del día no se guarda. */
  planesConVersion: boolean
  supervision: Supervision[]
  issues: DataIssue[]
  /** Hay más incidencias de las que se conservaron. */
  issuesTruncated: boolean
}

export type RawTabs = Partial<Record<TabName, unknown[][]>>

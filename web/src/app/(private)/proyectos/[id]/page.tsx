import type { Metadata } from 'next'
import Link from 'next/link'
import { notFound } from 'next/navigation'
import { Freshness, LoadError, TabWarnings } from '@/components/data-state'
import { EvidenceItem } from '@/components/evidence-item'
import { writeAccess } from '@/components/operations/write-access'
import { TaskCard } from '@/components/task-card'
import { FiltroAuto } from '@/components/filtro-auto'
import { ListaTareas } from '@/components/proyecto/lista-tareas'
import { DonaEstados, TarjetasResumen } from '@/components/proyecto/resumen'
import { Tablero } from '@/components/proyecto/tablero'
import espacio from '@/components/proyecto/espacio.module.css'
import { DateText, Empty, ExternalLink, humanize, Section, StateBadge, Text } from '@/components/ui'
import { distinctValues, FILTER_EMPTY_VALUE, formatMinutes, indexTasks, projectStats, sortTasks } from '@/lib/aggregate'
import { formatTimestamp, todayInMerida } from '@/lib/dates'
import { privateData } from '@/lib/page-data'
import type { Dataset } from '@/lib/types'
import {
  filtrosLista, listaProyecto, resumenProyecto, tareasPorEstado, vistaProyecto, type FiltrosLista, type VistaProyecto,
} from '@/lib/proyecto-espacio'
import { listoTodas, tableroProyecto } from '@/lib/proyecto-tablero'

export const metadata: Metadata = { title: 'Proyecto' }

const EVIDENCE_LIMIT = 20

type Search = Record<string, string | string[] | undefined>

/**
 * Espacio del proyecto (ORD-POS-234 y 235, DEC-POS-061): pestañas Resumen (por defecto), Lista y Tablero por `?vista=`. Resumen conserva todo lo que la página ya mostraba (hitos, tareas con sus acciones,
 * evidencias y decisiones). Solo lectura: la página no escribe; los enlaces de edición llevan a las páginas de siempre.
 */
function Pestanas({ base, vista }: { base: string; vista: VistaProyecto }) {
  return (
    <nav className={espacio.pestanas} aria-label="Vistas del proyecto">
      <Link href={`${base}?vista=resumen`} aria-current={vista === 'resumen' ? 'page' : undefined}>Resumen</Link>
      <Link href={`${base}?vista=lista`} aria-current={vista === 'lista' ? 'page' : undefined}>Lista</Link>
      <Link href={`${base}?vista=tablero`} aria-current={vista === 'tablero' ? 'page' : undefined}>Tablero</Link>
    </nav>
  )
}

function FiltrosForm({ base, filtros, estados, responsables }: {
  base: string; filtros: FiltrosLista; estados: string[]; responsables: string[]
}) {
  return (
    <form className="filters" method="get" action={base} aria-label="Filtrar la lista">
      <FiltroAuto />
      <input type="hidden" name="vista" value="lista" />
      <label className="field">
        <span>Estado</span>
        <select name="estado" defaultValue={filtros.estado ?? ''}>
          <option value="">Todos</option>
          {estados.map((e) => <option key={e} value={e}>{humanize(e)}</option>)}
          <option value={FILTER_EMPTY_VALUE}>Sin estado</option>
        </select>
      </label>
      <label className="field">
        <span>Responsable</span>
        <select name="responsable" defaultValue={filtros.responsable ?? ''}>
          <option value="">Todos</option>
          {responsables.map((r) => <option key={r} value={r}>{r}</option>)}
          <option value={FILTER_EMPTY_VALUE}>Sin asignar</option>
        </select>
      </label>
      <div className="filter-actions">
        <button type="submit" className="button button-primary">Filtrar</button>
        {filtros.estado || filtros.responsable ? <Link href={`${base}?vista=lista`}>Quitar filtros</Link> : null}
      </div>
    </form>
  )
}

export default async function ProjectPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<Search> }) {
  const { id: rawId } = await params
  const search = await searchParams
  const vista = vistaProyecto(search.vista)
  const id = decodeURIComponent(rawId)
  const { user, result } = await privateData(`/proyectos/${encodeURIComponent(id)}`)
  if (!result.ok) return <><h1>Proyecto</h1><LoadError result={result} /></>
  const data = result.data
  const project = data.proyectos.find((p) => p.id === id)
  if (!project) notFound()
  const canEdit = writeAccess(user.email).allowed

  const st = projectStats(project.id, data)
  const hitos = data.hitos.filter((h) => h.proyectoId === project.id)
  const tareas = sortTasks(data.tareas.filter((t) => t.proyectoId === project.id))
  const evidencias = data.evidencias
    .filter((e) => e.proyectoId === project.id)
    .sort((a, b) => (b.fecha ?? '').localeCompare(a.fecha ?? '') || b.id.localeCompare(a.id))
  const decisiones = data.decisiones.filter((d) => d.proyectoId === project.id)
  const tasks = indexTasks(data.tareas)
  const base = `/proyectos/${encodeURIComponent(project.id)}`

  return (
    <>
      <p className="breadcrumb"><Link href="/proyectos">← Proyectos</Link></p>
      <h1><span className="mono">{project.id}</span> · <Text value={project.nombre} empty="Sin nombre" /></h1>
      <Freshness data={data} />
      <TabWarnings data={data} tabs={['HITOS', 'TAREAS', 'EVIDENCIAS', 'DECISIONES', 'DEPENDENCIAS', 'TIEMPOS', 'ORDENES_CODEX']} />

      <div className="badges">
        <StateBadge code={project.estado} />
        <StateBadge code={project.prioridad} label="Prioridad" />
        <span className="badge badge-muted">Fase: {humanize(project.fase)}</span>
      </div>
      <dl className="meta meta-wide">
        <div><dt>Objetivo</dt><dd><Text value={project.objetivo} /></dd></div>
        <div><dt>Responsable</dt><dd><Text value={project.responsable} /></dd></div>
        <div><dt>Inicio</dt><dd><DateText value={project.fechaInicio} /></dd></div>
        <div><dt>Fecha objetivo</dt><dd><DateText value={project.fechaObjetivo} /></dd></div>
        <div><dt>Repositorio</dt><dd>{project.repositorioUrl ? <ExternalLink href={project.repositorioUrl}>{project.repositorioUrl.replace(/^https:\/\//, '')}</ExternalLink> : <span className="muted">Sin repositorio</span>}</dd></div>
        <div><dt>Tiempo real</dt><dd>{st.minutos.minutos === null ? <span className="muted">Sin registros</span> : `${formatMinutes(st.minutos.minutos)} (${st.minutos.sesiones} sesiones)`}</dd></div>
        <div><dt>Notas</dt><dd><Text value={project.notas} empty="Sin notas" /></dd></div>
        <div><dt>Actualizado</dt><dd>{project.actualizadoEn ? formatTimestamp(project.actualizadoEn) : <span className="muted">Sin registrar</span>}</dd></div>
      </dl>

      <Pestanas base={base} vista={vista} />

      {vista === 'lista' ? <VistaLista base={base} search={search} proyectoId={project.id} data={data} />
        : vista === 'tablero' ? <VistaTablero base={base} search={search} proyectoId={project.id} data={data} /> : <>
      <Section title="Resumen" id="resumen">
        <TarjetasResumen r={resumenProyecto(tareas, todayInMerida(), data.tabs.TAREAS.ok)} />
        <h3>Tareas por estado</h3>
        <DonaEstados porciones={tareasPorEstado(tareas)} />
      </Section>

      <Section title={`Hitos (${hitos.length})`} id="hitos">
        {hitos.length === 0 ? (
          <Empty>Este proyecto no tiene hitos registrados.</Empty>
        ) : (
          <ul className="cards">
            {hitos.map((h) => (
              <li key={h.id} className="card">
                <h3 className="card-title"><span className="mono">{h.id}</span> · <Text value={h.nombre} empty="Sin nombre" /></h3>
                <div className="badges"><StateBadge code={h.estado} /></div>
                <dl className="meta">
                  <div><dt>Resultado esperado</dt><dd><Text value={h.resultadoEsperado} /></dd></div>
                  <div><dt>Criterio de aceptación</dt><dd><Text value={h.criterioAceptacion} /></dd></div>
                  <div><dt>Fecha objetivo</dt><dd><DateText value={h.fechaObjetivo} /></dd></div>
                </dl>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title={`Tareas (${st.tareasAbiertas} abiertas de ${tareas.length})`} id="tareas"
        actions={<span className="section-links">{canEdit ? <Link href={`/tareas/nueva?proyecto=${encodeURIComponent(project.id)}`}>Nueva tarea</Link> : null}<Link href={`/tareas?proyecto=${encodeURIComponent(project.id)}`}>Filtrar tareas</Link></span>}>
        {tareas.length === 0 ? <Empty>Este proyecto no tiene tareas registradas.</Empty> : (
          <div className="stack">{tareas.map((t) => <TaskCard key={t.id} task={t} data={data} canEdit={canEdit} />)}</div>
        )}
      </Section>

      <Section title={`Evidencias (${evidencias.length})`} id="evidencias"
        actions={<Link href={`/actividad?proyecto=${encodeURIComponent(project.id)}`}>Ver toda la actividad</Link>}>
        {evidencias.length === 0 ? <Empty>No hay evidencias registradas para este proyecto.</Empty> : (
          <>
            <ul className="stack plain">
              {evidencias.slice(0, EVIDENCE_LIMIT).map((e) => <li key={e.id}><EvidenceItem evidence={e} tasks={tasks} /></li>)}
            </ul>
            {evidencias.length > EVIDENCE_LIMIT ? <p className="muted small">Mostrando las {EVIDENCE_LIMIT} más recientes.</p> : null}
          </>
        )}
      </Section>

      <Section title={`Decisiones (${decisiones.length})`} id="decisiones"
        actions={canEdit ? <Link href={`/decisiones/nueva?proyecto=${encodeURIComponent(project.id)}`}>Registrar decisión</Link> : undefined}>
        {decisiones.length === 0 ? <Empty>No hay decisiones registradas para este proyecto.</Empty> : (
          <ul className="cards">
            {decisiones.map((d) => (
              <li key={d.id} id={`decision-${d.id}`} className="card">
                <h3 className="card-title"><span className="mono">{d.id}</span> · <Text value={d.asunto} empty="Sin asunto" /></h3>
                <div className="badges"><StateBadge code={d.estado} /><DateText value={d.fecha} /></div>
                <p><strong>Decisión:</strong> <Text value={d.decision} /></p>
                <p><strong>Justificación:</strong> <Text value={d.justificacion} /></p>
                {d.evidenciaUrl ? <p><ExternalLink href={d.evidenciaUrl}>Evidencia</ExternalLink></p> : null}
              </li>
            ))}
          </ul>
        )}
      </Section>
      </>}
    </>
  )
}

function VistaLista({ base, search, proyectoId, data }: {
  base: string; search: Search; proyectoId: string; data: Dataset
}) {
  const filtros = filtrosLista(search)
  const lista = listaProyecto(proyectoId, data.tareas, data.ordenes, data.hitos, filtros)
  const delProyecto = data.tareas.filter((t) => t.proyectoId === proyectoId)
  return (
    <Section title={`Lista (${lista.filas.length} de ${lista.total} tareas)`} id="lista"
      actions={<Link href="/ordenes">Ver órdenes</Link>}>
      <FiltrosForm base={base} filtros={filtros}
        estados={distinctValues(delProyecto, (t) => t.estado)} responsables={distinctValues(delProyecto, (t) => t.responsable)} />
      {lista.total === 0 ? <Empty>Este proyecto no tiene tareas registradas.</Empty>
        : lista.filas.length === 0 ? <Empty>Ninguna tarea coincide con los filtros.</Empty>
          : <ListaTareas filas={lista.filas} />}
      {lista.ordenesSinTarea > 0 ? (
        <p className="muted small">
          {lista.ordenesSinTarea === 1 ? '1 orden del proyecto no tiene' : `${lista.ordenesSinTarea} órdenes del proyecto no tienen`} una
          tarea de este proyecto en TAREA_ID: está{lista.ordenesSinTarea === 1 ? '' : 'n'} en /ordenes.
        </p>
      ) : null}
    </Section>
  )
}

function VistaTablero({ base, search, proyectoId, data }: {
  base: string; search: Search; proyectoId: string; data: Dataset
}) {
  const todas = listoTodas(search.listo)
  const tablero = tableroProyecto(proyectoId, data, todayInMerida(), todas)
  return (
    <Section title={`Tablero (${tablero.total === null ? 'sin datos' : `${tablero.total} ${tablero.total === 1 ? 'tarea' : 'tareas'}`})`} id="tablero"
      actions={<Link href="/ordenes#tu-turno">Ver «Te toca» en órdenes</Link>}>
      <p className="muted small">Solo lectura: las tarjetas no se arrastran. Cada tarea va en la primera columna que le toca; «Te toca a ti» va primero.</p>
      <Tablero columnas={tablero.columnas} todasListo={todas}
        enlaceListo={todas ? `${base}?vista=tablero` : `${base}?vista=tablero&listo=todas`} />
    </Section>
  )
}

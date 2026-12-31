'use client'

import { Fragment, useState, useSyncExternalStore } from 'react'
import Link from 'next/link'
import { DateText, ExternalLink, humanize, StateBadge, Text } from '@/components/ui'
import type { TareaFila } from '@/lib/proyecto-espacio'
import styles from './espacio.module.css'

const sinSuscripcion = () => () => {}

/**
 * Lista del espacio de proyecto (ORD-POS-234): una fila por tarea y, debajo, sus órdenes como subtareas. Mejora
 * progresiva: sin JavaScript (y en el render del servidor) las órdenes se ven desplegadas y no hay botón; con
 * JavaScript se pliegan y el botón «>» (con aria-expanded y aria-controls) las muestra. Las tareas sin órdenes no
 * llevan botón. Solo lectura: no hay formularios ni acciones.
 */
export function ListaTareas({ filas }: { filas: TareaFila[] }) {
  const hidratado = useSyncExternalStore(sinSuscripcion, () => true, () => false)
  const [abiertas, setAbiertas] = useState<ReadonlySet<string>>(() => new Set())
  const alternar = (id: string) => setAbiertas((s) => {
    const n = new Set(s)
    if (n.has(id)) n.delete(id)
    else n.add(id)
    return n
  })

  return (
    <div className={`table-wrap ${styles.marco}`}>
      <table className={styles.lista} aria-label="Tareas del proyecto con sus órdenes">
        <thead>
          <tr>
            <th scope="col"><span className="visually-hidden">Desplegar órdenes</span></th>
            <th scope="col">Tarea</th>
            <th scope="col">Estado</th>
            <th scope="col">Prioridad</th>
            <th scope="col">Responsable</th>
            <th scope="col">Hito</th>
            <th scope="col">Fecha límite</th>
          </tr>
        </thead>
        <tbody>
          {filas.map((t) => {
            const subId = `ordenes-${t.id}`
            const hay = t.ordenes.length > 0
            const visible = hay && (!hidratado || abiertas.has(t.id))
            return (
              <Fragment key={t.id}>
                <tr data-tarea={t.id}>
                  <td className={styles.alternar}>
                    {hay && hidratado ? (
                      <button type="button" className={styles.boton} aria-expanded={visible} aria-controls={subId}
                        onClick={() => alternar(t.id)}>
                        <span aria-hidden="true">›</span>
                        <span className="visually-hidden">
                          {visible ? 'Ocultar' : 'Ver'} {t.ordenes.length === 1 ? 'la orden' : `las ${t.ordenes.length} órdenes`} de {t.nombre ?? t.id}
                        </span>
                      </button>
                    ) : null}
                  </td>
                  <th scope="row" className={styles.nombre}>
                    <Link href={`/tareas/${encodeURIComponent(t.id)}/editar`}><Text value={t.nombre} empty="Sin título" /></Link>
                    {' '}<span className={`mono ${styles.id}`}>{t.id}</span>
                    {hay ? <span className={styles.cuenta}> · {t.ordenes.length === 1 ? '1 orden' : `${t.ordenes.length} órdenes`}</span> : null}
                  </th>
                  <td><StateBadge code={t.estado} /></td>
                  <td>{t.prioridad ? humanize(t.prioridad) : <span className="muted">Sin prioridad</span>}</td>
                  <td><Text value={t.responsable} empty="Sin asignar" /></td>
                  <td>
                    {t.hitoId ? <><Text value={t.hitoNombre} empty="Sin nombre" /> <span className={`mono ${styles.id}`}>{t.hitoId}</span></>
                      : <span className="muted">Sin hito</span>}
                  </td>
                  <td><DateText value={t.fechaLimite} /></td>
                </tr>
                {hay ? (
                  <tr id={subId} className={styles.sub} hidden={!visible}>
                    <td colSpan={7}>
                      <ul className={styles.ordenes} aria-label={`Órdenes de ${t.nombre ?? t.id}`}>
                        {t.ordenes.map((o) => (
                          <li key={o.id}>
                            <span className={styles.nombre}><Text value={o.nombre} empty="Sin título" /> <span className={`mono ${styles.id}`}>{o.id}</span></span>
                            <StateBadge code={o.estado} />
                            <span className="muted small">Riesgo: {o.riesgo ? humanize(o.riesgo) : 'sin valor'}</span>
                            {o.prUrl ? <ExternalLink href={o.prUrl}>Ver PR</ExternalLink>
                              : o.issueUrl ? <ExternalLink href={o.issueUrl}>Ver issue</ExternalLink>
                              : <span className="muted small">Sin PR</span>}
                          </li>
                        ))}
                      </ul>
                    </td>
                  </tr>
                ) : null}
              </Fragment>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

import { humanize } from '@/components/ui'
import { SIN_ESTADO, type PorcionEstado, type ResumenProyecto, type Tarjeta } from '@/lib/proyecto-espacio'
import styles from './espacio.module.css'

/** Tarjetas y dona del Resumen del espacio de proyecto (ORD-POS-234). Solo pinta lo que calculó proyecto-espacio.ts. */

const TARJETAS: Array<{ clave: keyof ResumenProyecto; titulo: string; regla: string }> = [
  { clave: 'actualizadas', titulo: 'Actualizadas', regla: 'ACTUALIZADO_EN en los últimos 7 días' },
  { clave: 'terminadas', titulo: 'Terminadas', regla: 'COMPLETADO y ACTUALIZADO_EN en los últimos 7 días' },
  { clave: 'vencen', titulo: 'Vencen pronto', regla: 'FECHA_LIMITE en los próximos 7 días, sin cerrar' },
  { clave: 'vencidas', titulo: 'Vencidas', regla: 'FECHA_LIMITE antes de hoy, sin cerrar' },
]

function TarjetaResumen({ titulo, regla, t, tono }: { titulo: string; regla: string; t: Tarjeta; tono?: string }) {
  return (
    <div className={`stat ${styles.tarjeta}`} data-tarjeta={titulo}>
      <span className="stat-label">{titulo}</span>
      {t.estado === 'ok' ? (
        <>
          <span className={`stat-value${tono && t.valor > 0 ? ` ${tono}` : ''}`}>{t.valor}</span>
          {t.notas.map((n) => <span key={n} className="stat-hint">{n}</span>)}
        </>
      ) : (
        <>
          <span className="stat-value stat-empty">Sin datos</span>
          <span className="stat-hint">{t.motivo}</span>
        </>
      )}
      <span className={styles.regla}>{regla}</span>
    </div>
  )
}

export function TarjetasResumen({ r }: { r: ResumenProyecto }) {
  return (
    <div className={styles.tarjetas} aria-label="Tarjetas del resumen (hora de Mérida)">
      {TARJETAS.map((x) => (
        <TarjetaResumen key={x.clave} titulo={x.titulo} regla={x.regla} t={r[x.clave]}
          tono={x.clave === 'vencidas' ? 'stat-danger' : x.clave === 'vencen' ? 'stat-warn' : undefined} />
      ))}
    </div>
  )
}

const COLOR: Record<string, string> = {
  PENDIENTE: 'var(--neutral-fg)', EN_PROGRESO: 'var(--accent)', BLOQUEADO: 'var(--danger-fg)',
  COMPLETADO: 'var(--ok-fg)', CANCELADO: 'var(--muted-bg)', [SIN_ESTADO]: 'var(--border)',
}
const OTROS = ['var(--warn-fg)', 'var(--info-fg)', 'color-mix(in srgb, var(--accent) 45%, var(--surface))']
const etiqueta = (e: string) => (e === SIN_ESTADO ? 'Sin estado' : humanize(e))

/** Dona de tareas por estado. El SVG es decorativo; la leyenda (texto, con conteos) es la versión accesible. */
export function DonaEstados({ porciones }: { porciones: PorcionEstado[] }) {
  const total = porciones.reduce((s, p) => s + p.cuenta, 0)
  if (total === 0) return <p className="empty" role="note">Sin datos: este proyecto no tiene tareas registradas.</p>
  const R = 15.915 // circunferencia de 100 unidades
  const sinColor = porciones.filter((p) => !(p.estado in COLOR)).map((p) => p.estado)
  const conColor = porciones.map((p, i) => ({
    ...p,
    color: COLOR[p.estado] ?? OTROS[sinColor.indexOf(p.estado) % OTROS.length],
    largo: (p.cuenta / total) * 100,
    inicio: porciones.slice(0, i).reduce((s, q) => s + (q.cuenta / total) * 100, 0),
  }))
  return (
    <div className={styles.dona}>
      <svg viewBox="0 0 42 42" aria-hidden="true" focusable="false">
        <circle cx="21" cy="21" r={R} fill="none" stroke="var(--muted-bg)" strokeWidth="6" />
        {conColor.map((p) => (
          <circle key={p.estado} cx="21" cy="21" r={R} fill="none" stroke={p.color} strokeWidth="6"
            strokeDasharray={`${p.largo} ${100 - p.largo}`} strokeDashoffset={25 - p.inicio} />
        ))}
        <text x="21" y="22" textAnchor="middle" className={styles.total}>{total}</text>
        <text x="21" y="27.5" textAnchor="middle" className={styles.totalEtiqueta}>{total === 1 ? 'tarea' : 'tareas'}</text>
      </svg>
      <ul className={styles.leyenda} aria-label={`Tareas por estado, ${total} en total`}>
        {conColor.map((p) => (
          <li key={p.estado} data-estado={p.estado}>
            <span className={styles.muestra} style={{ background: p.color, border: '1px solid var(--border)' }} aria-hidden="true" />
            <span>{etiqueta(p.estado)}</span>
            <strong>{p.cuenta}</strong>
            <span className="muted small">({Math.round((p.cuenta / total) * 100)} %)</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

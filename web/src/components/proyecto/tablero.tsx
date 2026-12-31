import Link from 'next/link'
import { DateText, ExternalLink, humanize, StateBadge, Text } from '@/components/ui'
import { iniciales, type Accion, type Columna, type TarjetaTablero } from '@/lib/proyecto-tablero'
import styles from './espacio.module.css'

/**
 * Tablero del espacio de proyecto (ORD-POS-235): seis columnas con su conteo y tarjetas al estilo de Jira. Solo
 * lectura: sin arrastre, sin formularios. Las órdenes de una tarea se ven al abrir su `<details>` (teclado y lector de
 * pantalla nativos, sin JavaScript). En móvil las columnas se desplazan de lado dentro de su marco, sin desbordar la página.
 */

const PRIORIDAD: Record<string, { icono: string; tono: string }> = {
  CRITICA: { icono: '⏫', tono: styles.prioridadAlta! },
  ALTA: { icono: '▲', tono: styles.prioridadAlta! },
  MEDIA: { icono: '■', tono: styles.prioridadMedia! },
  BAJA: { icono: '▼', tono: styles.prioridadBaja! },
}
/** Colores suaves para la etiqueta del hito, elegidos por el ID para que un hito tenga siempre el mismo. */
const TONOS_HITO = ['ok', 'info', 'warn', 'neutral'] as const
const tonoHito = (id: string) => TONOS_HITO[[...id].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7) % TONOS_HITO.length]

function Prioridad({ valor }: { valor: string | null }) {
  if (!valor) return <span className={`${styles.prioridad} muted`}><span aria-hidden="true">–</span><span className="visually-hidden">Sin prioridad</span></span>
  const p = PRIORIDAD[valor]
  return (
    <span className={`${styles.prioridad} ${p?.tono ?? ''}`} title={`Prioridad ${humanize(valor).toLowerCase()}`}>
      <span aria-hidden="true">{p?.icono ?? '•'}</span>
      <span className="visually-hidden">Prioridad {humanize(valor).toLowerCase()}</span>
    </span>
  )
}

function Responsable({ nombre }: { nombre: string | null }) {
  return (
    <span className={styles.avatar} title={nombre ?? 'Sin asignar'}>
      <span aria-hidden="true">{iniciales(nombre)}</span>
      <span className="visually-hidden">Responsable: {nombre ?? 'sin asignar'}</span>
    </span>
  )
}

function Acciones({ acciones }: { acciones: Accion[] }) {
  if (!acciones.length) return null
  return (
    <ul className={styles.acciones} aria-label="Qué espera de ti">
      {acciones.map((a) => (
        <li key={a.texto + a.href} title={a.detalle}>
          {a.externo ? <ExternalLink href={a.href}>{a.texto}</ExternalLink> : <Link href={a.href}>{a.texto}</Link>}
          {a.detalle ? <span className="visually-hidden"> ({a.detalle})</span> : null}
        </li>
      ))}
    </ul>
  )
}

function Tarjeta({ t }: { t: TarjetaTablero }) {
  if (t.tipo === 'decision') {
    return (
      <article className={styles.tarjetaTablero} aria-label={`Decisión ${t.id}`}>
        <p className={styles.tipo}>Decisión pendiente</p>
        <h4 className={styles.titulo}><Text value={t.nombre} empty="Sin asunto" /></h4>
        <p className={styles.pie}><span className={`mono ${styles.id}`}>{t.id}</span> <DateText value={t.fecha} /></p>
        <Acciones acciones={t.acciones} />
      </article>
    )
  }
  if (t.tipo === 'orden') {
    return (
      <article className={styles.tarjetaTablero} aria-label={`Orden ${t.id}`}>
        <p className={styles.tipo}>Orden sin tarea del proyecto</p>
        <h4 className={styles.titulo}><Text value={t.nombre} empty="Sin título" /></h4>
        <p className={styles.pie}><span className={`mono ${styles.id}`}>{t.id}</span> <StateBadge code={t.estado} /></p>
        <Acciones acciones={t.acciones} />
      </article>
    )
  }
  const n = t.ordenes.length
  return (
    <article className={styles.tarjetaTablero} aria-label={`Tarea ${t.id}`}>
      {t.hito ? (
        <p className={styles.hitoFila}>
          <span className={`badge badge-${tonoHito(t.hito.id)} ${styles.hito}`} title={t.hito.nombre ?? t.hito.id}>
            <span className="visually-hidden">Hito: </span>{t.hito.nombre ?? t.hito.id}
          </span>
        </p>
      ) : null}
      <h4 className={styles.titulo}><Link href={`/tareas/${encodeURIComponent(t.id)}/editar`}><Text value={t.nombre} empty="Sin título" /></Link></h4>
      <Acciones acciones={t.acciones} />
      <p className={styles.pie}>
        <span className={`mono ${styles.id}`}>{t.id}</span>
        <Prioridad valor={t.prioridad} />
        {t.estadoAtrasado ? <StateBadge code={t.estadoAtrasado} label={n === 1 ? 'Orden' : 'Más atrasada'} /> : null}
        <Responsable nombre={t.responsable} />
      </p>
      {n > 0 ? (
        <details className={styles.ordenesTarjeta}>
          <summary>{n === 1 ? '1 orden' : `${n} órdenes`}</summary>
          <ul aria-label={`Órdenes de ${t.nombre ?? t.id}`}>
            {t.ordenes.map((o) => (
              <li key={o.id}>
                <span className={`mono ${styles.id}`}>{o.id}</span> <Text value={o.nombre} empty="Sin título" />{' '}
                <StateBadge code={o.estado} />
                {o.prUrl ? <> <ExternalLink href={o.prUrl}>Ver PR</ExternalLink></>
                  : o.issueUrl ? <> <ExternalLink href={o.issueUrl}>Ver issue</ExternalLink></> : null}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </article>
  )
}

export function Tablero({ columnas, enlaceListo, todasListo }: { columnas: Columna[]; enlaceListo: string; todasListo: boolean }) {
  return (
    <div className={styles.tablero} role="region" aria-label="Tablero del proyecto, columnas por estado" tabIndex={0}>
      {columnas.map((c) => {
        const tituloId = `columna-${c.id}`
        return (
          <section key={c.id} className={styles.columna} aria-labelledby={tituloId} data-columna={c.id}>
            <h3 id={tituloId} className={styles.columnaTitulo} title={c.regla}>
              {c.titulo}{' '}
              {c.cuenta === null
                ? <span className="badge badge-muted">sin datos</span>
                : <span className={styles.conteo}>{c.cuenta}<span className="visually-hidden"> {c.cuenta === 1 ? 'tarjeta' : 'tarjetas'}</span></span>}
            </h3>
            <p className={styles.regla}>{c.regla}</p>
            {c.avisos.map((a) => <p key={a} className={`small ${styles.aviso}`} role="note">{a}</p>)}
            {c.tarjetas.length ? (
              <ul className={styles.tarjetasColumna}>
                {c.tarjetas.map((t) => <li key={`${t.tipo}-${t.id}`}><Tarjeta t={t} /></li>)}
              </ul>
            ) : c.cuenta === null ? null : <p className="muted small">Nada aquí.</p>}
            {c.id === 'listo' ? (
              todasListo
                ? <p className="small"><Link href={enlaceListo}>Ver solo las de los últimos 14 días</Link></p>
                : <p className="small">
                    {c.ocultas ? <span className="muted">{c.ocultas === 1 ? '1 más antigua o sin fecha. ' : `${c.ocultas} más antiguas o sin fecha. `}</span> : null}
                    <Link href={enlaceListo}>Ver todas las de Listo</Link>
                  </p>
            ) : null}
          </section>
        )
      })}
    </div>
  )
}

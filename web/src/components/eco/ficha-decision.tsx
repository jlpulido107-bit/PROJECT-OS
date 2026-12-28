import type { ReactNode } from 'react'
import { K3_MIN, type Escenario, type Ficha } from '@/lib/radaros/eco-ficha'
import {
  FICHA_CAPITAL, FICHA_CASO, FICHA_COTIZACION_APAGADA, FICHA_CUENTA_NO_CUADRA, FICHA_DATOS_VIEJOS, FICHA_ETIQUETAS as E, FICHA_FECHA_DATOS,
  FICHA_INVESTIGACION, FICHA_RIESGO, FICHA_SIN_DATO, FICHA_SIN_INVESTIGACION, FICHA_SIN_SEMANA, PREGUNTAS_FICHA as P,
} from '@/lib/radaros/eco-semana-textos'
import { formatoMxn } from '@/lib/radaros/pipeline-tabulador'

/**
 * «Ficha de decisión» de una idea de /eco (ORD-POS-222; v2 en ORD-POS-223): el veredicto arriba como resumen (cuántas
 * piezas, a qué costo y con cuál tope de IVA), las seis preguntas en palabras y el tope del capital al final, aparte.
 * Solo pinta lo que calcula `construirFichas`; sin dato, «Sin dato» (nunca 0). Textos de eco-semana-textos.ts; el único
 * código en pantalla es el ID, en gris.
 */

function Sin() {
  return <span className="muted">{FICHA_SIN_DATO}</span>
}
const mxn = (v: number | null): ReactNode => (v === null ? <Sin /> : <span className="mono monto">{formatoMxn(v)} MXN</span>)
const entero = (v: number | null): ReactNode => (v === null ? <Sin /> : <span className="mono monto">{v.toLocaleString('es-MX')}</span>)
/** Que «MXN» nunca quede solo en otro renglón (criterio 7): espacio duro antes de la unidad. */
const sinPartir = (s: string) => s.replace(/ MXN/g, '\u00a0MXN')
const fecha = (ms: number) => new Date(ms).toLocaleDateString('es-MX', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })

function Pregunta({ titulo, children }: { titulo: string; children: ReactNode }) {
  return <section className="ficha-pregunta"><h5>{titulo}</h5>{children}</section>
}

function Cuenta({ titulo, e }: { titulo: string; e: Escenario }) {
  return (
    <table className="table ficha-cuenta">
      <caption className="small">{titulo}</caption>
      <tbody>
        {e.renglones.map((r) => <tr key={r.etiqueta}><th scope="row">{r.etiqueta}</th><td>{mxn(r.mxn)}</td></tr>)}
        <tr><th scope="row"><strong>{E.costoMax}</strong></th><td><strong>{mxn(e.costoMax)}</strong></td></tr>
      </tbody>
    </table>
  )
}

function Lista({ lineas }: { lineas: string[] }) {
  return lineas.length ? <ul>{lineas.map((l) => <li key={l}>{l}</li>)}</ul> : <p>{E.nada}</p>
}

function TextoRiesgo({ r }: { r: Ficha['riesgo'] }) {
  if (r.lote === null || r.costoPieza === null || r.costoLote === null) return null
  const lineas = [FICHA_RIESGO.lote(formatoMxn(r.costoLote), r.lote.toLocaleString('es-MX'), formatoMxn(r.costoPieza), r.conCotizacion)]
  if (r.tope !== null && r.pasaTope !== null) {
    const tope = `${formatoMxn(r.tope)} MXN`
    lineas.push(r.pasaTope
      ? FICHA_RIESGO.pasa(formatoMxn(r.exceso), tope, r.piezasDentro !== null && r.piezasDentro > 0 ? r.piezasDentro.toLocaleString('es-MX') : null)
      : FICHA_RIESGO.dentro(tope))
  }
  return <p className="ficha-riesgo">{sinPartir(lineas.join(' '))}</p>
}

export function FichaDecision({ f, cotizacionApagada }: { f: Ficha; cotizacionApagada: boolean }) {
  const { compite: c, riesgo: r, pagar } = f
  const dos = pagar.conIva !== null && pagar.sinIva !== null
  return (
    <div className="ficha-decision">
      <p className="small">
        {f.fechaDatos !== null && f.dias !== null ? FICHA_FECHA_DATOS(fecha(f.fechaDatos), f.dias) : FICHA_SIN_SEMANA}{' '}
        <span className="small muted mono">{f.id}</span>
      </p>
      {f.vieja && f.dias !== null ? <div className="alert alert-warn" role="status"><p>{FICHA_DATOS_VIEJOS(f.dias)}</p></div> : null}
      <div className="card ficha-veredicto">
        <p><strong>{E.veredicto}:</strong> {sinPartir(f.veredicto.frase)}</p>
        {f.resumen ? <p className="ficha-resumen"><strong>{sinPartir(f.resumen)}</strong></p> : null}
        <p className="small"><strong>{E.cambia}:</strong> {sinPartir(f.veredicto.cambia)}</p>
        {cotizacionApagada ? <p className="small muted">{FICHA_COTIZACION_APAGADA}</p> : null}
      </div>
      <Pregunta titulo={P.vende}>
        <p>{E.ventasMes}: {f.vende.ventasMes === null ? <Sin /> : <>{entero(f.vende.ventasMes)} {E.piezas}</>}</p>
        {f.vende.estabilidad ? <p>{f.vende.estabilidad}</p> : null}
      </Pregunta>
      <Pregunta titulo={P.compite}>
        {c.lider ? (
          <p>
            {E.lider}: {c.lider.titulo ?? <Sin />} · {entero(c.lider.resenas)} {E.resenas} · {E.precio} {mxn(c.lider.precio)}
          </p>
        ) : <p className="muted">{E.sinTop}</p>}
        {c.pocas !== null ? <p>{E.pocas(c.pocas, c.total, K3_MIN)}</p> : null}
      </Pregunta>
      <Pregunta titulo={P.pagar}>
        {pagar.conIva || pagar.sinIva ? (
          <p className="small"><strong>{FICHA_CASO.titulo}</strong> {dos ? FICHA_CASO.dos : pagar.conIva ? FICHA_CASO.soloCon : FICHA_CASO.soloSin}</p>
        ) : null}
        <div className="ficha-cuentas">
          {pagar.sinIva ? <Cuenta titulo={E.sinIva} e={pagar.sinIva} /> : null}
          {pagar.conIva ? <Cuenta titulo={E.conIva} e={pagar.conIva} /> : null}
        </div>
        {pagar.cuadra ? null : <p className="small muted">{FICHA_CUENTA_NO_CUADRA}</p>}
        {f.avisoParametros ? <div className="alert alert-warn" role="status"><p>{f.avisoParametros}</p></div> : null}
      </Pregunta>
      <Pregunta titulo={P.riesgo}>
        <dl className="meta">
          <div><dt>{E.lote}</dt><dd>{r.lote === null ? <Sin /> : <>{entero(r.lote)} {E.piezas}</>}</dd></div>
          <div><dt>{E.costoLote}</dt><dd>{mxn(r.costoLote)}</dd></div>
          <div><dt>{E.ganancia}</dt><dd>{mxn(r.gananciaMensual)}</dd></div>
          <div><dt>{E.tope}</dt><dd>{mxn(r.tope)}</dd></div>
        </dl>
        <TextoRiesgo r={r} />
      </Pregunta>
      <Pregunta titulo={P.mal}>
        {f.semana === null ? <p className="muted">{FICHA_SIN_DATO}</p> : <Lista lineas={f.mal} />}
      </Pregunta>
      <Pregunta titulo={P.diferencio}>
        {f.semana === null ? <p className="muted">{FICHA_SIN_DATO}</p> : <Lista lineas={f.diferencio} />}
      </Pregunta>
      {f.enlace
        ? <p className="small"><a href={f.enlace} target="_blank" rel="noopener noreferrer">{FICHA_INVESTIGACION}</a></p>
        : <p className="small muted">{FICHA_SIN_INVESTIGACION}</p>}
      {r.moqMax !== null ? (
        <p className="small muted ficha-capital">
          {FICHA_CAPITAL(r.moqMax.toLocaleString('es-MX'), r.recomendadas === null ? null : r.recomendadas.toLocaleString('es-MX'))}
        </p>
      ) : null}
    </div>
  )
}

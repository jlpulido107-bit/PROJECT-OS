import type { ReactNode } from 'react'
import type { Escenario, Ficha } from '@/lib/radaros/eco-ficha'
import {
  FICHA_COTIZACION_APAGADA, FICHA_CUENTA_NO_CUADRA, FICHA_DATOS_VIEJOS, FICHA_ETIQUETAS as E, FICHA_INVESTIGACION, FICHA_MOQ,
  FICHA_MOQ_AYUDA, FICHA_SIN_DATO, FICHA_SIN_INVESTIGACION, FICHA_SIN_SEMANA, PREGUNTAS_FICHA as P,
} from '@/lib/radaros/eco-semana-textos'
import { formatoMxn } from '@/lib/radaros/pipeline-tabulador'

/**
 * «Ficha de decisión» de una idea de /eco (ORD-POS-222): las seis preguntas en palabras, el veredicto en una frase y el
 * dato que lo cambiaría. Solo pinta lo que calcula `construirFichas`; sin dato, «Sin dato» (nunca 0). Textos de
 * eco-semana-textos.ts; el único código en pantalla es el ID, en gris.
 */

function Sin() {
  return <span className="muted">{FICHA_SIN_DATO}</span>
}
const mxn = (v: number | null): ReactNode => (v === null ? <Sin /> : <span className="mono">{formatoMxn(v)} MXN</span>)
const entero = (v: number | null): ReactNode => (v === null ? <Sin /> : <span className="mono">{v.toLocaleString('es-MX')}</span>)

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

function Enlace({ href }: { href: string | null }) {
  return href
    ? <p className="small"><a href={href} target="_blank" rel="noopener noreferrer">{FICHA_INVESTIGACION}</a></p>
    : <p className="small muted">{FICHA_SIN_INVESTIGACION}</p>
}

function Lista({ lineas }: { lineas: string[] }) {
  return lineas.length ? <ul>{lineas.map((l) => <li key={l}>{l}</li>)}</ul> : <p>{E.nada}</p>
}

export function FichaDecision({ f, cotizacionApagada }: { f: Ficha; cotizacionApagada: boolean }) {
  const { compite: c, riesgo: r } = f
  return (
    <div className="ficha-decision">
      <p className="small">
        {E.semana}: {f.semana ?? <Sin />} <span className="small muted mono">{f.id}</span>
      </p>
      {f.semana === null ? <p className="small muted">{FICHA_SIN_SEMANA}</p> : null}
      {f.vieja && f.dias !== null ? <div className="alert alert-warn" role="status"><p>{FICHA_DATOS_VIEJOS(f.dias)}</p></div> : null}
      <div className="card ficha-veredicto">
        <p><strong>{E.veredicto}:</strong> {f.veredicto.frase}</p>
        <p className="small"><strong>{E.cambia}:</strong> {f.veredicto.cambia}</p>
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
        {c.pocas !== null ? <p>{E.pocas(c.pocas, c.total)}</p> : null}
      </Pregunta>
      <Pregunta titulo={P.pagar}>
        {f.pagar.conIva ? <Cuenta titulo={E.conIva} e={f.pagar.conIva} /> : null}
        {f.pagar.sinIva ? <Cuenta titulo={E.sinIva} e={f.pagar.sinIva} /> : null}
        {f.pagar.cuadra ? null : <p className="small muted">{FICHA_CUENTA_NO_CUADRA}</p>}
      </Pregunta>
      <Pregunta titulo={P.riesgo}>
        <dl className="meta">
          <div><dt>{E.lote}</dt><dd>{r.lote === null ? <Sin /> : <>{entero(r.lote)} {E.piezas}</>}</dd></div>
          <div><dt>{E.costoLote}</dt><dd>{mxn(r.costoLote)}</dd></div>
          <div><dt>{E.ganancia}</dt><dd>{mxn(r.gananciaMensual)}</dd></div>
          <div><dt>{E.tope}</dt><dd>{mxn(r.tope)}</dd></div>
          <div><dt>{FICHA_MOQ}</dt><dd>{r.moqMax === null ? <Sin /> : <>{entero(r.moqMax)} {E.piezas}</>} <span className="small muted">{FICHA_MOQ_AYUDA}</span></dd></div>
        </dl>
        {r.pasaTope === null ? null : <p>{r.pasaTope ? E.pasaTope : E.noPasaTope}</p>}
      </Pregunta>
      <Pregunta titulo={P.mal}>
        {f.semana === null ? <p className="muted">{FICHA_SIN_DATO}</p> : <Lista lineas={f.mal} />}
        <Enlace href={f.enlace} />
      </Pregunta>
      <Pregunta titulo={P.diferencio}>
        {f.semana === null ? <p className="muted">{FICHA_SIN_DATO}</p> : <Lista lineas={f.diferencio} />}
        <Enlace href={f.enlace} />
      </Pregunta>
    </div>
  )
}

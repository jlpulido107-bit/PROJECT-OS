import type { ReactNode } from 'react'
import { Badge, Section } from '@/components/ui'
import type { TarjetaCarta } from '@/lib/radaros/eco-carta'
import { FICHA_SIN_DATO } from '@/lib/radaros/eco-semana-textos'
import { formatoMxn } from '@/lib/radaros/pipeline-tabulador'

/**
 * «La carta» de /eco (ORD-POS-224, DEC-ECO-021): una tarjeta por producto, con su nombre, tres números y el semáforo.
 * Sin códigos en pantalla (ni ID, ni K1 a K6, ni nombres de columnas): el ID solo vive en el enlace a la ficha.
 */

const sin = <span className="muted">{FICHA_SIN_DATO}</span>
/** Monto con «MXN» pegado (espacio duro) para que nunca se parta en el teléfono. */
const mxn = (v: number | null): ReactNode => (v === null ? sin : <span className="mono monto">{formatoMxn(v)}{'\u00a0'}MXN</span>)
const n = (v: number) => v.toLocaleString('es-MX')

function Pedido({ p }: { p: TarjetaCarta['pedido'] }) {
  if (p.aviso) return <span className="muted">{p.aviso}</span>
  if (p.piezas === null) return sin
  const costo = p.costoLote === null ? null : <>{p.comoMaximo ? 'como máximo ' : ''}{mxn(p.costoLote)}</>
  if (p.lote !== null && p.piezas !== p.lote) {
    return <><span className="monto">{n(p.piezas)} piezas</span>, las que caben en tu tope (el lote de {n(p.lote)} cuesta {costo ?? sin})</>
  }
  return <><span className="monto">{n(p.piezas)} piezas</span>{costo ? <>, {costo}</> : null}</>
}

function Tarjeta({ t }: { t: TarjetaCarta }) {
  return (
    <li className="card carta-tarjeta">
      <h3>{t.nombre}</h3>
      <p className="carta-semaforo"><Badge tone={t.semaforo.tono}><span aria-hidden="true">{t.semaforo.color}</span> {t.semaforo.texto}</Badge></p>
      <dl className="carta-numeros">
        <div><dt>Se vende en</dt><dd>{mxn(t.precio)}</dd></div>
        <div><dt>Lo más que puedes pagar, por pieza puesta en Amazon</dt><dd>{mxn(t.costoMax)}</dd></div>
        <div><dt>Primer pedido</dt><dd><Pedido p={t.pedido} /></dd></div>
      </dl>
      {t.diasViejos !== null ? <p className="small muted">Precios de hace {n(t.diasViejos)} días</p> : null}
      {t.enlace ? <p className="small"><a href={t.enlace}>Ver la ficha completa</a></p> : null}
    </li>
  )
}

export function Carta({ tarjetas }: { tarjetas: TarjetaCarta[] }) {
  return (
    <Section title="La carta" id="carta">
      <ul className="carta-lista" aria-label="Productos de la carta">
        {tarjetas.map((t) => <Tarjeta key={t.id} t={t} />)}
      </ul>
    </Section>
  )
}

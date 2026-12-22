import type { ClaseVeredicto, Ficha } from './eco-ficha'
import { anclaIdea } from './eco-ideas'
import { leerParametros } from './pipeline-tabulador'

/**
 * «La carta» de /eco (ORD-POS-224, DEC-ECO-021): los productos que el propietario elige en CARTA_IDS, por su nombre,
 * con tres números y un semáforo. Funciones puras sobre PIPE_PARAMETROS (ya leída) y la ficha de cada ID: no leen, no
 * escriben y no calculan nada nuevo; cada número es el mismo de la ficha de decisión.
 */

/** Forma de un ID de idea de RADAROS (la misma del alta de ideas). */
const ID_IDEA = /^EC-\d{3,}$/
/** Sin NOMBRE_<ID> ni nombre en el dictamen: nunca se muestra el ID. */
export const CARTA_SIN_NOMBRE = 'Producto sin nombre'

export interface Carta {
  /** IDs de CARTA_IDS, sin espacios, sin repetidos y solo con forma de ID, en su orden. */
  ids: string[]
  /** NOMBRE_<ID> de PIPE_PARAMETROS, o null. */
  nombre: (id: string) => string | null
}

/** null si CARTA_IDS falta, está vacío o no trae ningún ID válido: entonces /eco se ve como siempre (criterio 1). */
export function leerCarta(parametros: unknown[][] | undefined): Carta | null {
  const p = leerParametros(parametros)
  const ids: string[] = []
  for (const parte of (p.texto('CARTA_IDS') ?? '').split(',')) {
    const id = parte.trim().toUpperCase()
    if (ID_IDEA.test(id) && !ids.includes(id)) ids.push(id)
  }
  if (!ids.length) return null
  return { ids, nombre: (id) => p.texto(`NOMBRE_${id}`)?.trim() || null }
}

export type Semaforo = { color: '🟢' | '🟡' | '🔴' | '⚪'; texto: string; tono: 'ok' | 'warn' | 'danger' | 'neutral' }

/** De la misma regla que decide la frase del veredicto (criterio 4); siempre con texto. */
export const SEMAFORO: Readonly<Record<ClaseVeredicto, Semaforo>> = {
  conviene: { color: '🟢', texto: 'Conviene', tono: 'ok' },
  sinCosto: { color: '🟡', texto: 'Falta la cotización', tono: 'warn' },
  riesgo: { color: '🟡', texto: 'Conviene, pero el pedido pasa tu tope', tono: 'warn' },
  kill: { color: '🔴', texto: 'No conviene', tono: 'danger' },
  arriba: { color: '🔴', texto: 'No conviene', tono: 'danger' },
  sinDictamen: { color: '⚪', texto: 'Faltan datos', tono: 'neutral' },
  sinPrecio: { color: '⚪', texto: 'Faltan datos', tono: 'neutral' },
}

export interface TarjetaCarta {
  id: string
  nombre: string
  /** Precio de venta de la ficha. */
  precio: number | null
  /** Costo máximo con que decide la ficha: sin IVA si se muestra (el más prudente); si no, con IVA. */
  costoMax: number | null
  /**
   * Piezas recomendadas y el costo del lote de la ficha; `comoMaximo` si el lote va al costo máximo (sin cotización).
   * ORD-POS-225: con 🔴 o ⚪, `aviso` lleva la frase y no hay piezas ni monto (DEC-ECO-021: nada que se contradiga).
   */
  pedido: { piezas: number | null; lote: number | null; costoLote: number | null; comoMaximo: boolean; aviso: string | null }
  semaforo: Semaforo
  /** Días de los datos si la ficha los da por viejos; si no, null. */
  diasViejos: number | null
  /** Destino de «Ver la ficha completa»; null si la ficha de ese ID no está en el ranking (no hay enlace). */
  enlace: string | null
}

/** «Primer pedido» con 🔴 «No conviene» (ORD-POS-225, criterio 1). */
export const PEDIDO_NO_CONVIENE = 'No aplica: no conviene pedir'
/** «Primer pedido» con ⚪ «Faltan datos» (criterio 2); el mismo «Sin dato» de la ficha. */
export const PEDIDO_SIN_DATO = 'Sin dato'

/** El ranking completo de la página: sus IDs (como los escribe SCORING) y si hay un filtro que oculta ideas. */
export interface RankingCarta {
  ids: readonly string[]
  filtrado: boolean
}

/**
 * ORD-POS-225, criterio 3: el enlace solo existe si la ficha de ese ID está en el ranking completo. Con el ranking
 * filtrado, lleva a /eco sin parámetros (la ficha podría estar oculta); si no, al ancla en la misma página.
 */
export function enlaceFicha(id: string, ranking: RankingCarta | null): string | null {
  const propio = ranking?.ids.find((r) => r.trim().toUpperCase() === id)
  if (propio === undefined) return null
  return `${ranking!.filtrado ? '/eco' : ''}#${anclaIdea(propio)}`
}

export function tarjetaCarta(id: string, nombre: string | null, f: Ficha, ranking: RankingCarta | null = null): TarjetaCarta {
  const r = f.riesgo
  const semaforo = SEMAFORO[f.veredicto.clase]
  const aviso = semaforo.color === '🔴' ? PEDIDO_NO_CONVIENE : semaforo.color === '⚪' ? PEDIDO_SIN_DATO : null
  return {
    id,
    nombre: nombre ?? f.nombre ?? CARTA_SIN_NOMBRE,
    precio: f.precio,
    costoMax: (f.pagar.sinIva ?? f.pagar.conIva)?.costoMax ?? null,
    pedido: aviso
      ? { piezas: null, lote: null, costoLote: null, comoMaximo: false, aviso }
      : { piezas: r.recomendadas, lote: r.lote, costoLote: r.costoLote, comoMaximo: r.costoLote !== null && !r.conCotizacion, aviso: null },
    semaforo,
    diasViejos: f.vieja ? f.dias : null,
    enlace: enlaceFicha(id, ranking),
  }
}

import { readFileSync } from 'node:fs'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { construirEco, type EcoRaw } from '@/lib/radaros/eco'

/**
 * ORD-POS-232 (criterios 1, 3 y 4) en pantalla: Compras (/eco/pipeline) con la foto de ORD-POS-231 y, EN MEMORIA, las
 * columnas §14.1 de PIPE_COTIZACIONES y una SETTINGS con K_PPC_PCT distinto de PIPE_PARAMETROS. Nunca lee Sheets.
 */
const estado = vi.hoisted(() => ({ result: null as unknown }))
vi.mock('@/lib/page-data', () => ({ privateEco: async () => ({ user: { email: 'revisor@example.com' }, result: estado.result }) }))

const { default: ComprasPage } = await import('@/app/(private)/eco/pipeline/page')

interface Pestana { encabezados: unknown[]; filas: unknown[][] }
const foto = JSON.parse(readFileSync(new URL('./fixtures/libro_eco_casos.json', import.meta.url), 'utf8')) as Record<string, unknown>
const base: EcoRaw = Object.fromEntries(
  Object.entries(foto)
    .filter((e): e is [string, Pestana] => typeof e[1] === 'object' && e[1] !== null && 'encabezados' in e[1])
    .map(([tab, p]) => [tab, [p.encabezados, ...p.filas]]),
)
const NOW = Date.UTC(2026, 11, 27, 18, 0, 0)

/** La foto no trae §14.1 ni SETTINGS: se agregan en memoria (precio por set, cantidad = MOQ, flete al CEDIS incluido). */
function raw(settings: unknown[][] | undefined): EcoRaw {
  const [enc, ...filas] = base.PIPE_COTIZACIONES!
  const iMoq = enc!.indexOf('MOQ')
  return {
    ...base,
    PIPE_COTIZACIONES: [[...enc!, 'PRECIO_POR', 'CANTIDAD_COTIZADA', 'UNIDADES_POR_SET', 'FLETE_CEDIS'], ...filas.map((f) => [...f, 'SET', f[iMoq], '1', '0'])],
    PIPE_PARAMETROS: [...base.PIPE_PARAMETROS!, ['PPC_PCT', '15']],
    ...(settings ? { SETTINGS: settings } : {}),
  }
}

async function html(r: EcoRaw, search: Record<string, string>) {
  estado.result = { estado: 'ok', vista: construirEco(r, NOW), fetchedAt: NOW }
  return renderToStaticMarkup(await ComprasPage({ searchParams: Promise.resolve(search) }))
}

describe('ORD-POS-232: Compras con un solo costo máximo', () => {
  beforeEach(() => { vi.stubEnv('ECO_TABULADOR', 'true') })
  afterEach(() => { vi.unstubAllEnvs() })

  it('avisa que los parámetros de costo no coinciden, con el nombre y los dos valores', async () => {
    const h = await html(raw([['K_PPC_PCT', '0.12']]), { producto: 'PP-018' })
    expect(h).toContain('Los parámetros de costo del motor y del dashboard no coinciden: PPC: K_PPC_PCT de SETTINGS 12 %; PPC_PCT de PIPE_PARAMETROS 15 %.')
    const igual = await html(raw([['K_PPC_PCT', '0.15']]), { producto: 'PP-018' })
    expect(igual).not.toContain('no coinciden')
  })

  it('el costo máximo es el del dictamen; sin dictamen, dice «calculado en el dashboard»', async () => {
    const h = await html(raw(undefined), { producto: 'PP-018' })
    expect(h).toContain('(dictamen 2026-W52)')
    expect(h).toContain('Del dictamen de RADAROS, semana 2026-W52')
    expect(h).not.toContain('>calculado en el dashboard<')
    const sin = await html({ ...raw(undefined), AMZ_DICTAMEN: [(foto.AMZ_DICTAMEN as Pestana).encabezados] }, { producto: 'PP-018' })
    expect(sin).toContain('>calculado en el dashboard<')
  })

  it('pone el costo por set calculado junto al COSTO_ATERRIZADO_MXN capturado y avisa la diferencia', async () => {
    const h = await html(raw(undefined), { producto: 'PP-018' })
    expect(h).toContain('Costo aterrizado por set: calculado y capturado (MXN)')
    expect(h).toContain('capturado en COSTO_ATERRIZADO_MXN')
    expect(h).toContain('Difieren por 30.00 MXN')
  })
})

# Colector con Workload Identity Federation

Guía del propietario (ORD-POS-174, ORD-POS-176 y ORD-POS-184, POS-071). El colector deja de escribir en la hoja con la clave JSON de una cuenta de
servicio y entra a Google sin claves, con Workload Identity Federation (WIF), como ya hace el
[botón de despliegue](despliegue-boton.md). Cierra la deuda X-8, que el preflight declara en P15.

**Estado (ORD-POS-184, 2026-12-01): hecho.** El colector escribe solo con WIF y ya no hay vuelta a la clave: el
secreto, las llaves y el acceso de la cuenta anterior se retiraron ([paso 8](#8-retirar-el-secreto-json-y-la-clave)),
`src/sync_sheets.py` ya no lee la clave y la fuente con clave se borró del repositorio. Los pasos quedan como registro
de lo que se hizo y para rehacer la identidad si hiciera falta.

Nombres (son los del código; si quieres otros, se cambia la fuente y el script con una orden, antes de copiar): cuenta
`project-os-colector`, pool `github-colector`, proveedor `github-actions` y variable `COLECTOR_WIF_PROVIDER`.

Piezas:

| Pieza | Qué hace |
|---|---|
| [`web/deploy/github/manual-github-evidence.yml`](../web/deploy/github/manual-github-evidence.yml) | La única fuente del workflow: con WIF y el [horario de las 00:17](#horario-de-las-0017-ord-pos-183). Corre la copia de `.github/workflows/`, que pones tú (paso 6). Las dos fuentes de transición, la de la clave y la de WIF con el horario de las 05:00 UTC, se retiraron con ORD-POS-184. |
| [`web/deploy/infra/wif-colector.sh`](../web/deploy/infra/wif-colector.sh) | Crea la cuenta del colector y su identidad de GitHub, sin claves. Simula por defecto; aplica con `--apply`. |
| [`src/sync_sheets.py`](../src/sync_sheets.py) | Solo escribe con WIF (ORD-POS-184): exige que las credenciales por defecto (ADC) sean de WIF y de la cuenta esperada. Ya no lee la clave JSON; sin credencial de WIF falla con un mensaje claro y no escribe. |

## Qué cambia en el workflow

- **Dos jobs.** `report` lee GitHub con su token de solo lectura, como hoy, y no tiene identidad de Google. `sync` es el
  único con `id-token: write`: entra a Google como la cuenta del colector y añade las filas. Solo corre con el horario
  o, a mano, con `sync_to_sheets`.
- **Sin clave ni secretos de Google.** `sync` no usa `secrets`: usa la variable `COLECTOR_WIF_PROVIDER` y la cuenta
  `project-os-colector@project-os-511102.iam.gserviceaccount.com`, escrita en la fuente. `sync_sheets.py` se niega a
  escribir si la credencial no es de WIF o si la identidad no es esa cuenta.
- **Cuenta propia, de mínimo privilegio.** No es la del despliegue ni comparte su pool. No tiene ningún rol en el
  proyecto: lo único que puede hacer es editar la hoja maestra, porque tú se la compartes (paso 4).
- **Horario:** desde ORD-POS-183, 06:17 UTC, las 00:17 de Mérida, y cada corrida con horario registra el día anterior
  completo ([abajo](#horario-de-las-0017-ord-pos-183)). `sync` sincroniza el informe que dejó `report` en la misma
  corrida, sin volver a calcular la fecha.

## Pasos

**Hechos.** El propietario completó los ocho pasos; el 8, antes de ORD-POS-184. Donde dicen «la clave» hablan de la
ruta anterior, que ya no existe.

Los pasos 1 a 5 se hacen una vez y no afectan a la corrida de la noche. `gcloud` se usa en Cloud Shell, no en la Mac
(DEC-POS-040, punto 3). Requisito: esta orden fusionada en `main` y el clon al día.

### 1. Variables de shell

Pega esto tal cual en Cloud Shell, dentro del clon de PROJECT-OS:

```bash
PROJECT_ID=project-os-511102
NUMERO_PROYECTO="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
CUENTA_COLECTOR="project-os-colector@${PROJECT_ID}.iam.gserviceaccount.com"
COLECTOR_WIF_PROVIDER="projects/${NUMERO_PROYECTO}/locations/global/workloadIdentityPools/github-colector/providers/github-actions"
echo "$NUMERO_PROYECTO"
```

`echo` debe mostrar solo dígitos. Si sale vacío, tu sesión de `gcloud` no apunta al proyecto: no sigas.

### 2. Simular la identidad

```bash
bash web/deploy/infra/wif-colector.sh
```

No llama a `gcloud`: imprime lo que haría. Revisa que el proveedor solo acepte `jlpulido107-bit/PROJECT-OS`, la rama
`main` y el workflow `manual-github-evidence.yml`, que el único rol sea `roles/iam.workloadIdentityUser` y que su
miembro termine en `attribute.repository/jlpulido107-bit/PROJECT-OS`.

### 3. Crear la cuenta de servicio y el binding WIF

```bash
bash web/deploy/infra/wif-colector.sh --apply
```

Pide escribir `AUTORIZO WIF COLECTOR`. Crea, si faltan, el pool `github-colector`, su proveedor y la cuenta
`project-os-colector`, y permite que la identidad de GitHub use esa cuenta (el binding). Lo que ya existe no se vuelve a
crear. No crea ninguna clave.

Desde ORD-POS-176 el binding es **por repositorio** (`principalSet` por `attribute.repository`), que es el que funcionó
el 27-nov-2026, y ya no por subject ([por qué](#por-qué-no-sirvió-el-binding-por-subject)). Quién puede entrar lo
sigue limitando la condición del proveedor: este repositorio, `main` y el workflow del colector. Si corriste el script
de ORD-POS-174, tienes además el binding por subject, que no sirve:
[quítalo](#quitar-el-binding-por-subject). Comprueba el resultado:

```bash
echo "$COLECTOR_WIF_PROVIDER"
gcloud iam service-accounts get-iam-policy "$CUENTA_COLECTOR" --project "$PROJECT_ID"
gcloud projects get-iam-policy "$PROJECT_ID" --flatten="bindings[].members" \
  --filter="bindings.members:serviceAccount:${CUENTA_COLECTOR}" --format="value(bindings.role)"
```

- El `echo` debe coincidir con el `COLECTOR_WIF_PROVIDER` que imprimió el script.
- El segundo comando debe listar `roles/iam.workloadIdentityUser` con un solo miembro: empieza por `principalSet://` y
  termina en `workloadIdentityPools/github-colector/attribute.repository/jlpulido107-bit/PROJECT-OS`. No debe haber
  ninguno que termine en `/*` (todo el pool) ni que nombre otro repositorio. Si además sale uno con
  `subject/repo:jlpulido107-bit/PROJECT-OS:ref:refs/heads/main`, es el de ORD-POS-174: [quítalo](#quitar-el-binding-por-subject).
- El tercero no debe imprimir nada: la cuenta no tiene ningún rol en el proyecto.

#### Quitar el binding por subject

Solo si la comprobación lo muestra. Es opcional (no da acceso a nadie más: solo sobra) y se puede repetir: si el
binding ya no está, no cambia nada.

```bash
bash web/deploy/infra/wif-colector.sh --apply --quitar-subject
```

Pide la misma frase. Vuelve a conceder el binding por repositorio (si ya está, queda igual), lee la política de la
cuenta y quita el de subject solo si está, y solo ese. Si prefieres el comando directo, hace lo mismo:

```bash
gcloud iam service-accounts remove-iam-policy-binding "$CUENTA_COLECTOR" --project "$PROJECT_ID" \
  --role roles/iam.workloadIdentityUser \
  --member "principal://iam.googleapis.com/projects/${NUMERO_PROYECTO}/locations/global/workloadIdentityPools/github-colector/subject/repo:jlpulido107-bit/PROJECT-OS:ref:refs/heads/main"
```

Si ese binding ya no existe, el comando directo termina con un error que lo dice: no pasa nada. Repite después la
comprobación del paso 3 y, de día, la [prueba a mano](#7-probar-a-mano-y-esperar-una-noche-buena).

### 4. Compartir la hoja maestra

En la [hoja maestra](https://docs.google.com/spreadsheets/d/16UXe7fm90fOTTVJhI_RZ8__I876u2buvjeLGr5cJ-Ic/edit):
**Compartir** → pega `project-os-colector@project-os-511102.iam.gserviceaccount.com` → **Editor** → desmarca
«Notificar». Solo esta hoja: no le compartas ninguna otra ni una carpeta.

La cuenta anterior, la de la clave, ya no tiene acceso a la hoja ([paso 8](#8-retirar-el-secreto-json-y-la-clave)).

### 5. Variable en GitHub

En el repositorio, *Settings → Secrets and variables → Actions → Variables* (variables, no secrets), crea
`COLECTOR_WIF_PROVIDER` con el valor que imprimió el `echo` del paso 3. No es un secreto: no da acceso por sí sola.

### 6. Copiar el workflow

En un PR tuyo (ningún agente edita `.github/workflows`; `main` exige PR). Hazlo de día, lejos de la hora del horario,
para tener tiempo de probar (paso 7):

```bash
git switch main
git pull
git switch -c propietario/colector-wif
cp web/deploy/github/manual-github-evidence.yml .github/workflows/manual-github-evidence.yml
cmp web/deploy/github/manual-github-evidence.yml .github/workflows/manual-github-evidence.yml && echo IDENTICOS
git add .github/workflows/manual-github-evidence.yml
git commit -m "Colector: sincronización con WIF, sin clave JSON (ORD-POS-174)"
git push -u origin propietario/colector-wif
```

Copia el archivo entero, sin retocarlo: el preflight solo tolera el colector si es **idéntico byte a byte** a su
fuente. Con esa copia, `P15` pasa a OK.

### 7. Probar a mano y esperar una noche buena

1. **Prueba a mano**, en cuanto fusiones el PR: *Actions → PROJECT-OS — Manual GitHub evidence report → Run workflow*,
   rama `main`, con `sync_to_sheets` activado. Deben quedar en verde los dos jobs, `report` y `sync`, y `SYNC_RUNS` debe
   tener una fila nueva. No repite evidencias. Si `sync` queda en rojo, mira [Si falla](#si-falla).
2. **Noche buena.** A la mañana siguiente, la corrida con horario (evento `schedule`) debe estar en verde, con su fila
   en `SYNC_RUNS`. Esa es la noche buena: la primera corrida con horario que escribió con WIF.

Si la prueba a mano falla, ya no hay vuelta a la clave: mira [Si falla](#si-falla). Mientras se arregla, esa noche no
se sincroniza; el día se recupera después a mano con `report_date`
([Recuperar días](#horario-de-las-0017-ord-pos-183)).

### 8. Retirar el secreto JSON y la clave

**Hecho** antes de ORD-POS-184, según la orden
([issue #407](https://github.com/jlpulido107-bit/PROJECT-OS/issues/407): se lanza después de borrar las dos llaves) y
el aviso del PM al lanzarla, el 2026-12-01. El propietario:

1. borró en GitHub el secreto `PROJECT_OS_GOOGLE_SERVICE_ACCOUNT_JSON`;
2. borró en Google las dos llaves de la cuenta de servicio anterior;
3. quitó a esa cuenta el acceso a la hoja.

Ningún agente lo comprobó: una sesión no lee secretos, IAM ni los permisos de la hoja. En GitHub sí consta que la
corrida a mano [46740049495](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46740049495) (2026-12-01,
20:38 UTC, en `main`) quedó en verde, con *Authenticate to Google Cloud* por WIF y *Sync verified evidence*.

Con eso ya no hay vuelta a la clave, y ORD-POS-184 retiró lo que quedaba de esa ruta en el repositorio:

- `src/sync_sheets.py` ya no lee `PROJECT_OS_GOOGLE_SERVICE_ACCOUNT_JSON`; sin credencial de WIF falla con un mensaje
  claro y no escribe.
- Se borraron la fuente con clave y la de WIF con el horario de las 05:00 UTC. El preflight solo tolera la fuente
  vigente.

## Horario de las 00:17 (ORD-POS-183)

**Por qué.** GitHub corrió el horario de las 05:00 UTC (23:00 de Mérida) con 8 a 11 horas de retraso, entre las 07:43 y
las 10:18 de Mérida del día siguiente. Sin fecha, el colector tomaba el día de hoy en Mérida, así que cada corrida
registró solo las primeras horas del día nuevo: las del 28, 29 y 30 de noviembre dicen «Generated 2026-11-28», «…29» y
«…30», y el resto de cada día se perdió.

**Qué cambia.**

- `src/collect_activity.py`: en una corrida con horario (`GITHUB_EVENT_NAME=schedule`) y sin `report_date`, registra
  el **día anterior** de Mérida, completo. A mano y sin fecha sigue registrando hoy; con `report_date`, esa fecha.
  Vale desde que se fusionó ([PR #405](https://github.com/jlpulido107-bit/PROJECT-OS/pull/405), 2026-12-01).
- La fuente vigente, [`manual-github-evidence.yml`](../web/deploy/github/manual-github-evidence.yml), pasa a
  `cron: '17 6 * * *'`: 06:17 UTC, las 00:17 de Mérida, recién terminado el día que registra. Lo demás no cambia.

**La copia la haces tú** (DEC-POS-045): ningún agente edita `.github/workflows` y `main` exige PR. La de este horario
ya está hecha ([PR #406](https://github.com/jlpulido107-bit/PROJECT-OS/pull/406), 2026-12-01): el workflow real es
idéntico a la fuente vigente, la única que el preflight tolera desde ORD-POS-184. Si una orden modifica otra vez la
fuente, la copia se repite así, de día:

```bash
git switch main
git pull
git switch -c propietario/colector-0017
cp web/deploy/github/manual-github-evidence.yml .github/workflows/manual-github-evidence.yml
cmp web/deploy/github/manual-github-evidence.yml .github/workflows/manual-github-evidence.yml && echo IDENTICOS
git add .github/workflows/manual-github-evidence.yml
git commit -m "Colector: horario a las 00:17 de Mérida (ORD-POS-183)"
git push -u origin propietario/colector-0017
```

Copia el archivo entero, sin retocarlo. Con la copia idéntica, `P11`, `P12` y `P15` siguen en OK. A la mañana
siguiente, la corrida con horario debe decir «Generated» con la fecha de **ayer**.

**Recuperar días.** Los días que quedaron incompletos (al menos del 28 al 30 de noviembre de 2026, y los que se pierdan
antes de la fusión) se recuperan uno por uno a mano: *Actions → PROJECT-OS — Manual GitHub evidence report → Run
workflow*, rama `main`, `report_date` con la fecha (`AAAA-MM-DD`) y `sync_to_sheets` activado. La sincronización no
duplica las evidencias que ya estaban. Revisa en `SYNC_RUNS` una fila por cada día recuperado. Un día de hoy que
todavía no termina, no lo recuperes: lo registra la corrida con horario de mañana.

## Si falla

En *Actions*, abre la corrida en rojo y mira en qué paso de `sync` se detuvo:

| Paso | Qué dice | Qué revisar |
|---|---|---|
| *Check the collector identity provider variable* | `Missing repository variable COLECTOR_WIF_PROVIDER` | Falta la variable del paso 5, o está vacía. |
| *Download the report collected by the report job* | No encuentra el artefacto | `report` no subió el informe. Vuelve a correr el workflow completo. |
| *Authenticate to Google Cloud* | Cualquier error | El valor de `COLECTOR_WIF_PROVIDER`: debe ser, entero, el que imprimió el paso 3. |
| *Sync verified evidence* | `ADC identity is not SHEETS_EXPECTED_SERVICE_ACCOUNT` | El workflow no es la copia exacta de la fuente. Repite el paso 6. |
| *Sync verified evidence* | `No Workload Identity Federation credential configured`, `No Workload Identity Federation credential found` o `Default credentials are not Workload Identity Federation`, siempre con `no sync attempted` | El sincronizador solo escribe con WIF (ORD-POS-184) y no la encontró: faltan sus variables, *Authenticate to Google Cloud* no dejó la credencial, o lo que hay es una clave JSON o el inicio de sesión de una persona. El workflow no es la copia exacta de la fuente: repite el paso 6. No escribió nada. |
| *Sync verified evidence* | `google.auth.exceptions.RefreshError: ('Unable to acquire impersonated credentials', …)` con `"code": 403`, `Permission 'iam.serviceAccounts.getAccessToken' denied on resource (or it may not exist)` y `"reason": "IAM_PERMISSION_DENIED"` | Es el error real del 26 y el 27-nov-2026: la identidad entró al pool (*Authenticate to Google Cloud* pasó), pero ningún binding de la cuenta la nombraba. Falta el binding por repositorio: repite el paso 3 con el script al día y su comprobación. Recién concedido puede tardar unos minutos. [Por qué](#por-qué-no-sirvió-el-binding-por-subject). |
| *Sync verified evidence* | Un error que nombra la «attribute condition» o el «audience» | **Hipótesis** (no lo probé contra Google): el valor de `COLECTOR_WIF_PROVIDER` no es el del paso 3, o la corrida no salió de `main`. |
| *Sync verified evidence* | `Google Sheets request failed (HTTP 403)` | La hoja no está compartida con `project-os-colector@…` como Editor (paso 4). Menos probable: la API de Sheets apagada en el proyecto; el dashboard ya la usa. |
| *Sync verified evidence* | `Expected exactly one report from the report job` | El artefacto de `report` no trae un informe, o trae más de uno. |

Lo demás no cambia: el paso que falló en `report`, la última fila de `SYNC_RUNS` y cómo apagar el horario están en
[operación](operacion.md#horario-del-colector-dec-pos-044-aprobada).

## Por qué no sirvió el binding por subject

Lo observado (logs de *Actions*, job `sync`, las tres corridas con `workflow_dispatch` desde `main` en el commit `48653e7`):

- [45862659405](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/45862659405) (26-nov) y
  [46024134102](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46024134102) (27-nov, 15:21 UTC):
  *Authenticate to Google Cloud* pasó y *Sync verified evidence* falló con el 403 de la tabla de arriba.
- [46025090830](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46025090830) (27-nov, 15:27 UTC): en verde,
  seis minutos después y con el mismo código, cuando agregaste a mano el binding
  `principalSet://…/workloadIdentityPools/github-colector/attribute.repository/jlpulido107-bit/PROJECT-OS`.

Lo que eso prueba: el proveedor aceptó el token (su condición usa `repository`, `ref` y `workflow_ref`, no `sub`) y el
atributo `repository` valía `jlpulido107-bit/PROJECT-OS`. Lo que no coincidía era el subject: el del token no era
`repo:jlpulido107-bit/PROJECT-OS:ref:refs/heads/main`, que es el que nombraba el binding. No fue un retraso de
propagación: el binding por subject llevaba al menos un día puesto.

**Hipótesis** de la causa (no vi el token; saberlo con certeza pide una prueba en vivo, que esta orden no hace): GitHub
cambió el formato del subject. Según su documentación, los repositorios creados después del 15-jul-2026 usan por
defecto un subject «inmutable», con los ID numéricos: `repo:OWNER@OWNER-ID/REPO@REPO-ID:ref:refs/heads/BRANCH` en vez
de `repo:OWNER/REPO:ref:refs/heads/BRANCH`
([GitHub, *OpenID Connect reference*, «Immutable subject claims»](https://docs.github.com/en/actions/reference/security/oidc)).
Este repositorio se creó el 2026-10-08 (API de GitHub), así que su subject llevaría esos ID y nunca sería igual al
texto sin ID que escribió ORD-POS-174. El claim `repository`, en cambio, sigue siendo `OWNER/REPO`, y por eso el
binding por `attribute.repository` sí coincide. Otras causas que no puedo descartar sin ver el token: una plantilla
de subject personalizada en el repositorio (misma página, «Customizing the subject claims») o una diferencia de
mayúsculas, que Google sí distingue
([google-github-actions/auth, *Troubleshooting*](https://github.com/google-github-actions/auth/blob/main/docs/TROUBLESHOOTING.md)).

Por qué el binding por repositorio es correcto y no más amplio de la cuenta: Google define `principal://…/subject/…`
para una sola identidad y `principalSet://…/attribute.NOMBRE/VALOR` para las identidades del pool con ese atributo
([Google, *Principal identifiers*](https://docs.cloud.google.com/iam/docs/principal-identifiers)); la guía de
`google-github-actions/auth` usa justo `attribute.repository` para `roles/iam.workloadIdentityUser`
([README](https://github.com/google-github-actions/auth#readme)). En este pool solo entra lo que deja pasar la
condición del proveedor (este repositorio, `main` y el workflow del colector), así que «todas las identidades de este
repositorio» son las mismas corridas de antes. Google recomienda además limitar por los ID numéricos, que no se
reutilizan ([Google, *Workload Identity Federation with deployment pipelines*](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)):
eso pediría modificar el proveedor y queda para otra orden.

Para confirmarlo sin tocar nada, tú puedes ver el subject real en Cloud Shell: en *Logs Explorer*, los registros de
auditoría de `sts.googleapis.com` o de `iamcredentials.googleapis.com` de una corrida muestran el `principalSubject`.
**Hipótesis:** solo aparecen si los registros de acceso a datos de esas API están activados; no lo comprobé.

## Qué no hace

- Ningún agente copia el workflow, ejecuta `wif-colector.sh --apply` (con o sin `--quitar-subject`), concede o quita
  bindings, crea la variable, comparte la hoja, retira el secreto ni borra la clave. Tampoco dispara el workflow.
- No crea claves de cuenta de servicio ni usa `secrets` de Google.
- No da a la cuenta del colector ningún rol en el proyecto, y no toca la cuenta ni el pool del despliegue.
- No cambia el horario, lo que se recoge ni lo que se escribe: sigue añadiendo filas a `EVIDENCIAS` y `SYNC_RUNS`, y
  nada más.

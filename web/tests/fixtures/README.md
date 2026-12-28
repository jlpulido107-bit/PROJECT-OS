# Fixtures de pruebas de web/

## `libro_eco_casos.json`

Foto del libro simulado del día de prueba de ECO (cinco productos ficticios: EC-016, EC-004, EC-018, EC-017 y EC-005).
La usa `tests/eco-contrato-casos.test.ts` (ORD-POS-231, DEC-ECO-023 inciso b) para comprobar que /eco la lee sin
«columnas faltantes».

- **Origen:** `tests/fixtures/libro_eco_casos.json` del repositorio RADAROS, en el commit `b242429` (ORD-ECO-069,
  RADAROS #146). No cambió hasta `6d60dac`, el `main` de RADAROS del 2026-12-27.
- **Sin editar:** se copia byte por byte. No se cambian datos ni encabezados aquí; si algo no cuadra, se corrige en
  RADAROS o en el dashboard, por su orden.
- **Cómo actualizarla:** en un clon de RADAROS, con el commit nuevo `<sha>`,

  ```sh
  git -C <clon-de-RADAROS> show <sha>:tests/fixtures/libro_eco_casos.json > web/tests/fixtures/libro_eco_casos.json
  ```

  Luego actualiza el commit de este README, corre `npm test` en `web/` y, si cambia un semáforo o un estado, ajústalo
  en la prueba solo con una decisión del propietario que lo diga.

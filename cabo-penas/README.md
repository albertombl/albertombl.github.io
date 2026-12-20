# Rachas diarias de Cabo Peñas

- Página: `/cabo-penas/`. Fuente: AEMET OpenData, serie diaria de la estación 1210X.
- La copia inicial contiene los datos de AEMET facilitados del 6 al 17 de diciembre de 2026.
- En Settings → Secrets and variables → Actions → New repository secret, crear `AEMET_API_KEY`. No pegarla en un archivo, el navegador público o el repositorio.
- Tras integrar los cambios en `main`, abrir Actions → Rachas de Cabo Peñas → Run workflow para la primera actualización. Después se ejecuta todos los días a las 07:23 UTC, sujeto a la cola de GitHub. Si GitHub desactiva el flujo por inactividad, reactivarlo en Actions.
- El flujo recupera los últimos 30 días hasta ayer, añade o corrige fechas y conserva el histórico anterior. No sustituye el fichero si falla la consulta. Solo publica fecha, racha en m/s y hora consignada por AEMET.
- GitHub Pages no vuelve a compilar por los commits del token automático. Por eso la página lee el JSON actualizado de la rama pública `main`; el JSON de Pages es respaldo ante errores, no el canal principal de actualización.

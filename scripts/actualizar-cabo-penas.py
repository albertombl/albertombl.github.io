"""Descarga las rachas diarias de AEMET para Cabo Peñas."""
import datetime as dt
import json
import math
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

STATION = "1210X"
HOST = "opendata.aemet.es"
OUT = pathlib.Path(__file__).resolve().parents[1] / "cabo-penas" / "rachas.json"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_json(url, headers=None):
    target = urllib.parse.urlsplit(url)
    if target.scheme != "https" or target.netloc != HOST:
        raise ValueError("Enlace de datos inesperado")
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as res:
        data = res.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("Respuesta demasiado grande")
    try:
        return json.loads(data.decode("utf-8-sig"))
    except UnicodeDecodeError:
        return json.loads(data.decode("latin-1"))


def merge(existing, payload, first, last):
    if not isinstance(payload, list):
        raise ValueError("Se esperaba una lista de observaciones")
    merged = {record["fecha"]: record for record in existing}
    valid = 0
    for row in payload:
        if row.get("indicativo") != STATION:
            continue
        day = dt.date.fromisoformat(row["fecha"])
        if not first <= day <= last or row.get("racha") in (None, "", "Ip"):
            continue
        speed = float(str(row["racha"]).replace(",", "."))
        if not math.isfinite(speed) or speed < 0:
            continue
        merged[day.isoformat()] = {
            "fecha": day.isoformat(),
            "racha_ms": speed,
            "hora_aemet": row.get("horaracha") or "",
        }
        valid += 1
    if not valid:
        raise ValueError("No hay rachas válidas de Cabo Peñas")
    return [merged[date] for date in sorted(merged)]


def main():
    key = os.environ.get("AEMET_API_KEY", "").strip()
    if not key:
        print("Falta el secreto AEMET_API_KEY.", file=sys.stderr)
        return 1
    today = dt.datetime.now(dt.timezone.utc).date()
    first, last = today - dt.timedelta(days=30), today - dt.timedelta(days=1)
    url = (f"https://{HOST}/opendata/api/valores/climatologicos/diarios/datos"
           f"/fechaini/{first}T00%3A00%3A00UTC/fechafin/{last}T23%3A59%3A59UTC/estacion/{STATION}")
    phase = "consulta inicial"
    try:
        envelope = read_json(url + "?" + urllib.parse.urlencode({"api_key": key}))
        if str(envelope.get("estado")) != "200":
            raise ValueError("AEMET no devolvió un enlace de datos correcto")
        phase = "descarga de observaciones"
        payload = read_json(envelope["datos"])
        previous = json.loads(OUT.read_text(encoding="utf-8"))
        updated = {**previous, "registros": merge(previous["registros"], payload, first, last)}
        if updated != previous:
            temp = OUT.with_suffix(".tmp")
            temp.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temp.replace(OUT)
        print(f"{len(updated['registros'])} rachas disponibles; último dato: {updated['registros'][-1]['fecha']}.")
        return 0
    except urllib.error.HTTPError as error:
        print(f"AEMET respondió con HTTP {error.code} en {phase}; se conserva el último fichero.", file=sys.stderr)
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        print("No se pudieron leer datos válidos de AEMET; se conserva el último fichero.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

# === CONFIGURACIÓN ===
ZONA_HORARIA = ZoneInfo("Europe/Madrid")
TEMA_NTFY = os.environ.get("NTFY_TOPIC", "").strip()
HORA_PROPOSITO = "06:00"
ARCHIVO_RUTINA = Path(__file__).parent / "rutina.json"


def formatear_duracion(minutos: int) -> str:
    horas, mins = divmod(minutos, 60)
    if horas and mins:
        return f"{horas}h {mins}min"
    if horas:
        return f"{horas}h"
    return f"{mins} min"


def programar_notificacion(titulo_ascii: str, mensaje: str, momento: datetime) -> bool:
    ahora = datetime.now(ZONA_HORARIA)
    if momento <= ahora + timedelta(seconds=15):
        print(f"⏭️  Omitida (hora ya pasada): {momento.strftime('%H:%M')} - {mensaje}")
        return False

    url = f"https://ntfy.sh/{TEMA_NTFY}"
    headers = {
        "Title": titulo_ascii,
        "Priority": "high",
        "At": str(int(momento.timestamp())),
    }

    respuesta = requests.post(
        url,
        data=mensaje.encode("utf-8"),
        headers=headers,
        timeout=10,
    )
    respuesta.raise_for_status()
    print(f"✅ Programada para {momento.strftime('%d/%m %H:%M')}: {mensaje}")
    return True


def main():
    if not TEMA_NTFY:
        raise ValueError("Falta configurar NTFY_TOPIC en GitHub.")

    para_manana = "--manana" in sys.argv
    fecha_base = datetime.now(ZONA_HORARIA).date() + timedelta(days=1 if para_manana else 0)

    with open(ARCHIVO_RUTINA, "r", encoding="utf-8") as f:
        datos = json.load(f)

    proposito = datos.get("propósito") or datos.get("proposito", "")
    bloques = datos.get("bloques", [])
    total = 0

    if proposito:
        h, m = map(int, HORA_PROPOSITO.split(":"))
        momento_prop = datetime(fecha_base.year, fecha_base.month, fecha_base.day, h, m, tzinfo=ZONA_HORARIA)
        if programar_notificacion("Proposito del dia", f"🎯 {proposito}", momento_prop):
            total += 1
            time.sleep(0.3)

    for bloque in bloques:
        h, m = map(int, bloque["hora"].split(":"))
        inicio = datetime(fecha_base.year, fecha_base.month, fecha_base.day, h, m, tzinfo=ZONA_HORARIA)
        aviso_previo = inicio - timedelta(minutes=5)
        tarea = bloque["tarea"]
        duracion_txt = formatear_duracion(bloque["duracion_min"])

        if programar_notificacion("Cambio de bloque", f"⏰ Cambia a: {tarea} en 5 min", aviso_previo):
            total += 1
            time.sleep(0.3)

        if programar_notificacion("Bloque actual", f"▶️ Ahora: {tarea} ({duracion_txt})", inicio):
            total += 1
            time.sleep(0.3)

    print(f"\nListo. Total de notificaciones programadas en ntfy.sh: {total}")


if __name__ == "__main__":
    main()

"""Publication vers Home Assistant : capteurs MQTT et historique mensuel (statistiques long terme)."""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

log = logging.getLogger("remb.publish")

TZ = ZoneInfo(os.environ.get("TZ", "Europe/Paris"))
PREFIX = "remboursements"
METRIC_NAMES = {
    "secu": "remboursé Sécu",
    "generation": "remboursé Génération",
    "reste": "reste à charge",
}
PERIODS = {"annee": "année", "mois": "mois"}


def person_label(person: str) -> str:
    return "Foyer" if person == "foyer" else person.capitalize()


def entity_values(summary: dict, now: datetime) -> dict[str, dict]:
    """Un dict par capteur : {'state', 'attrs', 'person', 'metric', 'period'} clé = unique_id."""
    year, month = f"{now.year:04d}", f"{now.year:04d}-{now.month:02d}"
    out: dict[str, dict] = {}
    for person, metrics in summary.items():
        for metric, by_month in metrics.items():
            this_year = {m: v for m, v in by_month.items() if m.startswith(year)}
            out[f"remb_{person}_{metric}_annee"] = dict(
                person=person, metric=metric, period="annee",
                state=round(sum(this_year.values()), 2),
                attrs={"annee": now.year, "par_mois": dict(sorted(this_year.items()))})
            out[f"remb_{person}_{metric}_mois"] = dict(
                person=person, metric=metric, period="mois",
                state=round(by_month.get(month, 0.0), 2), attrs={"mois": month})
    return out


def discovery_payload(uid: str, ent: dict) -> dict:
    base = f"{PREFIX}/{ent['person']}/{ent['metric']}/{ent['period']}"
    name = f"{person_label(ent['person'])} {METRIC_NAMES[ent['metric']]} ({PERIODS[ent['period']]})"
    return {
        "name": name,
        "unique_id": uid,
        "object_id": uid,
        "default_entity_id": f"sensor.{uid}",
        "state_topic": base,
        "json_attributes_topic": f"{base}/attrs",
        "availability_topic": f"{PREFIX}/status",
        "device_class": "monetary",
        "unit_of_measurement": "EUR",
        "icon": "mdi:medical-bag",
        "device": {
            "identifiers": ["remboursements_sante"],
            "name": "Remboursements santé",
            "manufacturer": "AmeliMutuelleHass",
        },
    }


def last_payment_payload(date: str) -> tuple[dict, str]:
    return ({
        "name": "Dernier remboursement",
        "unique_id": "remb_dernier_remboursement",
        "default_entity_id": "sensor.remb_dernier_remboursement",
        "object_id": "remb_dernier_remboursement",
        "state_topic": f"{PREFIX}/dernier_remboursement",
        "availability_topic": f"{PREFIX}/status",
        "device_class": "date",
        "icon": "mdi:calendar-check",
        "device": {"identifiers": ["remboursements_sante"], "name": "Remboursements santé"},
    }, date)


def reste_detail_payload() -> dict:
    return {
        "name": "Reste à charge (détail)",
        "unique_id": "remb_reste_detail",
        "default_entity_id": "sensor.remb_reste_detail",
        "object_id": "remb_reste_detail",
        "state_topic": f"{PREFIX}/reste_detail",
        "json_attributes_topic": f"{PREFIX}/reste_detail/attrs",
        "availability_topic": f"{PREFIX}/status",
        "icon": "mdi:format-list-bulleted",
        "device": {"identifiers": ["remboursements_sante"], "name": "Remboursements santé"},
    }


def reste_detail_values(lines: list[dict]) -> tuple[int, dict]:
    """État = nombre d'actes ; attributs = total et liste (date, personne, acte, reste)."""
    return len(lines), {"total": round(sum(x["reste"] for x in lines), 2), "lignes": lines}


def statistics_series(summary: dict, now: datetime) -> list[tuple[dict, list[dict]]]:
    """Une série cumulée par personne et par métrique, au rythme d'un point par mois."""
    series = []
    for person, metrics in summary.items():
        for metric, by_month in metrics.items():
            if not by_month:
                continue
            first = min(by_month)
            y, m = int(first[:4]), int(first[5:7])
            total, stats = 0.0, []
            while (y, m) <= (now.year, now.month):
                key = f"{y:04d}-{m:02d}"
                value = by_month.get(key, 0.0)
                total += value
                start = datetime(y, m, 1, tzinfo=TZ).astimezone(timezone.utc)
                stats.append({"start": start.isoformat(), "state": round(total, 2), "sum": round(total, 2)})
                y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            meta = {
                "source": PREFIX,
                "statistic_id": f"{PREFIX}:{person}_{metric}",
                "name": f"{person_label(person)} {METRIC_NAMES[metric]}",
                "unit_of_measurement": "EUR",
                "unit_class": None,
                "mean_type": 0,
                "has_sum": True,
            }
            series.append((meta, stats))
    return series


def import_statistics(series: list, token: str, url: str = "ws://supervisor/core/websocket") -> None:
    from websockets.sync.client import connect

    with connect(url, open_timeout=15, close_timeout=5) as ws:
        json.loads(ws.recv())  # auth_required
        ws.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(ws.recv()).get("type") != "auth_ok":
            raise RuntimeError("authentification WebSocket refusée")
        for n, (meta, stats) in enumerate(series, start=1):
            ws.send(json.dumps({"id": n, "type": "recorder/import_statistics",
                                "metadata": meta, "stats": stats}))
            reply = json.loads(ws.recv())
            if not reply.get("success"):
                raise RuntimeError(f"import {meta['statistic_id']} refusé : {reply.get('error')}")


class Publisher:
    """Publie les capteurs MQTT (discovery) et, si demandé, l'historique mensuel."""

    def __init__(self, store, mqtt_conf: dict | None, statistics: bool, token: str | None):
        self.store, self.mqtt_conf, self.statistics, self.token = store, mqtt_conf, statistics, token
        self.client = None
        if mqtt_conf:
            self._connect()

    def _connect(self) -> None:
        import paho.mqtt.client as mqtt

        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="remboursements_sante")
        if self.mqtt_conf.get("user"):
            c.username_pw_set(self.mqtt_conf["user"], self.mqtt_conf.get("password"))
        c.will_set(f"{PREFIX}/status", "offline", retain=True)
        c.on_connect = lambda cl, ud, fl, rc, pr=None: (
            cl.subscribe("homeassistant/status"), self.publish())
        c.on_message = lambda cl, ud, msg: (
            self.publish() if msg.payload == b"online" else None)
        c.connect_async(self.mqtt_conf["host"], int(self.mqtt_conf.get("port", 1883)))
        c.loop_start()
        self.client = c

    def publish(self) -> None:
        now = datetime.now(TZ)
        summary = self.store.monthly()
        if self.client:
            self._publish_mqtt(summary, now)
        if self.statistics and self.token:
            try:
                import_statistics(statistics_series(summary, now), self.token)
            except Exception:  # l'historique est un confort : on ne bloque pas le reste
                log.exception("Import de l'historique impossible")

    def _publish_mqtt(self, summary: dict, now: datetime) -> None:
        c = self.client
        for uid, ent in entity_values(summary, now).items():
            payload = discovery_payload(uid, ent)
            c.publish(f"homeassistant/sensor/{uid}/config", json.dumps(payload), retain=True)
            c.publish(payload["state_topic"], str(ent["state"]), retain=True)
            c.publish(payload["json_attributes_topic"], json.dumps(ent["attrs"]), retain=True)
        cfg, date = last_payment_payload(self.store.last_payment())
        c.publish("homeassistant/sensor/remb_dernier_remboursement/config", json.dumps(cfg), retain=True)
        if date:
            c.publish(cfg["state_topic"], date, retain=True)
        cfg = reste_detail_payload()
        count, attrs = reste_detail_values(self.store.reste_lines())
        c.publish("homeassistant/sensor/remb_reste_detail/config", json.dumps(cfg), retain=True)
        c.publish(cfg["state_topic"], str(count), retain=True)
        c.publish(cfg["json_attributes_topic"], json.dumps(attrs, ensure_ascii=False), retain=True)
        c.publish(f"{PREFIX}/status", "online", retain=True)

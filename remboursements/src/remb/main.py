"""Point d'entrée de l'App : serveur web, dossier surveillé, publication vers Home Assistant."""
from __future__ import annotations

import glob
import json
import logging
import os
import threading
import time

from .ingest import archive, ingest_file
from .publish import Publisher
from .store import Store
from .web import create_app

log = logging.getLogger("remb")


def load_options() -> dict:
    path = os.environ.get("REMB_OPTIONS", "/data/options.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def watch(folder: str, store: Store, publisher: Publisher, every: int = 30) -> None:
    os.makedirs(folder, exist_ok=True)
    while True:
        try:
            changed = False
            for path in sorted(glob.glob(os.path.join(folder, "*.pdf"))):
                res = ingest_file(store, path)
                log.info("%s : %s (%s nouvelles lignes)", res["file"], res["status"], res["new"])
                for w in res["warnings"]:
                    log.warning("%s : %s", res["file"], w)
                if res["status"] in ("importé", "déjà importé"):
                    archive(path)
                    changed = changed or res["status"] == "importé"
            if changed:
                publisher.publish()
        except Exception:
            log.exception("Erreur dans la surveillance du dossier")
        time.sleep(every)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    opts = load_options()
    data_dir = os.environ.get("REMB_DATA", "/data")
    store = Store(os.path.join(data_dir, "remboursements.db"))

    mqtt_conf = None
    if os.environ.get("MQTT_HOST"):
        mqtt_conf = {"host": os.environ["MQTT_HOST"], "port": os.environ.get("MQTT_PORT", "1883"),
                     "user": os.environ.get("MQTT_USER"), "password": os.environ.get("MQTT_PASSWORD")}
    publisher = Publisher(store, mqtt_conf, bool(opts.get("statistics_history", True)),
                          os.environ.get("SUPERVISOR_TOKEN"))

    folder = opts.get("watch_folder", "/share/remboursements")
    threading.Thread(target=watch, args=(folder, store, publisher), daemon=True).start()

    app = create_app(store, publisher.publish)
    app.run(host="0.0.0.0", port=8099, threaded=True)


if __name__ == "__main__":
    main()

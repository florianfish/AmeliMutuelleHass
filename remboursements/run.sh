#!/usr/bin/with-contenv bashio
# shellcheck shell=bash

if bashio::services.available "mqtt"; then
  export MQTT_HOST="$(bashio::services mqtt "host")"
  export MQTT_PORT="$(bashio::services mqtt "port")"
  export MQTT_USER="$(bashio::services mqtt "username")"
  export MQTT_PASSWORD="$(bashio::services mqtt "password")"
else
  bashio::log.warning "Service MQTT indisponible : les capteurs ne seront pas publiés."
fi

bashio::log.info "Démarrage de Remboursements santé"
exec python3 -m remb.main

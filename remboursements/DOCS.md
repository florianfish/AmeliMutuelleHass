# Remboursements santé

Dépose tes relevés PDF **Ameli** (relevé mensuel) et **Génération** (récapitulatif de remboursements) :
l'App les lit, ignore ce qui est déjà connu et met à jour les capteurs.

## Déposer un relevé

- Dans l'App (menu *Remboursements*) : glisser les PDF sur la zone prévue.
- Ou dans le dossier `/share/remboursements` : les PDF y sont lus automatiquement puis rangés dans `traites/`.

## Capteurs créés (MQTT)

Pour chaque personne et pour le foyer, en cumul de l'année (`_annee`) et sur le mois en cours (`_mois`) :

- `sensor.remb_<personne>_secu_*` : remboursé par l'Assurance Maladie
- `sensor.remb_<personne>_generation_*` : remboursé par Génération
- `sensor.remb_<personne>_reste_*` : reste à charge (indiqué par Génération)
- `sensor.remb_dernier_remboursement` : date du dernier paiement connu

Le capteur `_annee` porte l'attribut `par_mois` (montant de chaque mois).

## Historique

Si l'option `statistics_history` est active, l'App importe les cumuls mensuels dans les statistiques long terme
(`remboursements:<personne>_<metrique>`), affichables avec la carte *Statistics graph* (période : mois).

## Options

| Option | Rôle |
|---|---|
| `watch_folder` | Dossier surveillé (par défaut `/share/remboursements`) |
| `statistics_history` | Importer l'historique mensuel dans les statistiques |

Les PDF déposés dans la page web ne sont pas conservés. Seules les lignes extraites sont stockées
dans la base de l'App.

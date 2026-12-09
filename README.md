# AmeliMutuelleHass

App Home Assistant qui suit les remboursements de l'**Assurance Maladie (Ameli)** et de la
**mutuelle Génération** à partir des relevés PDF : on dépose un PDF, les capteurs se mettent à jour.

- Lecture des relevés mensuels Ameli et du récapitulatif Génération (aucun accès aux sites, pas de mot de passe).
- Un même acte n'est jamais compté deux fois : on peut redéposer un relevé ou un récapitulatif cumulatif.
- Personnes détectées automatiquement dans les PDF (un prénom par assuré) + total « Foyer ».
- Capteurs MQTT (Mosquitto) par personne : remboursé Sécu, remboursé Génération, reste à charge,
  en cumul de l'année et sur le mois en cours, plus la date du dernier remboursement.
- Historique mensuel importé dans les statistiques long terme de Home Assistant
  (identifiants `remboursements:<personne>_<metrique>`), utilisable avec la carte *Statistics graph*.

## Installation

1. Rendre le dépôt accessible à Home Assistant. Il ne contient aucune donnée personnelle
   (les PDF sont exclus par `.gitignore`, les tests utilisent des relevés fictifs), il peut donc être public.
   Dépôt privé : ajouter l'adresse avec un jeton d'accès, `https://<jeton>@github.com/florianfish/AmeliMutuelleHass`.
2. *Paramètres → Apps → Boutique → ⋮ → Dépôts* : ajouter l'adresse du dépôt.
3. Installer **Remboursements santé**, démarrer, puis ouvrir *Remboursements* dans la barre latérale.

## Utilisation

- **Page web (Ingress)** : glisser un ou plusieurs PDF.
- **Dossier** : déposer les PDF dans `/share/remboursements` (accessible par Samba ou SSH) ; ils sont lus
  toutes les 30 secondes puis rangés dans `traites/`.

Premier chargement : déposer les relevés Ameli mensuels et le récapitulatif Génération déjà téléchargés.
Pour un nouveau membre du foyer (son compte Ameli, par exemple), déposer ses relevés : ses capteurs apparaissent seuls.

## Règles de calcul

- Le mois retenu est celui du **paiement** (virement ou règlement au professionnel). Le tiers payant Génération
  n'ayant pas de date de virement, c'est la date du soin qui est utilisée.
- Ameli : montant versé après franchises et participations forfaitaires. Les lignes « pour information »
  (réglées directement au professionnel) sont comptées, sans déduire deux fois les franchises.
- Génération : montant remboursé par la mutuelle et reste à charge indiqués sur le récapitulatif.

## Développement

```
python -m pytest tests                     # relevés fictifs, aucune donnée réelle
python scripts/check_real_pdfs.py DOSSIER  # contrôle sur de vrais PDF (avertissements si un paiement ne concorde pas)
```

Les relevés contiennent des données de santé : ne jamais les versionner.

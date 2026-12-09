"""Relevés fictifs (prénoms inventés) reproduisant la mise en page des vrais documents."""

AMELI = """\
                                                                   Page 1/2
          assuré social ALICE EXEMPLE
 nº de Sécurité Sociale 2 00 00 00 000 000 00
Pour toutes vos démarches, utilisez le compte ameli

                  Voici le détail des versements vous concernant pour la période du 01/03/2026 au 31/03/2026 .
vos remboursements de soins
                                                                               montant  base du            montant
dates                   nature des prestations                                    payé rembours.     taux     versé

                        pour BOB né(e) le 01/01/2015
                        maladie
                        réf 7471 1111111111111
                        .
04/03/2026              SEANCE ORTHOPHO. Sect2            ( AMO 13.5 )            35,10        35,10   60 %          21,06
                        .
11/03/2026              SEANCE ORTHOPHO. Sect2            ( AMO 13.5 )            35,10        35,10   60 %          21,06
                        le 16/03/2026 : 42,12 euro(s)

                        pour ALICE né(e) le 01/01/1990
                        maladie
                        réf 7472 2222222222222
                        HORS PARCOURS COORDONNE
02/03/2026              C GENERALISTE Sect1 ( G )                                  30,00        30,00   30 %          10,40
02/03/2026              participation forfaitaire Sect1 ( PFH )                                                        -2,00
                        A noter :
09/03/2026              G pour ALICE né(e) le 01/01/90                (2600611248)                                     -2,00
                        le 05/03/2026 : 6,40 euro(s)
pour information
                                                                               montant  base du            montant
dates                   nature des prestations                                    payé rembours.     taux     versé
                        pour ALICE né(e) le 01/01/1990
                        maladie
                        réf 7471 2222222222223
02/03/2026              PHARMACIE ( PH7 )                                          10,00        10,00   65 %           6,50
                                                       (1)
                        franchise à retenir ( FRT )                                                                    -1,00
02/03/2026              HONOR. DISPENS. ( HD7 )                                     1,02         1,02   65 %           0,66
                        réglé le 06/03/2026 au destinataire PHARMACIE DU PORT : 7,16 euro(s)
                        maladie
                        réf 7471 2222222222224
03/03/2026              ACTE BIOLOGIE ( B 56.0 )                                   14,00        14,00   60 %           8,40
                        participation forfaitaire à retenir ( PFT )                                                    -2,00
                        réglé le 10/03/2026 au destinataire LBM LABO DES
                        TESTS : 8,40 euro(s)
"""

GENERATION = """\
VOS REFERENCES
MR EXEMPLE ALICE
N° adhérent : 0000000
RÉCAPITULATIF DE VOS REMBOURSEMENTS FRAIS DE SANTÉ
Période du 01/01/2026 au 30/06/2026
PRESTATIONS REMBOURSEMENTS
Sécurité Sociale Date Type de soin Coût total
du soin Taux Montant Génération Autre Comp* Reste àcharge Informations
Pour ALICE
 02/03/2026 PHARMACIE 65%                    10.00           65         6.50           3.50            0.00      0.00
 02/03/2026 HONORAIRE PHARMACIEN              1.02           65         0.66           0.36            0.00      0.00
                    La somme de 3.86 euros a été directement versée au professionnel de santé : PHARMACIE DU PORT

 02/03/2026 CONSULTATION                     30.00           30        10.40           9.00            0.00     10.60
     Nous vous avons versé le 05/03/2026 la somme de 9.00€ dans un virement global de 18€ sur le compte bancaire de MR EXEMPLE ALICE
Pour BOB
ACTE D'IMAGERIE
 12/03/2026                                   7.98           60         4.79           3.19            0.00      0.00 DENTAIRE
 12/03/2026 ACTE D'IMAGERIE
 DENTAIRE                                     7.98           60         4.79           3.19            0.00      0.00
     Nous vous avons versé le 17/03/2026 la somme de 6.38€ sur le compte bancaire de MR EXEMPLE ALICE
 17/06/2026 APPAREILLAGE                     70.0060         8.66          58.44           0.00          2.90
                                            dont 38.24€ au titre de la surcomplémentaire
     Nous vous avons versé le 22/06/2026 la somme de 58.44€ sur le compte bancaire de MR EXEMPLE ALICE
 03/12/2025 CONSULTATION
 SPECIALISTE                                 26.50           70        18.55           7.95            0.00      0.00 TP PEC ROC
La somme de 7.95 euros a été directement versée au professionnel de santé : CLINIQUE EXEMPLE
"""

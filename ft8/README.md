# QO-100 en FT8 — comparatif du 19 décembre 2026

Sur trois minutes de réception, onze cycles complets de 15 secondes ont donné **15 décodages en accord fixe et 91 avec le suivi des balises**. Le même signal enregistré alimente les deux essais. Le nombre de messages émis est inconnu et un appel répété sur deux cycles compte deux fois. Les chiffres décrivent donc cet enregistrement, sans prédire le gain sur une autre station.

## Lire les deux spectrogrammes

[![Appel CQ d’OK1FAV en accord fixe en haut et avec l’AFC en bas. Les cadres montrent les motifs de synchronisation successifs.](avant-apres.png)](avant-apres.png)

À **14 h 15 min 45 s UTC**, le décodeur a lu cinq messages avec l’AFC, dont `CQ OK1FAV JO60` à −8 dB. En accord fixe, aucun message n’est sorti. Les deux tracés présentent le même appel, aux mêmes échelles de temps et de fréquence audio.

Le FT8 répète un motif de sept symboles au début, au milieu et à la fin de la transmission. Pour chaque cadre, on relève la fréquence dominante de chaque symbole, puis on calcule la moyenne des sept fréquences. Le déplacement entre le premier et le dernier cadre passe de **+21,7 Hz à +0,6 Hz**.

| Réglage | Début | Milieu | Fin | Déplacement |
| --- | ---: | ---: | ---: | ---: |
| Accord fixe | 2 329,82 Hz | 2 339,64 Hz | 2 351,50 Hz | +21,7 Hz |
| AFC par balises | 2 327,11 Hz | 2 327,68 Hz | 2 327,75 Hz | +0,6 Hz |

Les différences sont calculées avant arrondi.

## Résultats par cycle

| Heure UTC | Excursion des balises | Accord fixe | Avec AFC |
| --- | ---: | ---: | ---: |
| 14:15:15 | 24,8 Hz | 2 | 4 |
| 14:15:30 | 17,5 Hz | 2 | 8 |
| 14:15:45 | 34,6 Hz | 0 | 5 |
| 14:16:00 | 45,4 Hz | 0 | 9 |
| 14:16:15 | 56,0 Hz | 0 | 9 |
| 14:16:30 | 55,2 Hz | 0 | 10 |
| 14:16:45 | 33,3 Hz | 0 | 8 |
| 14:17:00 | 18,4 Hz | 5 | 14 |
| 14:17:15 | 31,9 Hz | 0 | 6 |
| 14:17:30 | 23,6 Hz | 2 | 13 |
| 14:17:45 | 9,8 Hz | 4 | 5 |
| **Total** | | **15** | **91** |

L’excursion correspond à la différence entre les fréquences extrêmes estimées sur les balises pendant les 15 secondes du cycle. Elle peut dépasser le déplacement mesuré entre deux motifs sur un seul signal FT8.

[Tableau CSV](comparatif-ft8.csv) · [Spectrogrammes en pleine résolution](avant-apres.png)

## Protocole

1. Enregistrer simultanément les trois balises et le canal FT8 avant correction. Garder les onze cycles complets et écarter les deux fractions de cycle aux extrémités.
2. Pour l’accord fixe, recaler la fréquence sur la dérive médiane estimée pendant la première demi-seconde de chaque cycle, puis conserver ce réglage jusqu’au cycle suivant.
3. Pour l’AFC, appliquer le suivi des trois balises à intervalles de 25 ms sur les mêmes échantillons.
4. Démoduler les deux versions en USB à 10 489,540018 MHz, filtrer de 200 à 3 000 Hz et rééchantillonner à 12 kHz. Décoder chaque fichier dans son propre répertoire avec `jt9` de WSJT-X 3.2.0 en mode FT8, profondeur 3.

```sh
jt9 -8 -p 15 -d 3 -L 200 -H 3000 -a . -t . 261219_141545.wav
```

La capture FT8 comprend un quatrième canal en plus des trois balises. Le script `record.py` du dépôt enregistre uniquement les balises pour les [mesures de stabilité](../MESURES.md). Les enregistrements radio bruts restent à la station.

[Article complet sur F4EGM.ovh](https://www.f4egm.ovh/posts/satellites/qo-100-afc-ft8/) · [Retour au projet](../README.md)

73 de F4EGM

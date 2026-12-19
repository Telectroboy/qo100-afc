# Vérification sur QO-100, 19 décembre 2026

Les écarts sont exprimés par rapport aux balises reçues. Aucun étalon de fréquence extérieur n’a été utilisé. L’AFC peut corriger ce qui est commun au signal reçu. La dérive propre à un émetteur distant reste présente.

## Rejeu du défaut

Le suivi précédent limitait le rattrapage à 2,5 Hz par bloc de 100 ms. Sur la capture de 90 secondes, l’écart a atteint −7,56 Hz sur la fenêtre commençant à 47,4 s après un mouvement rapide des balises. En rejouant le signal brut avec le suivi à 25 ms, la fenêtre correspondante donne +0,15 Hz environ. Le rapprochement tient compte du tampon de 300 ms et des deux premiers blocs omis par le rejeu. Les ports ne sont pas synchronisés à l’échantillon près.

Un rejeu de suivi fin ne simule pas le démarrage du récepteur. Les deux tests en direct ont eu lieu à des moments différents. La durée d’une fenêtre et son alignement modifient les estimations. Les fenêtres glissantes sont corrélées.

## Contrôles sur la sortie

- **Mesure combinée** — phase_check.py applique le détecteur spectral de contrôle sur 400 ms tous les 100 ms. Il utilise les mêmes balises que l’AFC et un calcul différent du suivi à 25 ms.
- **Balise centrale seule** — bpsk.py estime la fréquence du carré de la BPSK sur une seconde. La grille de lecture est espacée de 0,125 Hz. Les valeurs dont le pic ne dépasse pas vingt fois la puissance médiane sont rejetées.
- **Pics CW séparés** — report.py calcule le milieu des deux raies dominantes sur 600 ms. Il conserve le contrôle utilisé pour l’ancienne AFC. Il teste les fenêtres sans recouvrement, puis les six alignements au pas de 100 ms. La manipulation Morse peut déplacer les maxima spectraux. Ce contrôle peut rejeter des fenêtres ou donner un écart que les deux autres méthodes ne confirment pas.

## Essai de 120 secondes après acquisition

| Contrôle | Fenêtres valides / total | Sous 1 Hz parmi les valides | Médiane absolue | Maximum absolu |
| --- | ---: | ---: | ---: | ---: |
| CW et BPSK combinées | 1 197 / 1 197 | 1 197 | 0,032 Hz | 0,6745 Hz |
| BPSK seule | 117 / 120 | 117 | 0 Hz sur la grille | 0,25 Hz |
| CW séparées, sans recouvrement | 188 / 200 | 184 | 0,040 Hz | 2,57 Hz |
| CW séparées, fenêtres glissantes | 1 095 / 1 195 | 1 075 | 0,040 Hz | 2,79 Hz |

À 94,1 s, le contrôle par pics CW donne +2,79 Hz. Sur ce passage, le contrôle combiné centré donne +0,042 Hz et la BPSK seule sur la fenêtre de 600 ms donne 0 Hz sur sa grille. Le désaccord est compatible avec un déplacement des maxima des raies CW. Il ne prouve pas une dérive commune de 2,79 Hz.

Le décodeur FT8 intégré a affiché des messages sur quatre cycles consécutifs, de 13 h 58 min 00 s à 13 h 58 min 45 s UTC. Cette observation confirme le fonctionnement du décodage. Pour comparer les deux réglages, un [essai FT8 distinct sur onze cycles](ft8/README.md) a ensuite donné 15 décodages en accord fixe et 91 avec l’AFC.

Ces résultats ne garantissent pas une erreur instantanée inférieure à 1 Hz. Les fenêtres moyennent le signal et peuvent masquer des excursions brèves. L’acquisition, les pertes de balise et les variations rapides de l’oscillateur restent des limites.

# QO-100 AFC pour OpenWebRX+

Correction de la dérive en réception sur le transpondeur à bande étroite de QO-100. Le relais traite le flux IQ commun avant la cascade et les démodulateurs. Il cible un seul profil RTL-SDR. Son indicateur affiche la dérive, la correction, la vitesse estimée et le résidu mesuré en sortie.

**Configuration testée** — OpenWebRX+ 1.2.133 sous Docker, Linux x86-64, Python 3.11, NumPy 2.2.4, entrée complexe float32 à 1 024 000 échantillons/s, centre 10 489 700 000 Hz. Le récepteur doit couvrir simultanément les deux balises CW et la BPSK centrale. Les fréquences et les filtres sont définis pour ce profil. Le système agit uniquement sur la réception.

[Résultats et limites des essais](MESURES.md) · [Plan de bande AMSAT-DL](https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/)

## FT8 avant et après correction

Sur les **11 cycles complets du même enregistrement** de QO-100, le décodeur a lu **15 messages en accord fixe et 91 avec l’AFC**. L’accord fixe était recalé au début de chaque cycle.

[![Spectrogrammes du même appel CQ. Les trois motifs de synchronisation se décalent de 21,7 Hz en accord fixe et de 0,6 Hz avec l’AFC.](ft8/avant-apres.png)](ft8/avant-apres.png)

*Appel d’OK1FAV, le 19 décembre 2026 à 14 h 15 min 45 s UTC. Les cadres repèrent les trois répétitions du même motif de synchronisation. Sur ce cycle, le décodeur a lu cinq messages avec l’AFC et aucun en accord fixe.*

[Protocole et résultats par cycle](ft8/README.md) · [Données CSV](ft8/comparatif-ft8.csv)

### À lire sur F4EGM.ovh

- [AFC sur QO-100 — stabiliser le FT8 avec les trois balises et OpenWebRX+](https://www.f4egm.ovh/posts/satellites/qo-100-afc-ft8/)
- [QO-100 : régler la parabole à l’oreille avec OpenWebRX+ et un téléphone](https://www.f4egm.ovh/posts/satellites/qo-100-pointage-openwebrx/)

## Régler la parabole depuis un téléphone

Le [cadran de pointage](pointage/README.md) utilise les trois balises déjà reçues par OpenWebRX+. Fixez une référence, déplacez légèrement la parabole et comparez la nouvelle position à la précédente. Le son monte avec le niveau pour permettre le réglage sans regarder l’écran.

[<img src="pointage/apercu.png" width="290" alt="Cadran mobile QO-100 en réception, avec aiguille, référence et historique">](pointage/apercu.png)

[Installation et utilisation du cadran](pointage/README.md) · [Code du relais et de la page mobile](pointage/)

## Pourquoi la correction suit les mouvements rapides

1. **Acquisition.** Le module legacy.py reconnaît au moins trois des quatre raies F1A sur un spectre d’une seconde et demande deux mesures cohérentes. La plage de recherche est de ±120 kHz. Une balise qui reste sur la même tonalité peut ralentir cette étape.
2. **Suivi.** Toutes les 100 ms, capture.py extrait trois canaux à 8 kéch/s. Sur les dernières 500 ms, precise.py estime quatre fréquences à 25 ms d’intervalle. Le produit des deux balises CW annule les décalages de modulation lorsqu’ils sont opposés. La dérive commune apparaît alors au double de sa fréquence. Le carré de la BPSK apporte un deuxième indice. La boucle exige les deux balises CW.
3. **Affinage.** Le logiciel retire provisoirement la dérive estimée et mesure la rotation de phase restante. Deux estimations voisines doivent confirmer un saut de plus de 4 Hz. Si le signal manque, le logiciel extrapole pendant 200 ms, puis conserve la dernière correction. Après une seconde de perte, la recherche large peut reprendre.
4. **Correction.** Le tampon de 300 ms permet de corriger les échantillons correspondant à la mesure. Chaque segment de 25 ms relie deux fréquences par une rampe. L’intégrale de cette rampe donne la phase appliquée aux IQ. La phase reste continue, y compris au changement de bloc. Après l’acquisition, la limite de 20 Hz par segment permet de rattraper une excursion rapide.
5. **Contrôle.** tracker.py mesure le résidu sur la sortie pendant 400 ms. Le serveur publie son état toutes les 500 ms. Le navigateur vérifie cet état toutes les 600 ms. Un tiret indique une valeur indisponible. Le DT des décodages peut inclure le retard du tampon.

## Tester sans récepteur

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 test_ft8.py
```

Le test facultatif de la capture initiale nécessite le fichier local de référence de la station (une seconde, écart d’environ +369 Hz). Il se lance avec `python3 test_ft8.py - < balises.iq`. Le dépôt exclut les enregistrements et les identifiants locaux.

## Raccordement à OpenWebRX+

Cette intégration dépend du code de la version testée. Le crochet de démarrage vérifie l’empreinte du fichier source avant de le modifier. Il refuse les versions inconnues en mode de vérification. Vérifier la disponibilité de NumPy **dans le conteneur**. Sur la station d’origine, runtime.py trouve aussi NumPy dans le répertoire de l’extension VARA.

Exécuter `python3 configure.py UUID_DU_RECEPTEUR UUID_DU_PROFIL` en remplaçant les deux arguments par les UUID locaux. Le dossier build contient alors le crochet de démarrage et le module d’affichage personnalisés.

Sur une installation où les dossiers cont-init.d et plugins sont déjà montés dans le conteneur, sauvegarder les deux dossiers et le fichier source avant installation. Depuis la racine du dépôt, adapter BASE et le nom du conteneur. Les commandes suivantes s’exécutent sur l’hôte Docker disposant des droits d’écriture. Le redémarrage interrompt toutes les écoutes.

```sh
set -eu
BASE=/opt/owrx-docker
C=owrx-mbe
D="$BASE/cont-init.d"
W="$BASE/plugins/receiver"
install -d "$D/.qo100" "$W/qo100"
install -m644 afc.py runtime.py capture.py precise.py legacy.py tracker.py record.py test_ft8.py "$D/.qo100/"
install -m755 build/96-qo100 "$D/"
docker exec "$C" python3 -B /etc/cont-init.d/96-qo100 --check
docker exec "$C" python3 -B /etc/cont-init.d/.qo100/test_ft8.py
install -m644 build/qo100.js "$W/qo100/"
grep -Fqx "Plugins.load('qo100');" "$W/init.js" || printf "\nPlugins.load('qo100');\n" >> "$W/init.js"
docker restart "$C"
```

Le dossier plugins doit être monté sous /usr/lib/python3/dist-packages/htdocs/plugins et le processus doit pouvoir écrire dans receiver/qo100. Recharger la page et vérifier le verrouillage sur le profil configuré. Le fichier receiver/qo100/state.json contient la télémétrie.

**Retrait.** Avec les mêmes variables, exécuter `docker exec "$C" python3 -B /etc/cont-init.d/96-qo100 --remove`, déplacer le fichier 96-qo100 hors de cont-init.d et retirer uniquement la ligne de chargement de qo100 dans init.js. Redémarrer le conteneur.

## Mesurer la sortie

Le script record.py peut lire simultanément le port local brut de rtl_connector et le port du relais. Repérer leurs arguments -p respectifs dans le conteneur. Lancer après verrouillage avec les deux numéros de port. L’option -t de docker exec corromprait la sortie binaire.

```sh
docker exec "$C" python3 -B /etc/cont-init.d/.qo100/record.py "$RAW_PORT" "$AFC_PORT" --seconds 120 > essai.bin
python3 report.py essai.bin
python3 accuracy.py essai.bin
python3 bpsk.py essai.bin
python3 phase_check.py essai.bin
```

Les fichiers contiennent des blocs de 100 ms en complex64, de forme (temps, flux brut puis corrigé, balise basse puis centrale puis haute, 800 échantillons). La référence brute est décalée de la valeur imprimée au lancement. Les deux connexions TCP ne sont pas synchronisées à l’échantillon près. Le délai de sortie doit être pris en compte pour rapprocher les événements. Pour rejouer le suivi fin, ajouter à accuracy.py un argument numérique égal à la dérive initiale relative à la référence brute en Hz.

73 de F4EGM

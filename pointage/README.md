# Pointer la parabole QO-100 avec son téléphone

Ce cadran aide à affiner le pointage d’une parabole qui reçoit déjà QO-100. Il affiche la puissance des balises par rapport au bruit voisin. La hauteur du son suit l’aiguille. Le téléphone ouvre une page web, sans application à installer.

<img src="apercu.png" width="330" alt="Page mobile en réception réelle avec l’échelle fine, l’écart à la référence et la courbe sur 30 secondes">

*Capture en réception réelle dans un navigateur au format mobile. Les chiffres dépendent de la station et du lissage choisi.*

[Lire l’article de F4EGM sur le réglage de la parabole à l’oreille](https://www.f4egm.ovh/posts/satellites/qo-100-pointage-openwebrx/)

## Avant de commencer

- Installer [l’AFC QO-100](../README.md) et vérifier que son indicateur passe à « verrouillé ». Le cadran suspend la mesure en recherche ou en maintien.
- Utiliser le profil testé à 10 489 700 000 Hz, débit 1 024 000 échantillons/s et FFT de 8 192 points. Le récepteur doit démarrer sur le profil QO-100 lors de sa sélection. Le relais ne force aucun changement du profil partagé.
- Prévoir Node.js 20 ou plus récent et le module `ws`. La procédure décrit Debian avec systemd, sur l’hôte qui fait tourner OpenWebRX+. Le relais fonctionne en dehors du conteneur.
- Le serveur du cadran écoute en HTTP sans authentification. Réserver son accès au réseau local de confiance ou à une adresse de VPN privé. Ne pas rediriger le port 8765 depuis Internet.

## 1. Installer le relais

Dans un terminal sur le serveur, avec le compte qui lancera le service, exécuter les commandes suivantes. Si le dépôt est déjà présent, utiliser son dossier `pointage` directement.

```sh
sudo apt update
sudo apt install git nodejs node-ws
node --version
node -p "require.resolve('ws')"
git clone https://github.com/Telectroboy/qo100-afc.git
cd qo100-afc/pointage
install -d "$HOME/pointage-qo100" "$HOME/.config/systemd/user"
install -m 644 server.js signal.js index.html icone.png "$HOME/pointage-qo100/"
install -m 644 pointage-qo100.service "$HOME/.config/systemd/user/"
```

Vérifier que `node --version` affiche au moins v20. La version fournie dépend de Debian. Le fichier service attend Node dans `/usr/bin/node`.

## 2. Choisir l’adresse du serveur

Repérer l’adresse IPv4 **du serveur** accessible au téléphone, puis modifier le service.

```sh
ip -brief -4 address
nano "$HOME/.config/systemd/user/pointage-qo100.service"
```

Par défaut, seul le serveur peut ouvrir le cadran. Pour autoriser le téléphone, ajouter l’adresse de l’interface Wi-Fi, Ethernet ou Tailscale à la fin de la ligne ExecStart. Exemple à adapter pour un serveur dont l’adresse locale serait 192.168.1.50.

```ini
ExecStart=/usr/bin/node %h/pointage-qo100/server.js 127.0.0.1 192.168.1.50
```

Plusieurs adresses peuvent être indiquées, séparées par une espace. Pour un accès stable sur le réseau local, réserver l’adresse du serveur dans le DHCP de la box.

| Réglage | Valeur par défaut | Utilisation |
| --- | --- | --- |
| OWRX_URL | `http://127.0.0.1:8073` | Adresse d’OpenWebRX+ vue par le relais, sans chemin |
| OWRX_PROFILE | `SAT QO-100` | Libellé complet et exact de la liste des récepteurs |

Conserver les guillemets des lignes Environment. Si le serveur et le récepteur sont sur deux machines différentes, synchroniser leurs horloges. Le relais vérifie la fraîcheur de l’état AFC.

## 3. Démarrer et vérifier

```sh
systemd-analyze --user verify "$HOME/.config/systemd/user/pointage-qo100.service"
systemctl --user daemon-reload
systemctl --user enable --now pointage-qo100.service
systemctl --user status pointage-qo100.service --no-pager
```

Pour que le service démarre au démarrage de la machine et reste actif après déconnexion, activer si nécessaire la persistance du gestionnaire de services de ce compte avec `loginctl enable-linger "$USER"`.

Ouvrir **http://192.168.1.50:8765/** en remplaçant l’adresse d’exemple par celle du serveur. Utiliser le même réseau ou activer le VPN correspondant. Dans Safari sur iPhone, choisir **Partager → Sur l’écran d’accueil**. Garder la page au premier plan pendant le réglage.

## 4. Chercher le maximum

1. Attendre « En direct », puis toucher **Fixer la référence** et activer le son.
2. Modifier légèrement l’azimut. Attendre la durée du lissage avant de lire l’écart. Si le niveau baisse, revenir au repère puis essayer dans l’autre sens.
3. Refaire le réglage en élévation. Pour finir, fixer une nouvelle référence, sélectionner **Échelle fine** (±0,50 dB) et le lissage de 7 secondes.
4. Vérifier le niveau après serrage. Le triangle orange mémorise le maximum lissé. Répéter la comparaison pour écarter un pic de bruit.

Le relais lit le spectre partagé d’OpenWebRX+. Une connexion de réception suffit pour tous les cadrans ouverts. Elle se ferme trois secondes après le départ du dernier client. Le calcul compare les puissances sur les deux balises CW et la BPSK au bruit local. Il limite la contribution de la balise la plus forte. La valeur affichée représente un rapport (signal + bruit) / bruit en dB. Les centièmes affichés aident à suivre une tendance. Le cadran ne mesure ni la puissance absolue en dBm ni l’angle de la parabole.

## Dépannage et retrait

- **Attente AFC**. Vérifier le verrouillage, l’heure des machines et le fichier `/static/plugins/receiver/qo100/state.json` sur OpenWebRX+.
- **Profil incompatible**. Contrôler le centre, le débit et la taille de FFT. Une place de réception doit être disponible sur OpenWebRX+.
- **Page inaccessible**. Contrôler l’adresse d’écoute, le pare-feu local et le journal avec `journalctl --user -u pointage-qo100 -n 30`.
- **Après modification du service**, exécuter `systemctl --user daemon-reload` puis `systemctl --user restart pointage-qo100`.
- **Pour arrêter le cadran et désactiver son démarrage**, exécuter `systemctl --user disable --now pointage-qo100`. L’AFC continue de fonctionner indépendamment.

73 de F4EGM

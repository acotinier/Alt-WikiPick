<div align="center">

# Alt-WikiPick

**Deux façons de jouer à [wiki-pick.com](https://wiki-pick.com), le jeu de cartes dont les cartes sont des articles Wikipédia : une appli Windows et une version web pensée pour le téléphone, à héberger chez soi.**

Collection, paquets, marché aux enchères en direct, échanges, guilde, messagerie, récompenses… dans une interface sombre, sobre et rapide.

<img src="docs/screenshots/web-collection.jpg" alt="Collection, version web sur téléphone" width="260"> &nbsp; <img src="docs/screenshots/web-reveal.jpg" alt="Ouverture d'un paquet" width="260"> &nbsp; <img src="docs/screenshots/web-season.jpg" alt="Season Pass" width="260">

</div>

> [!NOTE]
> Projet **non officiel**, sans lien avec wiki-pick.com. Le site n'a pas d'API publique : les deux versions reproduisent les appels que fait son propre site. Voir [Avertissements](#avertissements).

## Choisir sa version

| | **Version web** (mobile d'abord) | **Appli Windows** |
|---|---|---|
| Pour qui | téléphone, tablette, ordinateur ; plusieurs joueurs sur une instance | un joueur sur son PC |
| Installation | héberger une instance ([guide](docs/SELF-HOSTING.md)) puis ouvrir l'adresse ; installable comme une appli (PWA) | télécharger le zip, lancer `WikiPickDesktop.exe` |
| Connexion | pseudo et mot de passe, transmis une seule fois à wiki-pick.com par **ton** serveur | la vraie page de wiki-pick.com dans une fenêtre : le mot de passe ne passe jamais par l'appli |
| Menus | 6 pages sans sous-onglets (Paquets, Collection, Marché, Social, Récompenses, Profil) : en haut sur ordinateur, en bas sur téléphone | barre latérale regroupée en Jeu / Communauté / Toi |
| Arène (duels) | salon et Mini-Pack ; le rejeu des duels arrive | complète |

## Pourquoi ce projet ?

Alt-WikiPick existe à cause d'un **manque d'optimisation de la version de base** : avec une grosse collection, des centaines d'images et un flux d'enchères en direct, le site web peut devenir lent et gourmand en ressources. Ces alternatives visent une expérience plus fluide et plus légère, avec les mêmes fonctions.

Ce qui change concrètement :

- **Affichage immédiat** : la dernière collection connue est gardée en cache (sur le disque au bureau, dans le navigateur sur le web) et s'affiche dès l'ouverture, puis se met à jour en arrière-plan.
- **Défilement virtuel (web)** : seules les cartes visibles existent dans la page. Mesuré sur une collection de 3 904 cartes (la taille d'un vrai joueur), navigateur de bureau simulant un téléphone : **12 à 14 cartes dans la page et environ 1 500 éléments, contre 76 000 éléments quand toute la liste est dessinée** ; la mémoire JavaScript reste autour de 10 Mo et la première carte apparaît en 0,5 s (0,8 s avec un processeur ralenti 4 fois).
- **Léger à télécharger (web)** : environ **45 Ko de code et 95 Ko de polices** (compressés) au premier chargement ; chaque écran est un petit fichier (quelques Ko) téléchargé seulement quand on y va. Ensuite, le service worker garde le tout en cache.
- **Un seul flux temps réel**, filtré côté Python : seuls les événements qui te concernent arrivent à l'interface, les enchères ne sont suivies que sur l'écran Marché, et la version web coupe le flux quand l'onglet est caché. Plusieurs appareils d'un même joueur partagent une seule connexion vers wiki-pick.com.
- **Peu d'appels réseau** : un appel pour le profil, un pour la collection par actualisation, pas de sondage agressif ; les vignettes sont demandées à la taille utile.
- **Sans framework lourd** : la version web est compilée par Svelte (pas de bibliothèque d'exécution volumineuse) ; l'appli Windows est en HTML, CSS et JavaScript simples et démarre en environ une seconde.

> Ce sont des mesures de l'appli elle-même et des choix de conception, pas un banc d'essai contre le site : aucune comparaison chiffrée avec lui n'est publiée ici. Le site reste la référence du jeu ; ces clients s'appuient sur lui, sans rien lui retirer.

## Version web

<img src="docs/screenshots/web-desktop-packs.jpg" alt="Sur ordinateur : le paquet à gauche, les cartes ouvertes à droite" width="720">

<p>
<img src="docs/screenshots/web-rewards.jpg" alt="Récompenses et série de connexion" width="240"> &nbsp;
<img src="docs/screenshots/web-market.jpg" alt="Marché en direct et lots feuilletables" width="240">
</p>
<img src="docs/screenshots/web-desktop-progress.jpg" alt="Récompenses sur grand écran : Season Pass, série, événements, trophées" width="720">
<img src="docs/screenshots/web-desktop-social.jpg" alt="Social sur grand écran : messages, guilde, arène" width="720">

- **Un écran par sujet** : plus de sous-onglets ; sur ordinateur tout est visible d'un coup et seules les listes défilent.
- **Paquets en direct** : le paquet à gauche, les cartes à droite ; chaque paquet s'affiche dès que le site répond, même au milieu d'un lot. Paquets spéciaux et dorés ouverts un par un ; un tour de roue offert à l'ouverture est signalé.
- **Les nouveautés du jeu** : roue de Noël (avec un tour accordé par le site, jamais acheté), objectif commun, trophées et titres, albums, liste de souhaits, skins et style du profil.
- **Pas de doublon d'action** : un double clic ou un réseau qui hésite n'envoie pas deux fois la même écriture (clé d'idempotence).

- **Season Pass** : les cinquante niveaux, la récompense choisie en grand, un clic pour la récupérer ; ton niveau tourne autour de ta photo. **Nouveautés** : relire les mises à jour d'Alt-WikiPick. Sur la fiche d'une carte : combien d'exemplaires existent déjà dans le jeu.
- **Marché en liste** (vue compacte, en plus de la grille) ; **notifications lues** dès qu'on ouvre la cloche ; étiquettes, cartes masquées, tri par date d'obtention.
- **Mobile d'abord** : pages en bas à portée de pouce, feuilles modales qui montent du bas, champs qui ne déclenchent pas le zoom d'iOS, zones de sécurité (encoche, barre d'accueil) respectées. Sur grand écran, la navigation passe en haut.
- **Installable** (PWA) : ajoute-la à l'écran d'accueil ; l'interface s'ouvre instantanément, même avec un réseau lent.
- **Multi-utilisateurs** : chacun son compte du jeu, sur une instance que tu contrôles (`ALTWP_ALLOWED_USERS`, `ALTWP_MAX_USERS`).
- **Auto-hébergeable** : un conteneur Docker, HTTPS par un reverse proxy, données dans un seul dossier. Tout est expliqué dans [**docs/SELF-HOSTING.md**](docs/SELF-HOSTING.md).

```bash
git clone https://github.com/acotinier/Alt-WikiPick.git && cd Alt-WikiPick
cp .env.example .env     # définis au moins ALTWP_SECRET
docker compose up -d --build
```

### Essayer en local

```bash
# 1. La démo : interface seule, données fictives, sans compte (mot de passe : demo)
cd webapp && npm install && npm run dev:mock        # http://localhost:5173

# 2. Le vrai serveur, avec ton compte wiki-pick
pip install -r requirements-server.txt
(cd webapp && npm ci && npm run build)
ALTWP_COOKIE_SECURE=0 python -m server              # http://localhost:8000
```

`ALTWP_COOKIE_SECURE=0` ne sert qu'aux essais en local (HTTP) ; en production, garde HTTPS. Pour développer avec rechargement automatique, lance `python -m server` puis `npm run dev` dans `webapp/` (port 5173, relayé vers le serveur).

## Appli Windows

### Télécharger

1. Va dans [**Releases**](../../releases) et télécharge `Alt-WikiPick-windows.zip`.
2. Décompresse le dossier où tu veux (garde tout son contenu ensemble).
3. Lance `WikiPickDesktop.exe`.

Prérequis : Windows 10 ou 11 à jour (Microsoft Edge WebView2, déjà présent). Aucune installation, aucun droit administrateur.

Au premier lancement, Windows SmartScreen peut afficher « Windows a protégé votre ordinateur » : l'exécutable n'est pas signé. Clique sur *Informations complémentaires* puis *Exécuter quand même*. Tu peux aussi [le construire toi-même](#construire-lappli-windows) à partir du code.

### Ce que fait l'appli

| | |
|---|---|
| **Collection** | Toute ta collection, recherche, filtres (rareté, tag, doublons), tris, fiche de carte avec l'extrait Wikipédia et la provenance de tes exemplaires. |
| **Paquets** | Ouverture animée, carte par carte, ou **plusieurs paquets d'un coup** (résumé de toutes les cartes à la fin) ; journal de tes paquets et chance mesurée face aux probabilités annoncées. |
| **Marché** | Les enchères mises à jour en direct, en grille ou en liste. Miser, vendre, suivre tes mises, historique des achats et ventes, **cartes surveillées** avec alerte. |
| **Échanges** | Proposer, accepter, refuser, contre-proposer, entre amis. |
| **Voir les animations** | Un bouton dans l'onglet Paquets joue un tirage **fictif** pour chaque rareté (de la Commune à la Mythique, qui est une séquence de 7 secondes : charge, explosion, foudres, pluie d'or, carte géante, titre lettre par lettre) : aucun paquet consommé, collection intacte. |
| **Raretés officielles** | Les noms et les couleurs de l'appli officielle (l'Exceptionnelle est dorée, la Légendaire orange) et des cartes entièrement teintées de leur rareté. À l'ouverture d'un paquet, une carte **Épique ou mieux** déclenche une mise en scène d'autant plus spectaculaire que la rareté est haute. |
| **Collection avancée** | Étiquettes (créer, renommer, colorer, poser sur les cartes), cartes **masquées** de ta collection, tri par **date d'obtention** (quelle que soit la source : paquet, échange, achat, fusion), description courte sur les aperçus, images des cartes exclusives, masquer une exclusive de ton profil. |
| **Fusion** | 2 ou 3 cartes du même rang pour une carte du rang au-dessus. Fusion à la main, ou **lot automatique** (« fusionne 300 cartes communes ») : une fusion à la fois, double confirmation, bouton Arrêter. Règles et chances dans l'icône « ? ». |
| **Arène** | Combats à deux en direct, decks, Mini-Pack. |
| **Communauté** | Messagerie, amis (favoris, blocage), profils avec collection et vitrines, guilde (fil, tchat, membres, demandes). |
| **Récompenses** | Série de connexion sur 7 jours, quêtes du jour, quêtes de bienvenue, succès. |
| **Season Pass** | 50 niveaux, une récompense par niveau (paquets, Wikiki, dos, cadres, cartes exclusives, paquets légendaires…). Récupérer, mettre un dos ou un cadre gagné. Les récompenses réservées aux abonnés WIKI-PRO le restent : Alt-WikiPick ne les récupère pas à ta place. L'**XP au temps passé** fonctionne comme sur le site : le signal d'activité ne part que si tu as réellement touché l'écran, appli visible, au plus toutes les 5 minutes ; le jeu décide. |
| **Nouveautés** | Les notes de version d'Alt-WikiPick ; un lien vers celles du jeu. |
| **Et aussi** | Classement, statistiques, doublons recyclables et corbeille, recherche rapide `Ctrl+K`, raccourcis `1`–`9`, sons optionnels, export CSV. |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/reveal.jpg" alt="Ouverture d'un paquet"></td>
<td width="50%"><img src="docs/screenshots/card.jpg" alt="Fiche d'une carte"></td>
</tr>
<tr>
<td><img src="docs/screenshots/market.jpg" alt="Marché en direct"></td>
<td><img src="docs/screenshots/season.jpg" alt="Season Pass"></td>
</tr>
</table>

### Lancer depuis les sources

Prérequis : Windows, Python 3.10+ (commande `py`) et WebView2.

```bat
git clone https://github.com/acotinier/Alt-WikiPick.git
cd Alt-WikiPick
desktop\run.bat
```

`run.bat` crée un environnement virtuel au premier lancement, installe les dépendances (`requests`, `pywebview`) et démarre l'appli.

### Construire l'appli Windows

```bat
desktop\build.bat
```

Le script installe PyInstaller, construit le dossier `dist\WikiPickDesktop\` (mode `--onedir` : démarrage immédiat) puis le zip `dist\Alt-WikiPick-windows.zip`. Pour publier une release :

```bat
gh release create v0.3.0 dist\Alt-WikiPick-windows.zip --title "v0.3.0" --notes "…"
```

## Confidentialité et sécurité

- **Appli Windows** : ton mot de passe ne passe jamais par l'appli (vraie page de connexion de wiki-pick.com). Tout reste sur ton ordinateur, dans `%APPDATA%\WikiPickDesktop` ; « Se déconnecter » supprime la session et le cache. Aucun serveur intermédiaire, aucune télémétrie.
- **Version web** : le serveur envoie tes identifiants **une seule fois** à wiki-pick.com et ne les garde pas ; il conserve seulement les cookies de session, **chiffrés**, et te donne un cookie propre (`HttpOnly`, `SameSite=Lax`, `Secure`). Pendant la connexion, le mot de passe passe donc par le serveur : héberge-le toi-même ou n'utilise qu'une instance de confiance. Détails et protections dans [docs/SELF-HOSTING.md](docs/SELF-HOSTING.md).
- Les textes venus d'autres joueurs (noms de cartes, messages…) sont toujours affichés comme du **texte**, jamais comme du HTML ; les images n'acceptent que les hôtes Wikimedia ; les liens ne s'ouvrent que vers Wikipédia et wiki-pick.com ; l'adresse e-mail de ton compte n'est jamais transmise à l'interface.
- Le journal de diagnostic du flux temps réel ne contient que des **noms** d'événements, jamais de valeurs.

## Avertissements

- **Presque aucune automatisation.** Un clic = une action, une à la fois, avec confirmation quand elle engage des pièces ou des cartes. Pas de mise automatique, pas d'ouverture de paquets en boucle, rien qui joue à ta place. **Deux exceptions, que tu lances toi-même** : le *lot de fusions* (double confirmation, une fusion à la fois avec 0,2 s de pause, jusqu'au nombre de cartes choisi, bouton Arrêter) et l'*ouverture de plusieurs paquets d'un coup* (nombre choisi par toi ; appli Windows : 20 au plus ; version web : jusqu'à tout ce que tu as en réserve, 1 000 au plus, avec une seconde confirmation au-delà de 20, jamais les paquets spéciaux). Les deux s'arrêtent à la moindre erreur sans réessayer ; l'ouverture de paquets s'arrête aussi dès que le site demande sa vérification. Une fusion ratée détruit ses cartes : lis l'icône « ? » avant de lancer un gros lot. Ni l'appli ni le serveur ne répondent **jamais** à la vérification « es-tu un robot ? » du site : elle te pose la question et transmet ton clic.
- Volontairement absents : l'administration, les paiements, les fonctions réservées aux abonnés WIKI-PRO si tu ne l'es pas.
- **Le jeu n'a pas de conditions d'utilisation publiées.** Un client tiers est utilisé à tes risques ; si tu l'utilises, l'héberges pour d'autres ou le diffuses, prévenir le développeur du jeu est une bonne idée.
- **État du projet** : le décodage de la collection et des paquets, et la question de vérification de la connexion web, ont été confrontés à de vraies réponses du site ; tout le reste (marché, enchères, échanges, arène, messagerie, guilde, récompenses, connexion par identifiants, et depuis la 0.6 : roue, objectif commun, trophées, albums, souhaits, skins, paquets spéciaux) suit les formats lus dans le JS public du site et n'a pas été entièrement observé en conditions réelles. L'image Docker n'a pas encore été construite par l'auteur. Si un écran est vide ou décalé, ouvre une [issue](../../issues).

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests                       # noyau, appli Windows et serveur web (199 tests, rapides, sans réseau)
playwright install chromium
python tests/ui_smoke.py           # interface de l'appli Windows, dans Chromium
(cd webapp && npm install) && python tests/web_smoke.py    # interface web de bout en bout
```

- `pytest` : décodage des formats du site, client HTTP, validation de chaque écriture, flux temps réel, et pour le serveur : connexion, sessions chiffrées, liste blanche des appels, limites de débit, événements partagés entre appareils, isolation des joueurs.
- `ui_smoke.py` et `web_smoke.py` : pilotent toute l'interface dans Chromium avec un faux serveur, vérifient les parcours (paquets avec vérification, enchères, échanges, guilde, récompenses…), l'absence d'injection HTML, la mise en page (aucun débordement à 320 et 390 px pour le web, 900 px pour le bureau) et le poids de la page pour une très grosse collection.

> Ne lance jamais `Api()` (bureau) dans un script sans rediriger `APPDATA` vers un dossier temporaire : `logout()` supprimerait ta vraie session.

## Architecture

```
wikipick/               Le noyau, partagé par le bureau et le web
  service.py            Toute la logique du jeu pour UN joueur : lectures, écritures validées, fichiers locaux
  client.py             Client HTTP (requests) vers wiki-pick.com : session, cookies, tous les appels
  events.py             Roue, objectif commun, trophées, style, souhaits, albums (lecture et écritures revérifiées)
  parse.py, social.py   Décodage des réponses du site (collection compacte, enchères, guilde, quêtes…) sur liste blanche
  live.py, stream.py    Flux temps réel : une seule connexion, champs filtrés, file d'événements
  store.py, export.py   Fichiers JSON locaux (écriture atomique), export CSV sûr
desktop/                L'appli Windows : app.py (fenêtre pywebview), web/ (interface sans build), build.bat, run.bat
server/                 Le serveur web (FastAPI) : connexion, sessions chiffrées, appels sur liste blanche, événements
webapp/                 L'interface web (Svelte 5 + Vite) : src/routes (une page = un fichier), src/parts (panneaux et fenêtres), src/ui, src/lib
docs/                   API.md (les endpoints du site et leur fiabilité), SELF-HOSTING.md, captures d'écran
tests/                  Tests unitaires, serveur, et rendu des deux interfaces
```

Le principe : **une seule logique, deux interfaces**. `wikipick.service.Service` contient tout ce qu'un joueur peut faire ; le bureau l'expose à sa fenêtre (pywebview), le serveur web l'expose à chaque navigateur derrière une liste blanche de méthodes (`server/rpc.py`). Quand le site change de format, on corrige à un seul endroit. Toutes les méthodes renvoient un dictionnaire `{ok, error?, …}` : aucune exception ne traverse vers l'interface. Tout ce qui part vers le site passe par une validation stricte et par `Service._write` (une écriture à la fois, journal local, jamais rejouée).

Les formats de données du site ne sont pas documentés : [`docs/API.md`](docs/API.md) recense ce qui est vérifié, ce qui est lu dans le JS du site et ce qui reste inconnu. Pour chaque nouvel endpoint, commence par lire le JS public du site, écris le test de décodage avec une réponse réaliste (données anonymisées), puis l'écran.

## Crédits

- Interface : polices **Newsreader** et **Instrument Sans** ([SIL OFL 1.1](desktop/web/fonts/OFL.txt)), embarquées pour fonctionner hors ligne (la version web en sert des extraits allégés).
- Images des cartes : [Wikimedia Commons](https://commons.wikimedia.org), chargées depuis les serveurs de Wikimedia ; textes issus de [Wikipédia](https://fr.wikipedia.org) (CC BY-SA).
- Captures d'écran : données de démonstration, sans rapport avec un compte réel.

## Licence

[MIT](LICENSE) © 2026 acotinier

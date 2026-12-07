"""Les notes de version d'Alt-WikiPick, affichées dans l'onglet « Nouveautés » des deux interfaces.

Une entrée par version, la plus récente en premier. Les notes du site lui-même sont sur https://wiki-pick.com/nouveautes
(page statique, sans API : l'interface y renvoie par un lien plutôt que de la recopier)."""

SITE_NEWS_URL = "https://wiki-pick.com/nouveautes"

# kind : new (nouveau) | better (amélioré) | fix (corrigé)
CHANGELOG = [
    {"version": "0.6.2", "date": "2026-12-07", "title": "Le Season Pass revient", "items": [
        ("fix", "Le Season Pass affichait « Le site a été mis à jour » et ne s'ouvrait plus."),
        ("new", "Ligne gratuite, niveaux bonus, récompense sans fin et nouvelles récompenses (roue, paquets spéciaux)."),
    ]},
    {"version": "0.6.1", "date": "2026-12-07", "title": "Fini les « Trop de requêtes »", "items": [
        ("fix", "Web : quand le Season Pass ne répondait pas, il était redemandé en boucle et bloquait tout le reste avec « Trop de requêtes »."),
        ("fix", "Web : le suivi d'un lot de paquets ne compte plus dans le quota d'appels."),
    ]},
    {"version": "0.6.0", "date": "2026-12-07", "title": "Version web entièrement refaite", "items": [
        ("better", "Web : nouveau design en six pages sans sous-onglets. Sur ordinateur, tout est sur le même écran et seules les listes défilent."),
        ("new", "Web : le paquet d'un côté, les cartes de l'autre ; chaque paquet s'affiche dès que le site répond, et un lot peut dépasser 20 paquets (seconde confirmation)."),
        ("new", "Web : paquets spéciaux et paquets dorés, et le tour de roue offert à l'ouverture est signalé."),
        ("new", "Web : roue de Noël, objectif commun, trophées et titres, albums, liste de souhaits, skins et style du profil."),
        ("new", "Web : les cartes d'un lot aux enchères se feuillettent, avec un aperçu au survol."),
        ("fix", "Web : un double clic ou un réseau qui hésite n'envoie plus deux fois la même action."),
    ]},
    {"version": "0.5.2", "date": "2026-10-14", "title": "Des animations démesurées", "items": [
        ("new", "Mythique : l'écran s'assombrit, l'énergie converge et gronde, puis explose (éclair blanc, six ondes, deux couches de rayons, huit foudres, près de cent étincelles), une pluie d'or tombe, la carte arrive géante en tournant et le titre s'écrit lettre par lettre. L'écran tremble et le téléphone vibre."),
        ("better", "Légendaire : charge, explosion, rayons, foudres et carte géante. Exceptionnelle : trois ondes et un titre lettre par lettre. Les appareils modestes jouent la même scène avec moitié moins de particules."),
    ]},
    {"version": "0.5.1", "date": "2026-10-14", "title": "Voir les animations de chaque rareté", "items": [
        ("new", "Un bouton « Voir les animations » dans l'onglet Paquets : un tirage fictif pour voir la mise en scène de chaque rareté, de la Commune à la Mythique. Aucun paquet n'est consommé et ta collection ne bouge pas."),
    ]},
    {"version": "0.5.0", "date": "2026-10-14", "title": "Raretés officielles, sélection multiple et cartes qui s'illuminent", "items": [
        ("fix", "Les raretés portent les noms de l'appli officielle (Mythique, Légendaire, Exceptionnelle, Épique, Rare, Inhabituelle, Commune) et leurs couleurs : l'Exceptionnelle est dorée, la Légendaire orange."),
        ("new", "Les cartes sont entièrement teintées de leur rareté (fond, cadre, bandeau du nom, pied), comme sur l'appli officielle."),
        ("new", "Les notifications sont cliquables : une surenchère ouvre l'enchère, une récompense ouvre les récompenses, un paquet offert ouvre les paquets, un message ouvre la conversation."),
        ("new", "Sélection multiple dans la collection : étiqueter, verrouiller, déverrouiller ou masquer plusieurs cartes d'un coup."),
        ("new", "Masquer d'un coup toutes les cartes exclusives de la collection."),
        ("new", "À l'ouverture d'un paquet, une carte Épique ou mieux déclenche une mise en scène : plus la rareté est haute, plus elle est spectaculaire."),
    ]},
    {"version": "0.4.0", "date": "2026-10-13", "title": "Season Pass, niveaux et nouveau design", "items": [
        ("new", "Season Pass : les cinquante niveaux, la récompense choisie en grand, récupérer une récompense, mettre un dos ou un cadre gagné."),
        ("new", "Ton niveau s'affiche autour de ta photo, avec l'anneau de progression."),
        ("new", "XP au temps passé, comme sur le site : le signal ne part que si tu joues vraiment (un geste, au plus toutes les 5 minutes)."),
        ("new", "Sur la fiche d'une carte : combien d'exemplaires existent déjà dans le jeu, chez combien de joueurs."),
        ("new", "Un onglet Nouveautés pour relire les mises à jour d'Alt-WikiPick."),
        ("new", "Nouvelle identité visuelle : cabinet de curiosités, laiton et velours, cartes montées sous passe-partout."),
        ("fix", "Les paquets de 20 cartes (dorés, légendaires) s'affichent en grille lisible, y compris sur téléphone."),
        ("fix", "Ouvrir plusieurs paquets d'un coup : boutons refaits pour le téléphone, et le nombre démarre au maximum disponible."),
    ]},
    {"version": "0.3.0", "date": "2026-10-08", "title": "Fusion, étiquettes et paquets groupés", "items": [
        ("new", "Fusion de cartes, à la main ou en lot automatique."),
        ("new", "Étiquettes, cartes masquées, tri par date d'obtention, ouverture de plusieurs paquets d'un coup."),
        ("new", "Marché en vue liste, images des cartes exclusives, description courte sur les aperçus."),
        ("better", "Les notifications sont lues dès qu'on ouvre la cloche."),
    ]},
    {"version": "0.2.0", "date": "2026-09-30", "title": "Version web et communauté", "items": [
        ("new", "Version web mobile d'abord, à héberger chez soi (multi-utilisateurs)."),
        ("new", "Messagerie, amis, guilde, profil, récompenses, quêtes et série de connexion."),
        ("new", "La vérification « es-tu un robot ? » du site est posée au joueur à l'ouverture d'un paquet."),
    ]},
    {"version": "0.1.0", "date": "2026-09-30", "title": "Première version", "items": [
        ("new", "Appli Windows : collection, paquets, marché en direct, échanges, arène, classement."),
    ]},
]


def news():
    return {"site_url": SITE_NEWS_URL, "versions": [
        {"version": v["version"], "date": v["date"], "title": v["title"], "items": [{"kind": k, "text": t} for k, t in v["items"]]} for v in CHANGELOG]}

"""Test de bout en bout de la version web : la démo (faux serveur en mémoire, webapp/src/lib/mock.js) servie localement et pilotée dans Chromium.
Usage : pip install playwright && playwright install chromium && python tests/web_smoke.py   (après `npm install` dans webapp/)
Vérifie les parcours, les doubles confirmations, la mise en page (aucun débordement à 320 et 390 px, aucune page qui défile sur
grand écran) et l'absence d'injection HTML."""
import functools
import http.server
import re
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "webapp"
out = Path(tempfile.mkdtemp(prefix="altwp_web_"))
print("screenshots ->", out)

subprocess.run(["node", "node_modules/vite/bin/vite.js", "build", "--mode", "mock", "--outDir", "dist-mock"], cwd=WEB, check=True, capture_output=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(WEB / "dist-mock")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/"

ROUTES = ["packs", "collection", "market", "social", "social/Camille", "progress", "me", "me/news", "player/Camille"]
NO_OVERFLOW = "document.documentElement.scrollWidth <= innerWidth"
JOCONDE = "[...document.querySelectorAll('.g .card .name')].filter((n) => n.innerText.trim() === 'La Joconde').length"
SCROLLS = "(() => { const d = document.documentElement, m = document.querySelector('main.page'); return [d.scrollWidth - innerWidth, d.scrollHeight - innerHeight, m.scrollHeight - m.clientHeight]; })()"


def calls_all(pg):
    return pg.evaluate("window.__calls || []")


def calls(pg, name):
    return [c for c in calls_all(pg) if c[0] == name]


def reset(pg):
    pg.evaluate("window.__calls = []")


def flat(text):
    """Les espaces insécables des nombres redeviennent des espaces."""
    return re.sub(r"\s", " ", text)


def go(pg, route, wait):
    pg.evaluate("location.hash = '#/%s'" % route)
    pg.wait_for_selector(wait)


def refresh(pg, ms=900):
    """« Actualiser depuis le site » : relit le profil et la collection après qu'un test a changé le faux serveur."""
    pg.click(".acc"); pg.locator("[role=dialog] button", has_text="Actualiser").click(); pg.wait_for_timeout(ms)


def escape(pg):
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)


def option(pg, label, on):
    """Une case des « Filtres et tri » (téléphone)."""
    pg.click("button.filt"); box = pg.locator("[role=dialog] label.check", has_text=label).locator("input")
    box.check() if on else box.uncheck()
    pg.click("[role=dialog] .btn.primary"); pg.wait_for_timeout(300)


with sync_playwright() as p:
    b = p.chromium.launch()

    def page(w=390, h=844, logged=True, extra=""):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 600 else 1, is_mobile=w < 600, has_touch=w < 600)
        ctx.add_init_script("localStorage.setItem('mock-logged','%s'); localStorage.setItem('mock-quiet','1'); window.__actEvery = 250; %s" % ("1" if logged else "0", extra))
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
        pg.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        pg.goto(URL)
        return pg, errs

    # ---- un appel en échec n'est jamais relancé en boucle (le Season Pass en panne l'était : « trop de requêtes »)
    pg, errs = page(extra="window.__fail = ['season_get', 'packs_job', 'fusion_job'];")
    pg.wait_for_selector(".top"); pg.wait_for_timeout(2500)
    for name in ("season_get", "packs_job", "fusion_job"):
        assert len(calls(pg, name)) == 1, (name, len(calls(pg, name)))
    pg.context.close()

    # ---- connexion : identifiants via le serveur, puis la question du site, clic du joueur
    pg, errs = page(logged=False)
    pg.wait_for_selector("input[autocomplete=username]")
    assert pg.is_disabled("button.primary"), "rien à envoyer sans identifiants"
    pg.fill("input[autocomplete=username]", "alex"); pg.fill("input[type=password]", "mauvais"); pg.click("button.primary")
    pg.wait_for_selector(".defi"); pg.click(".c >> nth=1")
    pg.wait_for_selector(".err"); assert "incorrects" in pg.inner_text(".err") and pg.is_visible("input[type=password]")
    pg.fill("input[type=password]", "demo"); pg.click("button.primary"); pg.wait_for_selector(".defi")
    assert pg.locator(".c svg").count() == 6 and "Clique sur la goutte" in pg.inner_text(".defi")
    pg.screenshot(path=str(out / "login-challenge.png"))
    pg.click(".c >> nth=1"); pg.wait_for_selector(".nav")
    assert pg.locator(".nav button").count() == 6 and pg.locator(".nav").bounding_box()["y"] > 700, "téléphone : les six pages en bas"
    assert pg.evaluate(NO_OVERFLOW), "pas de débordement horizontal"

    # ---- collection : défilement virtuel, recherche, raretés, fiche
    go(pg, "collection", ".g .card"); pg.wait_for_timeout(400)
    assert 6 <= pg.locator(".g .card").count() < 40, "défilement virtuel : seules les cartes proches de l'écran existent"
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(500)
    last = pg.locator(".g .card").last.bounding_box()
    assert pg.locator(".g .card").count() < 40 and last and 0 <= last["y"] < 844, "au bas de la liste, les dernières cartes sont bien là"
    pg.evaluate("window.scrollTo(0, 0)")
    pg.fill("input[type=search]", "joconde"); pg.wait_for_timeout(500)
    assert 0 < pg.locator(".g .card").count() < 10 and "Joconde" in pg.inner_text(".g")
    pg.fill("input[type=search]", ""); pg.wait_for_timeout(400)
    pg.locator(".rar .chip").first.click(); pg.wait_for_timeout(200)
    assert 0 < pg.locator(".g .card").count() < 96 and "Légendaire" in pg.locator(".chip.on").inner_text()
    pg.locator(".rar .chip").first.click()
    pg.locator(".g .card", has_text="La Joconde").first.click(); pg.wait_for_selector("[role=dialog] .extract")
    sheet = pg.inner_text("[role=dialog]")
    assert "Tes exemplaires" in sheet and "Achetée 250 Wikiki aux enchères à Bob" in sheet and "Lire la suite" in sheet and "Chez tes amis : Camille, Inès" in sheet
    pg.screenshot(path=str(out / "card-sheet.png"))
    # recycler : une belle carte demande une confirmation, rien ne part au premier toucher
    rec = pg.locator("[role=dialog] button", has_text="Recycler"); assert rec.count() == 1
    rec.click(); pg.wait_for_timeout(100)
    assert not calls(pg, "recycle"), "première pression : rien ne part"
    pg.locator("[role=dialog] button.armed").click(); pg.wait_for_timeout(400)
    assert len(calls(pg, "recycle")) == 1 and "Carte recyclée" in pg.inner_text(".toasts")
    escape(pg); assert not pg.is_visible("[role=dialog]"), "Échap ferme la fiche"

    # ---- aperçu : la description courte ; tri par date d'obtention ; étiquettes ; cartes masquées
    assert pg.locator(".g .card .short").count() > 0, "l'aperçu d'une carte montre sa description courte"
    pg.click("button.filt"); pg.select_option("[role=dialog] select.sort", "recent"); pg.click("[role=dialog] .btn.primary"); pg.wait_for_timeout(400)
    assert calls(pg, "prefs_set")[-1][1:] == ["collection_sort", "recent"]
    pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300)
    first = pg.locator(".g .card .name").first.inner_text()
    newest = pg.evaluate("window.__mock.cards.reduce((a, b) => (Math.max(...b.ids) > Math.max(...a.ids) ? b : a)).name")
    assert first == newest, "le tri par date d'obtention met en tête le dernier exemplaire reçu : " + first + " / " + newest
    pg.click("button.filt"); pg.select_option("[role=dialog] select.sort", "rarity"); pg.click("[role=dialog] .btn.primary"); pg.wait_for_timeout(300)
    pg.fill("input[type=search]", "joconde"); pg.wait_for_timeout(500)
    pg.get_by_role("button", name="La Joconde", exact=True).first.click(); pg.wait_for_selector("[role=dialog] .extract")
    reset(pg)
    pg.locator("[role=dialog] .tgc", has_text="À échanger").click(); pg.wait_for_timeout(300)
    assert calls(pg, "card_tags_set")[-1][2] in ([7, 8], [8]), calls(pg, "card_tags_set")
    pg.locator("[role=dialog] button:has-text('Masquer de ma collection')").click(); pg.wait_for_timeout(300)
    assert calls(pg, "hidden_set")[-1][2] is True
    escape(pg)
    assert pg.evaluate(JOCONDE) == 0, "une carte masquée quitte la collection"
    pg.click("button.filt"); pg.click("text=Gérer mes étiquettes"); pg.wait_for_selector("input[aria-label^='Nom de la nouvelle']")
    pg.fill("input[aria-label^='Nom de la nouvelle']", "Mes <b>favoris</b>"); pg.click("text=Créer l'étiquette"); pg.wait_for_timeout(400)
    assert calls(pg, "tag_save")[-1][1:3] == [None, "Mes <b>favoris</b>"] and pg.locator("b:has-text('favoris')").count() == 0, "le nom d'une étiquette reste du texte"
    escape(pg)
    option(pg, "masquées", True)
    assert pg.locator(".g .card").count() == 1 and pg.evaluate(JOCONDE) == 1, "le filtre n'affiche que les cartes masquées"
    pg.locator(".g .card").first.click(); pg.wait_for_selector("[role=dialog] .extract")
    pg.locator("[role=dialog] button:has-text('Réafficher dans ma collection')").click(); pg.wait_for_timeout(300)
    escape(pg)
    option(pg, "masquées", False)
    assert pg.evaluate(JOCONDE) == 1, "réaffichée, la carte revient"
    pg.fill("input[type=search]", ""); pg.wait_for_timeout(300)

    # ---- raretés : noms et couleurs de l'appli officielle, cartes teintées de leur rareté
    names = pg.evaluate("[...document.querySelectorAll('.rar .chip')].map((c) => c.firstChild.textContent.trim())")
    assert set(names) <= {"Mythique", "Légendaire", "Exceptionnelle", "Épique", "Rare", "Inhabituelle", "Commune"} and "Exceptionnelle" in names, names
    col = lambda r: pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--r-%s').trim()" % r)
    assert (col("UR"), col("L"), col("PC"), col("SR"), col("R")) == ("#f6c945", "#e2852f", "#40bd8f", "#9b5de5", "#4aa7e6"), "couleurs officielles"
    ur = pg.locator(".g .card[data-r='UR']").first
    assert "gradient" in ur.evaluate("(e) => getComputedStyle(e).backgroundImage") and ur.locator(".rar").inner_text().strip() == "Exceptionnelle", "la carte est de la couleur de sa rareté"

    # ---- sélection multiple : étiqueter, verrouiller, coller dans un album, masquer en masse
    reset(pg)
    pg.click(".selb"); pg.wait_for_selector(".selbar")
    for i in range(3):
        pg.locator(".g .card").nth(i).click()
    pg.wait_for_timeout(200)
    assert "cartes sélectionnées" in pg.inner_text(".selbar") and pg.locator(".selbar b").inner_text() == "3" and pg.locator(".g .card.picked").count() == 3
    pg.click(".selbar >> text=Étiqueter"); pg.wait_for_selector("[role=dialog] .tg")
    pg.locator("[role=dialog] .tg").first.click(); pg.wait_for_timeout(400)
    t = calls(pg, "cards_tag")[-1]; assert len(t[1]) == 3 and t[3] is True, "l'étiquette est posée sur les trois cartes"
    escape(pg)
    pg.locator(".selbar .btn", has_text="Verrouiller").first.click(); pg.wait_for_timeout(150)
    assert not calls(pg, "cards_lock"), "verrouiller en masse demande une confirmation"
    pg.locator(".selbar .btn.armed").click(); pg.wait_for_timeout(500)
    lk = calls(pg, "cards_lock")[-1]; assert lk[2] is True and 0 < len(lk[1]) <= 500
    pg.click(".toalbum"); pg.wait_for_selector("[role=dialog] .fillb"); pg.locator("[role=dialog] .fillb").first.click(); pg.wait_for_timeout(500)
    assert calls(pg, "album_fill")[-1][1] == 1 and len(calls(pg, "album_fill")[-1][2]) == 3, "un exemplaire de chaque carte choisie"
    for i in range(3):
        pg.locator(".g .card").nth(i).click()
    pg.locator(".selbar .btn", has_text="Masquer").click(); pg.wait_for_timeout(500)
    hs = calls(pg, "hidden_set")[-1]; assert len(hs[1]) == 3 and hs[2] is True and pg.locator(".g .card.picked").count() == 0
    pg.click(".selb"); pg.wait_for_timeout(300)
    assert not pg.is_visible(".selbar")
    option(pg, "masquées", True)
    assert pg.locator(".g .card").count() == 3
    pg.click(".selb"); pg.click(".selbar >> text=Toute la liste"); pg.locator(".selbar .btn", has_text="Réafficher").click(); pg.wait_for_timeout(500)
    assert calls(pg, "hidden_set")[-1][2] is False and pg.locator(".g .card").count() == 0
    pg.click(".selb")
    option(pg, "masquées", False)
    assert pg.locator(".g .card").count() > 5

    # ---- masquer d'un coup toutes les cartes exclusives
    pg.evaluate("window.__mock.cards.slice(0, 3).forEach((c) => { c.rarity = 'EXC'; })"); refresh(pg)
    assert pg.locator(".g .card[data-r='EXC']").count() >= 1
    option(pg, "exclusives", True)
    assert calls(pg, "prefs_set")[-1][1:] == ["hide_exclusive", True] and pg.locator(".g .card[data-r='EXC']").count() == 0
    option(pg, "exclusives", False)
    assert pg.locator(".g .card[data-r='EXC']").count() >= 1

    # ---- aucune injection HTML : un nom de carte reste du texte
    pg.evaluate("window.__mock.cards[1].name = '<img src=x onerror=\"window.__pwn=1\">Piégée'"); refresh(pg)
    assert "<img src=x" in pg.inner_text(".g") and pg.evaluate("window.__pwn") is None and pg.locator(".g img[src=x]").count() == 0

    # ---- carte exclusive : « masquer de mon profil » (côté site), distinct du masquage local
    ex, orig = pg.evaluate("(() => { const c = window.__mock.cards[2]; const o = c.rarity; c.rarity = 'EXC'; return [c.name, o]; })()"); refresh(pg)
    pg.get_by_role("button", name=ex, exact=True).first.click(); pg.wait_for_selector("[role=dialog] .extract")
    pg.locator("[role=dialog] button:has-text('Masquer de mon profil')").click(); pg.wait_for_timeout(300)
    assert calls(pg, "exclusive_hide")[-1][2] is True and pg.locator("[role=dialog] button:has-text('Démasquer de mon profil')").count() == 1
    escape(pg)
    pg.evaluate("window.__mock.cards[2].rarity = %r" % orig); refresh(pg)

    # ---- fiche : population ; skins et ornements lus seulement sur demande
    reset(pg)
    pg.get_by_role("button", name="Tour Eiffel", exact=True).first.click(); pg.wait_for_selector("[role=dialog] .extract")
    txt = flat(pg.inner_text("[role=dialog]"))
    assert "1 284 exemplaires" in txt and "chez 311 joueurs" in txt, "combien d'exemplaires existent dans le jeu"
    assert not calls(pg, "style_get"), "ouvrir une fiche ne lit pas les skins"
    pg.click("[role=dialog] .looksb"); pg.wait_for_selector("[role=dialog] .looks .row button")
    pg.locator("[role=dialog] .looks .row button").first.click(); pg.wait_for_selector("[role=dialog] .looks .btn.primary")
    assert calls(pg, "skin_set")[-1][1:3] == ["skin", "givre"] and calls(pg, "skin_set")[-1][3] > 0
    escape(pg)

    # ---- liste de souhaits ; une fiche ouverte par-dessus : Échap ne ferme qu'elle
    pg.click("button.filt"); pg.click("[role=dialog] .wishb"); pg.wait_for_selector("[role=dialog] .w")
    assert pg.locator("[role=dialog] .w").count() == 2
    pg.locator("[role=dialog] .w .card").first.click(); pg.wait_for_selector("[role=dialog] .extract"); escape(pg)
    assert pg.locator("[role=dialog] .w").count() == 2 and not pg.locator("[role=dialog] .extract").count(), "Échap ne ferme que la fiche"
    reset(pg)
    pg.locator("[role=dialog] .w .btn").first.click(); pg.wait_for_timeout(150); assert not calls(pg, "wish_set")
    pg.locator("[role=dialog] .w .btn.armed").click(); pg.wait_for_timeout(400)
    assert calls(pg, "wish_set")[-1][2] is False and pg.locator("[role=dialog] .w").count() == 1
    escape(pg)

    # ---- fusion (dans « Atelier » sur téléphone) : double confirmation, suivi, arrêt
    pg.click(".fuseb"); pg.wait_for_selector("[role=dialog] .ranks")
    atelier = "[role=dialog][aria-label=Atelier]"
    assert pg.locator(atelier + " .ranks .chip").count() == 5 and "Commune" in pg.inner_text(atelier + " h3")
    assert "%" not in pg.inner_text(atelier), "les pourcentages sont dans l'aide « ? », pas sur l'écran"
    pg.click("[aria-label^='Règles']"); pg.wait_for_selector("[role=dialog] table")
    aide = pg.inner_text("[role=dialog][aria-label^='Comment']")
    assert "100 %" in aide and "perdues" in aide
    escape(pg); assert pg.is_visible(atelier), "Échap ferme l'aide, pas l'atelier"
    pg.fill(atelier + " input[type=number]", "9"); pg.wait_for_timeout(100)
    assert "3 fusions" in pg.inner_text(atelier + " .sum")
    reset(pg)
    pg.click("text=Lancer la fusion automatique"); pg.wait_for_timeout(200)
    assert not calls(pg, "fusion_start"), "premier clic : rien ne part"
    assert "Confirmer" in pg.inner_text(atelier + " .btn.primary.armed")
    pg.click(atelier + " .btn.primary.armed"); pg.wait_for_selector(atelier + " .tally", timeout=4000)
    assert calls(pg, "fusion_start")[-1][1:] == ["C", 9, 3, True]
    pg.wait_for_selector(atelier + " .done", timeout=15000)
    assert "Objectif atteint" in pg.inner_text(atelier) and "3 sur 3 fusions" in pg.inner_text(atelier)
    pg.click(atelier + " .done"); pg.wait_for_selector(atelier + " .sum")
    pg.fill(atelier + " input[type=number]", "45"); pg.click("text=Lancer la fusion automatique"); pg.click(atelier + " .btn.primary.armed")
    pg.wait_for_selector(atelier + " .stop"); pg.click(atelier + " .stop"); pg.wait_for_selector(atelier + " .done", timeout=8000)
    assert "Arrêté." in pg.inner_text(atelier) and calls(pg, "fusion_stop")
    pg.click(atelier + " .done"); escape(pg)

    # ---- notifications : cliquables, et lues à l'ouverture de la cloche (sans bouton à presser)
    reset(pg)
    pg.click(".bell"); pg.wait_for_selector("[role=dialog] .n.link"); pg.wait_for_timeout(400)
    assert calls(pg, "read_notifications"), "ouvrir la cloche suffit pour tout marquer comme lu"
    assert pg.locator("[role=dialog] .n.unread").count() > 0, "elles restent surlignées tant que le panneau est ouvert"
    assert pg.locator("[role=dialog] button:has-text('Tout marquer comme lu')").count() == 0
    assert pg.locator("[role=dialog] .n.link").count() == 2 and pg.locator("[role=dialog] .n:not(.link)").count() == 1, "seules celles qui mènent quelque part sont cliquables"
    pg.locator("[role=dialog] .n.link", has_text="surenchéri").click(); pg.wait_for_selector("[role=dialog] .price"); pg.wait_for_timeout(300)
    assert calls(pg, "auction_get")[-1][1] == 31 and "Se termine dans" in pg.inner_text("[role=dialog]"), "la surenchère ouvre l'enchère"
    escape(pg)
    assert pg.locator(".bell .badge").count() == 0, "le compteur de la cloche tombe à zéro"
    pg.click(".bell"); pg.wait_for_selector("[role=dialog] .n.link"); pg.locator("[role=dialog] .n.link", has_text="remportée").click(); pg.wait_for_timeout(500)
    assert pg.evaluate("location.hash") == "#/progress", "la notification de récompense mène aux récompenses"

    # ---- paquets : la vérification du site est posée au joueur, jamais devinée
    pg.evaluate("window.__mock.packs = 3"); refresh(pg, 600)
    go(pg, "packs", ".openb")
    assert "3 paquets en réserve" in pg.inner_text(".reserve") and "Ouvrir 3 paquets" in pg.inner_text(".openb"), "le nombre démarre au maximum"
    pg.fill(".stepper input", "1"); pg.wait_for_timeout(100)
    pg.evaluate("window.__mock.defi = true"); reset(pg)
    pg.click(".openb"); pg.wait_for_selector("[role=dialog] .defi")
    assert all(c[1:] == [1] for c in calls(pg, "packs_start")), "sans réponse du joueur, aucune preuve n'est envoyée"
    pg.click("[role=dialog] .c >> nth=0"); pg.wait_for_timeout(900)  # mauvaise réponse : le faux serveur refuse
    assert [c for c in calls(pg, "packs_start") if len(c) == 4 and c[3] == 0] and "Mauvaise réponse" in pg.inner_text(".toasts")
    assert not pg.locator(".pack:not(.old)").count()
    pg.fill(".stepper input", "1"); reset(pg)
    pg.click(".openb"); pg.wait_for_selector("[role=dialog] .defi"); pg.click("[role=dialog] .c >> nth=1")
    pg.wait_for_selector(".pack:not(.old) .card", timeout=8000); pg.wait_for_timeout(900)
    assert calls(pg, "packs_start")[-1][1:] == [1, "mockchallenge1", 1] and pg.locator(".pack:not(.old) .card").count() == 5
    assert "1 paquet, 5 cartes" in flat(pg.inner_text(".summary")) and len(calls(pg, "pack_seen")) == 1
    assert pg.evaluate(NO_OVERFLOW)
    pg.screenshot(path=str(out / "packs.png"), full_page=True)

    # ---- plus de 20 paquets : rien ne part avant le second clic ; chaque paquet se pose dès qu'il arrive
    pg.click(".clear"); pg.evaluate("window.__mock.packs = 25"); refresh(pg, 700); reset(pg)
    assert "Ouvrir 25 paquets" in pg.inner_text(".openb")
    pg.click(".openb"); pg.wait_for_timeout(200)
    assert not calls(pg, "packs_start") and "Confirmer : ouvrir 25 paquets" in pg.inner_text(".openb")
    pg.click(".openb"); pg.wait_for_selector(".stop")
    pg.wait_for_function("document.querySelectorAll('.pack:not(.old)').length >= 2", timeout=6000)
    first = pg.locator(".pack:not(.old) .card").first.bounding_box()
    assert pg.is_visible(".halt") and first and 0 <= first["y"] < 844, "sur téléphone, on voit les cartes arriver et on peut arrêter"
    assert pg.locator(".stop").count() == 1, "les cartes s'affichent pendant que le lot continue"
    pg.wait_for_selector(".stop", state="detached", timeout=40000)
    assert calls(pg, "packs_start")[-1][1:] == [25] and "25 paquets, 125 cartes" in flat(pg.inner_text(".summary"))
    # le site redemande sa vérification en route : on s'arrête, et on reprend après la réponse du joueur
    pg.click(".clear"); pg.evaluate("window.__mock.packs = 5; window.__mock.defi = false"); refresh(pg, 700)
    pg.evaluate("window.__mock.defiAfter = 2"); reset(pg)
    pg.click(".openb"); pg.wait_for_selector(".resume", timeout=15000)
    assert "vérification" in pg.inner_text(".note") and pg.locator(".pack:not(.old)").count() == 2 and "3 paquets" in pg.inner_text(".resume")
    pg.click(".resume"); pg.wait_for_selector("[role=dialog] .defi"); pg.click("[role=dialog] .c >> nth=1")
    pg.wait_for_function("document.querySelectorAll('.pack:not(.old)').length === 5", timeout=15000)
    assert calls(pg, "packs_start")[-1][1:] == [3, "mockchallenge1", 1]
    pg.wait_for_selector(".stop", state="detached")
    # arrêter un lot
    pg.evaluate("window.__mock.packs = 15; window.__mock.defi = false"); refresh(pg, 700); reset(pg)
    pg.click(".openb"); pg.wait_for_selector(".stop"); pg.click(".stop"); pg.wait_for_selector(".note", timeout=8000)
    assert calls(pg, "packs_stop") and "Arrêté après" in pg.inner_text(".note")

    # ---- un paquet du lot offre un tour de roue : signalé sur ce paquet, avec un bouton vers la roue
    pg.click(".clear"); pg.evaluate("window.__mock.packs = 2; window.__mock.defi = false; window.__mock.ticket = true"); refresh(pg, 700)
    assert not pg.locator(".wheelb").count()
    pg.click(".openb"); pg.wait_for_function("document.querySelectorAll('.pack:not(.old)').length === 2", timeout=8000)
    assert pg.locator(".pack .ticket").count() == 1 and "1 tour de roue offert" in flat(pg.inner_text(".wheelb")) and "tour de roue offert" in pg.inner_text(".toasts")
    pg.click(".wheelb"); pg.wait_for_timeout(500); assert "progress" in pg.url
    pg.evaluate("window.__mock.wheel.tours--")  # le tour offert est retiré : la suite compte un seul tour
    go(pg, "packs", ".openb")

    # ---- paquets spéciaux : jamais dans un lot, un par un, confirmés ; paquet doré de 20 cartes
    pg.evaluate("window.__mock.packs = 0; window.__mock.speciaux = { legende: 1 }; window.__mock.gold = true"); refresh(pg, 700)
    pg.click(".clear"); reset(pg)
    assert pg.is_disabled(".openb") and "Légendaire garantie (1)" in pg.inner_text(".specials")
    pg.click(".special"); pg.wait_for_timeout(200); assert not calls(pg, "open_pack")
    pg.click(".special"); pg.wait_for_selector(".pack:not(.old) .card", timeout=6000)
    assert calls(pg, "open_pack")[-1][1:] == [None, None, "legende"]
    pg.click(".clear"); pg.click(".goldb"); pg.wait_for_selector(".cards.many .card", timeout=6000); pg.wait_for_timeout(1500)
    assert pg.locator(".cards.many .card").count() == 20 and pg.evaluate(NO_OVERFLOW)
    assert all(bx and bx["width"] > 85 for bx in [e.bounding_box() for e in pg.locator(".cards.many .card").all()]), "chaque carte reste lisible"

    # ---- XP au temps passé : le signal ne part qu'après un vrai geste, une fois par tranche
    pg.wait_for_timeout(8000); reset(pg); pg.wait_for_timeout(900)
    assert not calls(pg, "season_active"), "aucun geste : aucun signal"
    pg.mouse.click(3, 300); pg.wait_for_timeout(1000)
    assert len(calls(pg, "season_active")) == 1, "un geste : un signal"
    pg.mouse.click(3, 300); pg.wait_for_timeout(500)  # le faux serveur fixe la tranche à 2 s : on regarde avant sa fin
    assert len(calls(pg, "season_active")) == 1, "pas de deuxième signal avant la fin de la tranche"

    # ---- démonstration des animations : un tirage fictif pour chaque rareté, sans toucher au jeu
    pg.click(".clear"); reset(pg)
    for r, rays, rings in (("Épique", 0, 1), ("Exceptionnelle", 0, 3), ("Légendaire", 1, 4), ("Mythique", 2, 6)):
        pg.click(".demo"); pg.wait_for_selector("[role=dialog] .dchip")
        pg.locator("[role=dialog] .dchip", has_text=r).click(); pg.wait_for_selector(".fx", timeout=5000)
        assert pg.locator(".fx .fx-ring").count() == rings and pg.locator(".fx .fx-rays").count() == rays, r
        if r == "Mythique":
            assert pg.locator(".fx .fx-veil").count() == 1 and pg.locator(".fx .fx-bolt").count() == 8 and pg.locator(".fx .fx-hero").count() == 1 and pg.locator(".fx .fx-conf").count() > 20
        assert "fictif" in pg.locator(".pack.demo h3").first.inner_text()
        pg.wait_for_selector(".fx", state="detached", timeout=10000)
        pg.click(".clear")
    assert not [c for c in calls_all(pg) if c[0] in ("open_pack", "open_gold_pack", "open_packs", "packs_start", "pack_seen")], "la démonstration n'appelle jamais le jeu"

    # ---- marché : miser demande deux pressions ; un lot se feuillette
    go(pg, "market", ".offer"); pg.wait_for_timeout(300); reset(pg)
    assert pg.locator(".offer").count() >= 5 and "Lot Renaissance" in pg.inner_text(".panel.main")
    lot = pg.locator(".offer .lotv").first; lot.scroll_into_view_if_needed()
    assert flat(lot.locator(".pos").inner_text()) == "Lot, 1 sur 3"
    lot.locator(".arrow.next").click(); pg.wait_for_timeout(200)
    assert flat(lot.locator(".pos").inner_text()) == "Lot, 2 sur 3" and pg.evaluate(NO_OVERFLOW)
    offer = pg.locator(".offer", has=pg.locator("button.bid", has_text="121"))
    offer.locator("button.bid").click(); pg.wait_for_timeout(100)
    assert "Confirmer" in offer.inner_text() if offer.count() else pg.locator(".offer button.armed").count() == 1
    assert not calls(pg, "bid")
    pg.locator(".offer button.armed").click(); pg.wait_for_timeout(500)
    assert calls(pg, "bid")[-1][1:] == [11, 121] and "tu es en tête" in pg.inner_text(".toasts")
    # vue en liste : plus compacte, mêmes actions ; le choix est mémorisé
    n_bid = len(calls(pg, "bid"))
    grid_h = pg.locator(".offer").first.bounding_box()["height"]
    pg.click("[aria-label='Vue en liste']"); pg.wait_for_selector(".panel.main .lrow"); pg.wait_for_timeout(200)
    assert calls(pg, "prefs_set")[-1][1:] == ["market_view", "list"] and pg.locator(".offer").count() == 0
    assert pg.locator(".panel.main .lrow").first.bounding_box()["height"] < grid_h / 2
    row = pg.locator(".panel.main .lrow").filter(has=pg.locator("button.bid")).first
    row.locator("button.bid").click(); pg.wait_for_timeout(100)
    assert "Confirmer" in row.inner_text() and len(calls(pg, "bid")) == n_bid, "miser demande toujours une confirmation"
    pg.click("[aria-label='Vue en grille']"); pg.wait_for_selector(".offer")
    if not pg.locator("article.trade").count():
        pg.click(".panel.trades .unfold")
    pg.wait_for_selector("article.trade")
    assert "Camille te propose un échange" in pg.inner_text("article.trade >> nth=0")
    reset(pg); go(pg, "social", ".conv"); pg.wait_for_timeout(300)
    assert ["stream_watch_market", False] in calls(pg, "stream_watch_market"), "quitter le marché arrête son flux"

    # ---- social : message, demande d'ami, tout sur la même page
    pg.locator(".incoming .item", has_text="Inès").locator("button", has_text="Accepter").click(); pg.wait_for_timeout(500)
    assert calls(pg, "friend_action")[-1][1:] == ["accept", "Inès"] and "maintenant ami(e)s" in pg.inner_text(".toasts")
    pg.locator(".conv", has_text="Camille").click(); pg.wait_for_selector(".talk .thead"); pg.wait_for_selector(".talk .sendbox")  # sinon on lit encore le tchat de guilde
    assert pg.locator(".talk .bub").count() == 3
    ta = pg.locator(".talk .sendbox textarea"); ta.fill("   "); ta.press("Enter"); pg.wait_for_timeout(150); assert not calls(pg, "message_send")
    ta.fill("Bonjour <b>toi</b>"); ta.press("Enter"); pg.wait_for_timeout(500)
    assert calls(pg, "message_send")[-1][1:] == ["Camille", "Bonjour <b>toi</b>"] and "Bonjour <b>toi</b>" in pg.inner_text(".talk") and pg.locator(".talk .bubbles b").count() == 0
    send = pg.locator(".talk .pf").bounding_box()
    assert send["y"] + send["height"] <= pg.locator(".nav").bounding_box()["y"] + 1, "le champ d'envoi reste au-dessus de la barre du bas"

    # ---- récompenses : série, roue, objectif, trophées, Season Pass
    go(pg, "progress", ".daily .day"); pg.wait_for_selector(".events .spinb"); pg.wait_for_selector(".troph-p .fam"); pg.wait_for_selector(".season-p .stage")
    assert pg.locator(".daily .day").count() == 7 and pg.evaluate(NO_OVERFLOW)
    reset(pg)
    pg.click(".streakb"); pg.wait_for_timeout(500)
    assert calls(pg, "claim")[-1][1:] == ["serie"] and "Jour 3" in pg.inner_text(".toasts")
    pg.click(".events .spinb"); pg.wait_for_selector(".events .won")
    assert len(calls(pg, "wheel_spin")) == 1 and not pg.locator(".events .spinb").count(), "un tour accordé, un tour joué"
    pg.click(".events .tier.ready button"); pg.wait_for_selector("[role=dialog] .grid .card"); pg.wait_for_timeout(300)
    assert calls(pg, "goal_claim")[-1][1:] == [2] and len(calls(pg, "pack_seen")) == 1
    escape(pg)
    pg.click(".troph-p .takeb"); pg.wait_for_selector(".troph-p .takeb", state="detached")
    assert calls(pg, "trophy_take")[-1][1:] == ["collection:tout"]
    choose = pg.locator(".troph-p .fam .btn:not(.gold)").first
    choose.click(); pg.wait_for_timeout(150); assert not calls(pg, "trophy_choose"), "choisir demande un second clic"
    choose.click(); pg.wait_for_timeout(500); assert len(calls(pg, "trophy_choose")) == 1
    pg.select_option(".troph-p select.titles", "t1"); pg.wait_for_timeout(400)
    assert calls(pg, "trophy_title")[-1][1:] == ["t1"]

    assert "niveau 12" in pg.inner_text(".season-p .ph") and pg.locator(".cell").count() == 57
    assert "WIKI-PRO" in pg.inner_text(".season-p .note"), "sans abonnement : les récompenses gratuites sont annoncées"
    reset(pg)
    pg.locator(".season-p .stage .btn.primary").click(); pg.wait_for_timeout(500)
    assert [c[1] for c in calls(pg, "season_take")] == [105] and "c'est à toi" in pg.inner_text(".toasts"), "un clic = une récompense, ligne gratuite sans abonnement"
    assert "Ligne gratuite" in pg.inner_text(".season-p .band") and "Ligne WIKI-PRO" in pg.inner_text(".season-p .band")
    pg.click(".cell[data-l='10']"); pg.wait_for_timeout(300)
    assert "WIKI-PRO" in pg.inner_text(".stage") and pg.locator(".stage .btn.primary, .stage .btn.armed").count() == 0, "réservée : aucun bouton"
    pg.evaluate("window.__mock.season.sub = true"); go(pg, "me", ".albumsb"); go(pg, "progress", ".season-p .stage"); pg.wait_for_timeout(500)
    pg.click(".cell[data-l='10']"); pg.wait_for_timeout(200)
    assert "Récupérer et ouvrir" in pg.inner_text(".stage")
    pg.locator(".stage .btn.primary").click(); pg.wait_for_selector("[role=dialog] .grid .card", timeout=6000)
    assert pg.locator("[role=dialog] .grid .card").count() == 20, "le paquet légendaire affiche ses 20 cartes"
    escape(pg)
    pg.screenshot(path=str(out / "progress.png"), full_page=True)

    # ---- profil : albums, apparence, nouveautés
    go(pg, "me", ".albumsb"); reset(pg)
    pg.click(".albumsb"); pg.wait_for_selector("[role=dialog] .al")
    pg.locator("[role=dialog] .al .openb").first.click(); pg.wait_for_selector("[role=dialog] .page .card")
    pg.click("[role=dialog] .page .btn.danger"); pg.wait_for_timeout(150); assert not calls(pg, "album_clear_page")
    pg.click("[role=dialog] .page .btn.armed"); pg.wait_for_timeout(500); assert calls(pg, "album_clear_page")[-1][1:] == [1, 11]
    pg.locator("[role=dialog] button", has_text="Tous les albums").click(); pg.wait_for_selector("[role=dialog] .createb")
    pg.click("[role=dialog] .createb"); pg.wait_for_function("document.querySelectorAll('[role=dialog] .al').length === 3")
    pg.locator("[role=dialog] .al .btn.danger").last.click(); pg.wait_for_timeout(150); assert not calls(pg, "album_delete")
    pg.locator("[role=dialog] .btn.armed").click(); pg.wait_for_function("document.querySelectorAll('[role=dialog] .al').length === 2")
    escape(pg)
    pg.click(".lookb"); pg.wait_for_selector("[role=dialog] .chip")
    pg.locator("[role=dialog] .chip", has_text="Nuit").click(); pg.wait_for_timeout(400)
    assert calls(pg, "style_wear")[-1][1:] == ["back", "nuit"] and "WIKI-PRO" in pg.inner_text("[role=dialog]")
    assert not pg.locator("[role=dialog] input[type=color]").count(), "pas de couleur de pseudo sans abonnement"
    escape(pg)
    pg.click(".news"); pg.wait_for_selector("[role=dialog] .ver")
    assert "0.4.0" in pg.inner_text("[role=dialog] .ver >> nth=0") and pg.locator("a.site[href^='https://wiki-pick.com']").count() == 1
    escape(pg)
    assert not errs, errs
    pg.context.close()

    # ---- aucune page ne déborde, à 390 px comme à 320 px ; aucune erreur dans la console
    for w in (390, 320):
        pg, errs = page(w, 700)
        pg.wait_for_selector(".nav")
        for r in ROUTES:
            pg.evaluate("location.hash = '#/%s'" % r); pg.wait_for_timeout(900)
            over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            assert over <= 0, (w, r, "déborde de", over)
            body = pg.inner_text("body"); assert "[object" not in body and "undefined" not in body and "NaN" not in body, (w, r)
            pg.screenshot(path=str(out / f"{w}-{r.replace('/', '-')}.png"), full_page=True)
        assert not errs, (w, errs)
        pg.context.close()

    # ---- grand écran : les pages en haut, et seules les listes défilent
    for w, h in ((1440, 900), (1100, 700)):
        pg, errs = page(w, h)
        pg.wait_for_selector(".nav")
        assert pg.locator(".nav").bounding_box()["y"] < 5
        for r in ROUTES:
            pg.evaluate("location.hash = '#/%s'" % r); pg.wait_for_timeout(900)
            doc = pg.evaluate(SCROLLS)
            assert doc[0] <= 0 and doc[1] <= 1 and doc[2] <= 1, (w, h, r, "la page défile", doc)
            pg.screenshot(path=str(out / f"{w}-{r.replace('/', '-')}.png"))
        escape(pg); pg.evaluate("document.activeElement && document.activeElement.blur()")
        for key, want in zip("123456", ["packs", "collection", "market", "social", "progress", "me"]):
            pg.keyboard.press(key); pg.wait_for_timeout(150)
            assert pg.evaluate("location.hash") == "#/" + want, ("raccourci", key)
        assert not errs, errs
        pg.context.close()

    # ---- une très grosse collection (3 904 cartes, comme un vrai joueur) : la page reste légère
    big, errs = page(extra="localStorage.setItem('mock-count','3904')")
    big.wait_for_selector(".nav"); go(big, "collection", ".g .card")
    big.evaluate("window.scrollTo(0, document.body.scrollHeight)"); big.wait_for_timeout(600)
    nodes = big.evaluate("document.getElementsByTagName('*').length")
    assert big.locator(".g .card").count() < 40 and nodes < 4000, ("trop d'éléments pour 3 904 cartes", nodes)
    assert "3 904 cartes" in flat(big.inner_text(".total")), big.inner_text(".total")

    # ---- déconnexion
    big.click(".acc"); big.locator("[role=dialog] button", has_text="Se déconnecter").click(); big.locator("[role=dialog] button.armed").click(); big.wait_for_selector("input[type=password]")
    assert not errs, errs
    b.close()
srv.shutdown()
print("OK")

"""Les nouveautés du site : roue de Noël, objectif commun, trophées, cosmétiques, liste de souhaits et albums.

Formes lues dans le JS public du site (roue.js, objectif.js, trophees.js, profil.js, cards.js, album.js, déc. 2026),
JAMAIS observées en vrai : au moindre écran vide, comparer avec ce JS d'abord. Chaque champ passe par une liste blanche.
Chaque écriture relit l'état et refuse SANS RIEN ENVOYER ce que le site n'accorde pas au joueur (tour non offert, palier
pas atteint, récompense pas prête, réserve WIKI-PRO) : cacher le bouton ne suffit pas. `Extras` est mêlée à `Service`."""
import re
import time

from .client import ApiError
from .parse import _to_bool, _to_int, expand_pack_card
from .social import _avatar, _dicts, _rows, _s

ALBUM_FILL_MAX = 200  # cartes collées d'un coup, comme le site
_CODE = re.compile(r"^[A-Za-z0-9_:.-]{1,60}$")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _code(v, name):
    if not (isinstance(v, str) and _CODE.match(v)):
        raise ApiError(f"{name} inconnu.")
    return v


def _int(v, name, lo=1, hi=10**9):
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ApiError(f"{name} invalide.")
    return v


def _hex(v):
    return v if isinstance(v, str) and _HEX.match(v) else ""


def _cards(v, limit=200):
    return _rows(v, lambda c: expand_pack_card(c) if isinstance(c, dict) else None, limit)


# ---------------------------------------------------------------- roue de Noël
def parse_wheel(d):
    d = _dicts(d)
    open_, done, sub = _to_bool(d.get("ouverte")), _to_bool(d.get("tourne")), _to_bool(d.get("abonne"))
    # « tours » : ce que le site accorde. Absent, seul un abonné a le tour du moment ; on ne suppose rien pour les autres.
    tours = max(0, _to_int(d.get("tours"))) if d.get("tours") is not None else int(sub and not done)
    prizes = _rows(d.get("lots"), lambda l: {"title": _s(l.get("titre"), 80), "kind": _s(l.get("genre"), 30), "weight": max(0, _to_int(l.get("chance")))}
                   if isinstance(l, dict) else None, 60)
    won = d.get("lot")
    return {"open": open_, "starts": _to_int(d.get("debut")), "subscriber": sub, "tours": tours, "bonus": max(0, _to_int(d.get("bonus"))),
            "xmas": _to_bool(d.get("noel")), "next": _to_int(d.get("prochain")), "can": open_ and not done and tours > 0,
            "won": prizes[won]["title"] if done and isinstance(won, int) and 0 <= won < len(prizes) else "", "prizes": prizes}


# ---------------------------------------------------------------- objectif commun
def parse_goal(d, now=None):
    d = _dicts(d)
    o, mine = _dicts(d.get("objectif")), _dicts(d.get("moi"))
    now = time.time() if now is None else now
    total, need, packs = _to_int(d.get("total")), _to_int(o.get("participation")), _to_int(mine.get("paquets"))
    until = _to_int(o.get("recupererJusqu"))
    taken = [_to_int(n) for n in mine.get("pris") or [] if not isinstance(n, (dict, list))]

    def tier(p):
        if not isinstance(p, dict) or not p.get("palier"):
            return None
        n, at, kind = _to_int(p.get("palier")), _to_int(p.get("seuil")), _s(p.get("genre"), 30)
        why = ("Récupérée" if n in taken else "Pas encore débloquée" if total < at else "La carte arrive bientôt" if kind == "carte" and not p.get("carte")
               else f"Ouvre encore {need - packs} paquet(s)" if mine and packs < need else "L'événement est terminé" if until and now >= until else "")
        return {"n": n, "at": at, "title": _s(p.get("titre"), 100), "kind": kind, "taken": n in taken, "unlocked": total >= at,
                "claimable": bool(mine) and not why, "why": why}
    top = _rows(d.get("top"), lambda j: {"rank": _to_int(j.get("rang")), "name": _s(j.get("name"), 100), "avatar": _avatar(j), "packs": _to_int(j.get("paquets"))}
                if isinstance(j, dict) and j.get("name") else None, 10)
    return {"open": _to_bool(d.get("ouvert")), "total": total, "target": _to_int(o.get("but")), "end": _to_int(o.get("fin")),
            "mine": packs, "need": need, "tiers": _rows(d.get("paliers"), tier, 100), "top": top}


# ---------------------------------------------------------------- trophées
def _reward(r):
    return {"kind": _s(r.get("genre"), 30), "label": _s(r.get("libelle"), 80), "key": _s(r.get("cle"), 60)} if isinstance(r, dict) else None


def _title(t):
    return {"code": _s(t.get("code"), 60), "title": _s(t.get("titre"), 80), "emoji": _s(t.get("emoji"), 8)} if isinstance(t, dict) and t.get("code") else None


def parse_trophies(d):
    d = _dicts(d)

    def tier(p):
        if not isinstance(p, dict) or not p.get("code"):
            return None
        return {"code": _s(p["code"], 60), "k": _to_int(p.get("k")), "at": _to_int(p.get("seuil")), "ready": _to_bool(p.get("pret")),
                "taken": _to_bool(p.get("pris")), "rewards": _rows(p.get("recompenses"), _reward, 6)}

    def family(f):
        if not isinstance(f, dict) or not f.get("code"):
            return None
        color = f.get("couleur")
        return {"code": _s(f["code"], 40), "name": _s(f.get("nom"), 60), "emoji": _s(f.get("emoji"), 8), "color": _hex(color), "n": _to_int(f.get("n")),
                "level": _to_int(f.get("palier")), "next": _to_int(f.get("prochain")), "ready": _to_int(f.get("prets")), "chosen": _to_bool(f.get("choisie")),
                "tiers": _rows(f.get("paliers"), tier, 60)}
    families = [x for s in d.get("sections") or [] if isinstance(s, dict) for x in _rows(s.get("familles"), family, 200)]
    w = _dicts(d.get("semaine"))
    week = {"chosen": [_s(c, 40) for c in w.get("choisies") or [] if isinstance(c, str)], "max": _to_int(w.get("max"), 2), "left": max(0, _to_int(w.get("restants"))),
            "running": _to_bool(w.get("enCours")), "ends": _s(w.get("finTxt"), 60), "remaining": _s(w.get("resteTxt"), 60)}
    return {"ready": _to_int(d.get("prets")), "families": families, "week": week, "title": _title(d.get("titreActif")),
            "titles": _rows(d.get("titres"), _title, 200), "favorites": [_s(c, 40) for c in d.get("favoris") or [] if isinstance(c, str)]}


# ---------------------------------------------------------------- cosmétiques du profil
# ce qu'on peut porter -> (clé dans /api/profile user, champ de user.style)
WEARABLE = {"back": ("dosSaison", "dos"), "frame": ("cadresSaison", "cadre"), "font": ("pseudosSaison", "pseudoPolice"), "logo": ("pseudosSaison", "logo"),
            "background": ("fondsProfil", "fondProfil"), "emblem": ("emblemes", "logo")}


def _owned(v):
    return _rows(v, lambda x: {"key": _s(x.get("cle"), 60), "name": _s(x.get("nom") or x.get("cle"), 80)} if isinstance(x, dict) and x.get("cle") else None, 200)


def parse_style(d):
    u = _dicts(_dicts(d).get("user"))
    st = _dicts(u.get("style"))
    skins = _rows(u.get("skins"), lambda s: {"key": _s(s.get("cle"), 60), "name": _s(s.get("nom") or s.get("cle"), 80), "card_id": _to_int(s.get("carte")),
                                              "card_name": _s(_dicts(s.get("fiche")).get("n"), 200)} if isinstance(s, dict) and s.get("cle") else None, 200)
    ornaments = _rows(u.get("orns"), lambda s: {"key": _s(s.get("cle"), 60), "name": _s(s.get("nom") or s.get("cle"), 80), "card_id": _to_int(s.get("carte"))}
                      if isinstance(s, dict) and s.get("cle") else None, 200)
    return {"worn": {k: _s(st.get(field), 60) for k, (_, field) in WEARABLE.items()}, "color": _hex(st.get("pseudoCouleur")), "color2": _hex(st.get("pseudoCouleur2")),
            "owned": {k: _owned(u.get(src)) for k, (src, _) in WEARABLE.items()}, "skins": skins, "ornaments": ornaments}


# ---------------------------------------------------------------- liste de souhaits
def parse_wishlist(d):
    return _rows(_dicts(d).get("items"), lambda w: {"card": expand_pack_card(w["card"]), "chroma": _to_bool(w.get("chroma")), "auctions": _to_int(w.get("auctions")),
                                                   "owned": _to_int(w.get("owned"))} if isinstance(w, dict) and isinstance(w.get("card"), dict) else None, 1000)


# ---------------------------------------------------------------- albums
def parse_albums(d):
    d = _dicts(d)
    mx = _dicts(d.get("max"))
    albums = _rows(d.get("albums"), lambda a: {"id": _to_int(a.get("id")), "name": _s(a.get("nom"), 80) or "Mon album", "cards": _to_int(a.get("cartes")),
                                              "written": _to_int(a.get("ecrites")), "featured": _to_bool(a.get("vedette"))} if isinstance(a, dict) and a.get("id") else None, 100)
    return {"albums": albums, "max_albums": _to_int(mx.get("albums")), "max_pages": _to_int(mx.get("pages"))}


def parse_album(d):
    d = _dicts(d)
    by_id = _dicts(d.get("cartes"))

    def page(p):
        if not isinstance(p, dict) or not p.get("id"):
            return None
        cards = [expand_pack_card(by_id[str(i)]) for i in (p.get("cases") or [])[:16] if i and isinstance(by_id.get(str(i)), dict)]
        return {"id": _to_int(p["id"]), "title": _s(p.get("titre"), 120), "chapter": _s(p.get("chapitre"), 120), "text": _s(p.get("texte"), 4000),
                "text2": _s(p.get("texte2"), 4000), "cards": cards}
    return {"id": _to_int(d.get("id")), "name": _s(d.get("nom"), 80) or "Mon album", "pages": _rows(d.get("pages"), page, 200)}


class Extras:
    """Méthodes de `Service` pour les nouveautés du site (même contrat : {ok, error?}, une écriture à la fois)."""

    def _reveal(self, d, genre):
        """Une récompense ouverte sur la table : ses cartes, et de quoi dire au site qu'elles ont été vues."""
        cards = _cards(d.get("cards"), 100)
        ts = _dicts(_dicts(d.get("me")).get("revoirTs")).get(genre)
        if cards and ts:
            self._seen_ts, self._seen_genre = ts, genre
        return cards

    # ---- roue de Noël ----
    def wheel_get(self):
        return self._guard(lambda: {"ok": True, "wheel": parse_wheel(self._client.get_page("roue"))})

    def wheel_spin(self):
        """UN tour, sur clic, et seulement si le site en accorde un : jamais d'achat de tour."""
        def run():
            if not parse_wheel(self._client.get_page("roue"))["can"]:
                raise ApiError("Aucun tour de roue à jouer pour le moment.")
            d = _dicts(self._client.post_action("roue/tourner", {}))
            state = parse_wheel(d.get("etat"))
            return {"ok": True, "prize": {"title": _s(d.get("titre"), 80), "kind": _s(d.get("genre"), 30)}, "wheel": state}
        return self._write("Roue de Noël : un tour", run)

    # ---- objectif commun ----
    def goal_get(self):
        return self._guard(lambda: {"ok": True, "goal": parse_goal(self._client.get_page("objectif"))})

    def goal_claim(self, tier):
        def run():
            n = _int(tier, "Palier", 1, 100)
            item = next((t for t in parse_goal(self._client.get_page("objectif"))["tiers"] if t["n"] == n), None)
            if not item or not item["claimable"]:
                raise ApiError(item["why"] if item and item["why"] else "Cette récompense ne peut pas être récupérée.")
            d = _dicts(self._client.post_action("objectif/prendre", {"palier": n}))
            return {"ok": True, "title": _s(d.get("titre"), 100) or item["title"], "cards": self._reveal(d, "or"), "reserve": _to_bool(d.get("reserve")),
                    "goal": parse_goal(d.get("etat"))}
        return self._write("Objectif commun : palier récupéré", run)

    # ---- trophées ----
    def _trophies(self):
        return parse_trophies(self._client.get_page("trophees"))

    def trophies_get(self):
        return self._guard(lambda: {"ok": True, "trophies": self._trophies()})

    def trophy_take(self, code):
        """Un palier prêt d'une catégorie choisie, ou tous ceux de la catégorie (« code:tout »), comme le site."""
        def run():
            c = _code(code, "Palier")
            state = self._trophies()
            if c.endswith(":tout"):
                ok = any(f["code"] == c[:-5] and f["chosen"] and f["ready"] > 0 for f in state["families"])
            else:
                ok = any(f["chosen"] and any(t["code"] == c and t["ready"] and not t["taken"] for t in f["tiers"]) for f in state["families"])
            if not ok:
                raise ApiError("Ce palier n'est pas prêt, ou sa catégorie n'est pas choisie.")
            d = _dicts(self._client.post_action("trophees/prendre", {"code": c}))
            card = d.get("carte")
            return {"ok": True, "cards": self._reveal(d, "or"), "card": expand_pack_card(card) if isinstance(card, dict) else None,
                    "trophies": parse_trophies(d.get("etat"))}
        return self._write("Trophées : récompense récupérée", run)

    def trophy_choose(self, families):
        """Les catégories de la semaine (leurs récompenses se récupèrent) : le choix dure, d'où la double confirmation à l'écran."""
        def run():
            if not isinstance(families, list) or not 1 <= len(families) <= 4:
                raise ApiError("Choix invalide.")
            codes = [_code(c, "Catégorie") for c in families]
            state = self._trophies()
            known = {f["code"]: f for f in state["families"]}
            if len(set(codes)) != len(codes) or any(c not in known or known[c]["chosen"] for c in codes):
                raise ApiError("Catégorie inconnue ou déjà choisie.")
            if len(codes) > state["week"]["left"]:
                raise ApiError("Plus de choix disponible cette semaine.")
            d = _dicts(self._client.post_action("trophees/choisir", {"familles": codes}))
            return {"ok": True, "trophies": parse_trophies(d.get("etat"))}
        return self._write("Trophées : catégories choisies", run)

    def trophy_title(self, code):
        def run():
            c = _code(code, "Titre") if code else None
            if c and c not in {t["code"] for t in self._trophies()["titles"]}:
                raise ApiError("Tu n'as pas gagné ce titre.")
            self._client.post_action("trophees/titre", {"code": c})
            return {"ok": True, "code": c}
        return self._write("Trophées : titre affiché", run)

    def trophy_favorite(self, code, on):
        def run():
            self._client.post_action("trophees/favori", {"famille": _code(code, "Catégorie"), "on": bool(on)})
            return {"ok": True, "on": bool(on)}
        return self._write("Trophées : catégorie préférée", run)

    # ---- cosmétiques : ce qui est gagné se porte librement ; couleurs du pseudo réservées à WIKI-PRO ----
    def _style(self):
        return self._client.profile(None) or {}

    def style_get(self):
        def run():
            _, me = self._state()
            return {"ok": True, "pro": bool(me.get("pro")), "style": parse_style(self._style())}
        return self._guard(run)

    def style_wear(self, kind, key):
        """Met (ou retire, key="") un dos, un cadre, une écriture, un logo, un fond ou un badge que le joueur possède."""
        def run():
            if kind not in WEARABLE:
                raise ApiError("Choix invalide.")
            k = _code(key, "Objet") if key else ""
            if k and k not in {o["key"] for o in parse_style(self._style())["owned"][kind]}:
                raise ApiError("Tu n'as pas gagné cet objet.")
            if kind in ("back", "frame"):
                field = "dos" if kind == "back" else "cadre"
                self._client.post_action("saison/" + field, {field: k})
            elif kind in ("font", "logo"):
                self._client.post_action("saison/pseudo", {"police" if kind == "font" else "logo": k})
            else:
                self._client.post_action("trophees/porter", {"genre": "fond_profil" if kind == "background" else "embleme", "cle": k})
            return {"ok": True, "kind": kind, "key": k}
        return self._write("Profil : apparence changée", run)

    def style_colors(self, color, color2=""):
        """Couleur (et dégradé) du pseudo : réservé aux abonnés WIKI-PRO, refusé ici pour les autres."""
        def run():
            if not all(c == "" or _hex(c) for c in (color, color2)):
                raise ApiError("Couleur invalide.")
            _, me = self._state()
            if not me.get("pro"):
                raise ApiError("La couleur du pseudo est réservée aux abonnés WIKI-PRO.")
            current = _dicts(_dicts(self._style().get("user")).get("style"))
            self._client.post_action("profile/style", {"style": {**current, "pseudoCouleur": color, "pseudoCouleur2": color2}})
            return {"ok": True}
        return self._write("Profil : couleur du pseudo", run)

    def skin_set(self, kind, key, card_id):
        """Pose un skin ou un ornement possédé sur un de tes exemplaires (card_id = 0 : le retirer)."""
        def run():
            if kind not in ("skin", "ornament"):
                raise ApiError("Choix invalide.")
            k, cid = _code(key, "Objet"), _int(card_id, "Carte", 0)
            if k not in {o["key"] for o in parse_style(self._style())["skins" if kind == "skin" else "ornaments"]}:
                raise ApiError("Tu n'as pas gagné cet objet.")
            if kind == "skin":
                self._client.post_action("skin/poser", {"skin": k, "card_id": cid})
            else:
                self._client.post_action("trophees/porter", {"genre": "ornement", "cle": k, "card_id": cid})
            return {"ok": True, "key": k, "card_id": cid}
        return self._write("Carte : skin ou ornement", run)

    # ---- liste de souhaits (ajouter et retirer : wish_set) ----
    def wishlist_get(self):
        return self._guard(lambda: {"ok": True, "items": parse_wishlist(self._client.get_page("wishlist"))})

    # ---- albums ----
    def _albums(self):
        return parse_albums(self._client.get_page("albums"))

    def _own_album(self, album_id):
        aid = _int(album_id, "Album")
        state = self._albums()
        if aid not in {a["id"] for a in state["albums"]}:
            raise ApiError("Album inconnu.")
        return aid

    def albums_get(self):
        return self._guard(lambda: {"ok": True, **self._albums()})

    def album_get(self, album_id):
        return self._guard(lambda: {"ok": True, "album": parse_album(self._client.get_page("album", id=_int(album_id, "Album")))})

    def album_create(self):
        def run():
            state = self._albums()
            if state["max_albums"] and len(state["albums"]) >= state["max_albums"]:
                raise ApiError(f"{state['max_albums']} albums au plus.")
            d = _dicts(self._client.post_action("albums/creer", {}))
            return {"ok": True, "id": _to_int(d.get("album"))}
        return self._write("Album créé", run)

    def album_delete(self, album_id):
        def run():
            self._client.post_action("albums/supprimer", {"id": self._own_album(album_id)})
            return {"ok": True}
        return self._write("Album supprimé", run)

    def album_feature(self, album_id):
        def run():
            self._client.post_action("albums/vedette", {"id": self._own_album(album_id)})
            return {"ok": True}
        return self._write("Album mis en avant", run)

    def album_order(self, ids):
        def run():
            if not isinstance(ids, list):
                raise ApiError("Ordre invalide.")
            wanted = [_int(i, "Album") for i in ids]
            if sorted(wanted) != sorted(a["id"] for a in self._albums()["albums"]):
                raise ApiError("La liste des albums a changé : recharge.")
            self._client.post_action("albums/ordre", {"ids": wanted})
            return {"ok": True}
        return self._write("Albums rangés", run)

    def album_fill(self, album_id, card_ids):
        """Colle des exemplaires dans les places libres, à partir de la première page (les cartes déjà là sont sautées par le site)."""
        def run():
            if not isinstance(card_ids, list) or not 1 <= len(card_ids) <= ALBUM_FILL_MAX:
                raise ApiError(f"De 1 à {ALBUM_FILL_MAX} cartes à la fois.")
            cards = [_int(i, "Carte") for i in card_ids]
            d = _dicts(self._client.post_action("album/remplir", {"album": self._own_album(album_id), "depuis": 0, "mise": "neuf", "ids": cards}))
            return {"ok": True, "placed": _to_int(d.get("posees")), "already": _to_int(d.get("deja")), "no_room": _to_int(d.get("sans_place"))}
        return self._write("Cartes collées dans un album", run)

    def album_clear_page(self, album_id, page_id):
        def run():
            album = parse_album(self._client.get_page("album", id=self._own_album(album_id)))
            pid = _int(page_id, "Page")
            if pid not in {p["id"] for p in album["pages"]}:
                raise ApiError("Page inconnue.")
            self._client.post_action("album/page/vider", {"id": pid})
            return {"ok": True}
        return self._write("Page d'album vidée", run)

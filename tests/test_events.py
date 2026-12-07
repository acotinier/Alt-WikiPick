"""Les nouveautés du site (roue, objectif, trophées, cosmétiques, souhaits, albums) : décodage, et surtout ce qui est
REFUSÉ sans rien envoyer. Réponses fictives, calquées sur les champs lus par le JS du site."""
import pytest

from wikipick import service as svc
from wikipick.client import ApiError, WikiPickClient
from wikipick.events import parse_album, parse_goal, parse_trophies, parse_wheel

CARD = {"cid": "fr:A", "n": "Une carte", "d": "", "img": "https://example.org/pisteur.png", "r": "R", "v": 3, "id": 5}
WHEEL = {"ouverte": True, "tourne": False, "abonne": False, "tours": 1, "lots": [{"titre": "50 Wikiki", "genre": "wikiki", "chance": 90}, {"titre": "Mythique", "genre": "mythique", "chance": 10}]}
GOAL = {"ouvert": True, "total": 1000, "objectif": {"but": 5000, "fin": 4_000_000_000, "recupererJusqu": 4_100_000_000, "participation": 10},
        "moi": {"paquets": 25, "pris": [1]}, "paliers": [{"palier": 1, "seuil": 100, "titre": "A", "genre": "wikiki"}, {"palier": 2, "seuil": 500, "titre": "B", "genre": "legende"},
                                                         {"palier": 3, "seuil": 2000, "titre": "C", "genre": "mythique"}]}
TROPHIES = {"sections": [{"familles": [
    {"code": "sport", "nom": "Sport", "couleur": "#112233", "n": 40, "prets": 1, "choisie": True, "paliers": [
        {"code": "sport:1", "k": 1, "seuil": 10, "pret": True, "pris": False}, {"code": "sport:2", "k": 2, "seuil": 90, "pret": False, "pris": False}]},
    {"code": "art", "nom": "Art", "couleur": "javascript:x", "n": 30, "prets": 1, "choisie": False, "paliers": [{"code": "art:1", "k": 1, "seuil": 10, "pret": True}]}]}],
    "semaine": {"choisies": ["sport"], "max": 2, "restants": 1}, "titres": [{"code": "t1", "titre": "Champion", "emoji": "x", "rang": 1}]}
PROFILE = {"user": {"style": {"dos": "s1-lagon", "pseudoPolice": "defaut", "inconnu": 1}, "dosSaison": [{"cle": "s1-lagon", "nom": "Lagon"}],
                    "skins": [{"cle": "skin-or", "nom": "Or", "carte": 0}]}}
ALBUMS = {"albums": [{"id": 1, "nom": "Rouge"}, {"id": 2, "nom": "Bleu", "vedette": True}], "max": {"albums": 3, "pages": 150}}


class Fake:
    def __init__(self, pro=False):
        self.pro, self.sent = pro, []
        self.pages = {"roue": WHEEL, "objectif": GOAL, "trophees": TROPHIES, "albums": ALBUMS, "wishlist": {"items": [{"card": CARD, "auctions": 2}, "bruit"]},
                      "album": {"id": 1, "nom": "Rouge", "cartes": {"5": CARD}, "pages": [{"id": 11, "cases": [5, None, 99], "titre": "<b>x</b>"}]}}

    def clear_session(self):
        pass

    def state(self):
        return {"me": {"id": 1, "name": "Moi", "pro": self.pro, "email": "secret@example.org"}}

    def profile(self, name=None):
        return PROFILE

    def get_page(self, name, **query):
        return self.pages[name]

    def post_action(self, name, body):
        self.sent.append((name, body))
        return {"etat": self.pages.get(name.split("/")[0]), "album": 3, "cards": [CARD], "titre": "B", "me": {"revoirTs": {"or": 12.5}, "email": "secret@example.org"}}


@pytest.fixture
def game(tmp_path):
    fake = Fake()
    return svc.Service(fake, tmp_path), fake


def test_client_only_knows_the_listed_paths():
    c = WikiPickClient.__new__(WikiPickClient)
    for bad in ("admin/ban", "../state", "boutique", "stripe"):
        with pytest.raises(ApiError):
            c.post_action(bad, {})
        with pytest.raises(ApiError):
            c.get_page(bad)
    assert not [p for p in WikiPickClient.PAGES | WikiPickClient.ACTIONS if p.startswith(("admin", "boutique"))]


def test_wheel_spins_only_a_turn_the_site_grants(game):
    s, fake = game
    assert parse_wheel(WHEEL)["can"] and s.wheel_spin()["ok"] and fake.sent == [("roue/tourner", {})]
    for state in ({**WHEEL, "tours": 0}, {**WHEEL, "tourne": True}, {**WHEEL, "ouverte": False}, {"ouverte": True, "abonne": False}):
        fake.pages["roue"], fake.sent[:] = state, []
        assert s.wheel_spin()["ok"] is False and not fake.sent, state
    assert parse_wheel({"ouverte": True, "abonne": True})["can"], "un abonné a le tour du moment"


def test_goal_claims_only_a_reached_tier_not_taken_yet(game):
    s, fake = game
    tiers = parse_goal(GOAL)["tiers"]
    assert [t["claimable"] for t in tiers] == [False, True, False]
    for bad in (1, 3, 9, "2", True):
        assert s.goal_claim(bad)["ok"] is False and not fake.sent
    r = s.goal_claim(2)
    assert r["ok"] and fake.sent == [("objectif/prendre", {"palier": 2})] and r["cards"][0]["img"] is None, "image d'un hôte inconnu écartée"
    assert (s._seen_ts, s._seen_genre) == (12.5, "or") and "secret@example.org" not in str(r)
    fake.pages["objectif"], fake.sent[:] = {**GOAL, "moi": {"paquets": 2, "pris": []}}, []
    assert "Ouvre encore 8" in s.goal_claim(2)["error"] and not fake.sent


def test_trophies_need_a_ready_tier_in_a_chosen_family(game):
    s, fake = game
    t = parse_trophies(TROPHIES)
    assert [f["color"] for f in t["families"]] == ["#112233", ""] and t["week"]["left"] == 1
    for bad in ("sport:2", "art:1", "art:tout", "inconnu:1", "sport 1", None):
        assert s.trophy_take(bad)["ok"] is False and not fake.sent, bad
    assert s.trophy_take("sport:1")["ok"] and s.trophy_take("sport:tout")["ok"]
    fake.sent[:] = []
    for bad in (["sport"], ["art", "art"], ["inconnu"], [], "art"):
        assert s.trophy_choose(bad)["ok"] is False and not fake.sent, bad
    assert s.trophy_choose(["art"])["ok"] and fake.sent[-1] == ("trophees/choisir", {"familles": ["art"]})
    assert s.trophy_title("t2")["ok"] is False and s.trophy_title("t1")["ok"] and s.trophy_title(None)["ok"]


def test_only_owned_cosmetics_are_worn_and_colors_are_for_subscribers(tmp_path, game):
    s, fake = game
    assert s.style_get()["style"]["worn"]["back"] == "s1-lagon"
    for kind, key in (("back", "s9-inconnu"), ("frame", "s1-lagon"), ("chose", "s1-lagon")):
        assert s.style_wear(kind, key)["ok"] is False and not fake.sent
    assert s.style_wear("back", "s1-lagon")["ok"] and s.style_wear("back", "")["ok"]
    assert fake.sent == [("saison/dos", {"dos": "s1-lagon"}), ("saison/dos", {"dos": ""})]
    fake.sent[:] = []
    assert s.style_colors("#ff0000")["ok"] is False and not fake.sent, "jamais de fonction PRO sans abonnement"
    assert s.skin_set("skin", "autre", 5)["ok"] is False and s.skin_set("skin", "skin-or", -1)["ok"] is False and not fake.sent
    assert s.skin_set("skin", "skin-or", 5)["ok"] and fake.sent == [("skin/poser", {"skin": "skin-or", "card_id": 5})]
    pro = Fake(pro=True)
    assert svc.Service(pro, tmp_path / "pro").style_colors("#ff0000", "#00ff00")["ok"]
    assert pro.sent[0][1]["style"]["pseudoCouleur"] == "#ff0000" and pro.sent[0][1]["style"]["dos"] == "s1-lagon", "le reste du style est conservé"


def test_wishlist_and_albums(game):
    s, fake = game
    items = s.wishlist_get()["items"]
    assert len(items) == 1 and items[0]["auctions"] == 2 and items[0]["card"]["name"] == "Une carte"
    page = parse_album(fake.pages["album"])["pages"][0]
    assert [c["name"] for c in page["cards"]] == ["Une carte"] and page["title"] == "<b>x</b>", "le texte reste du texte"
    assert s.albums_get()["max_albums"] == 3 and s.album_get(1)["album"]["name"] == "Rouge"
    for call in (lambda: s.album_delete(9), lambda: s.album_order([1]), lambda: s.album_order([1, 1]), lambda: s.album_fill(1, []),
                 lambda: s.album_fill(1, list(range(1, 202))), lambda: s.album_fill(9, [5]), lambda: s.album_clear_page(1, 12)):
        assert call()["ok"] is False and not fake.sent
    assert s.album_create()["id"] == 3 and s.album_order([2, 1])["ok"] and s.album_fill(1, [5])["ok"] and s.album_clear_page(1, 11)["ok"]
    assert s.album_feature(1)["ok"] and s.album_delete(2)["ok"]
    assert [n for n, _ in fake.sent] == ["albums/creer", "albums/ordre", "album/remplir", "album/page/vider", "albums/vedette", "albums/supprimer"]
    fake.pages["albums"], fake.sent[:] = {**ALBUMS, "max": {"albums": 2}}, []
    assert s.album_create()["ok"] is False and not fake.sent

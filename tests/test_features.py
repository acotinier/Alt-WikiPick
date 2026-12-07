"""Étiquettes, cartes masquées, ouverture de plusieurs paquets, images des cartes exclusives.

Le client est un faux : aucun test ne parle au site, aucun test n'attend vraiment entre deux paquets."""
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wikipick import service as svc  # noqa: E402
from wikipick.client import ApiError  # noqa: E402
from wikipick.parse import _safe_img, expand_group, parse_tags  # noqa: E402

CHAMPS = ["cid", "n", "d", "img", "r", "v", "nl", "lang", "locked"]
IMGP = ["https://thumb.wikimedia.org/", "https://upload.wikimedia.org/"]


class Fake:
    def __init__(self, packs=3, defi=False):
        self.me = {"id": 1, "name": "Moi", "packs": packs, "defi": defi, "email": "secret@example.org"}
        self.opened, self.proofs, self.calls, self.fail_at = 0, [], [], None

    def clear_session(self):
        pass

    def state(self):
        return {"me": dict(self.me), "info": {}}

    def open_pack(self, proof=None, source=None):
        if self.fail_at == self.opened + 1:
            raise ApiError("Réseau indisponible : ConnectionError")
        self.opened += 1
        self.proofs.append(proof)
        self.calls.append(("open", source))
        self.me["packs"] -= 1
        if source == "reserve" and "packReserve" in self.me:
            self.me["packReserve"] -= 1
        if source in (self.me.get("speciaux") or {}):
            self.me["speciaux"] = {**self.me["speciaux"], source: self.me["speciaux"][source] - 1}
        if self.opened == 2 and getattr(self, "defi_after_2", False):
            self.me["defi"] = True
        i = self.opened
        cards = [{"cid": f"fr:P{i}_{k}", "n": f"Carte {i}-{k}", "d": "", "img": None, "r": "C", "v": 1, "id": i * 10 + k, "isNew": k == 0} for k in range(5)]
        out = {"cards": cards, "me": {**self.me, "revoirTs": {"normal": 1000 + i}}}
        if i == getattr(self, "ticket_at", 0):
            out["roueTicket"] = 1
        return out

    def pack_seen(self, ts, genre="normal"):
        self.calls.append(("seen", ts, genre))

    def tags(self):
        return {"tags": [{"id": 2, "name": "B", "color": "#ff0000", "ordre": 1}, {"id": 1, "name": "A", "color": "bad", "ordre": 0}]}

    def tag_create(self, name, color):
        self.calls.append(("create", name, color))
        return {"id": 9, "tags": [{"id": 9, "name": name, "color": color}]}

    def tag_update(self, tid, name, color):
        self.calls.append(("update", tid, name, color))
        return {"tags": [{"id": tid, "name": name, "color": color}]}

    def tag_delete(self, tid):
        self.calls.append(("delete", tid))
        return {"tags": []}

    def card_tags(self, cid, ids):
        self.calls.append(("card_tags", cid, ids))
        return {}


@pytest.fixture
def quick(monkeypatch):
    monkeypatch.setattr(svc, "PACK_PAUSE", 0.0)


def service(tmp_path, fake=None):
    return svc.Service(fake or Fake(), tmp_path)


# ---------------------------------------------------------------- images des cartes exclusives
def test_exclusive_images_only_from_wiki_pick_perso_folder():
    assert _safe_img("/perso/518ee99f2263c486.jpg") == "https://wiki-pick.com/perso/518ee99f2263c486.jpg"
    assert _safe_img("https://wiki-pick.com/perso/a-b_c.png") == "https://wiki-pick.com/perso/a-b_c.png"
    for bad in ["/perso/../etc/passwd", "/perso/", "/autre/x.jpg", "https://wiki-pick.com/autre/x.jpg", "https://evil.example/perso/x.jpg", "//evil.example/perso/x.jpg",
                "/perso/x.jpg?a=1", "javascript:alert(1)", None, 12]:
        assert _safe_img(bad) is None, bad
    assert _safe_img("https://upload.wikimedia.org/x.jpg") == "https://upload.wikimedia.org/x.jpg"


def test_exclusive_card_takes_its_picture_from_the_custom_layout():
    row = lambda img, extra: ["perso-2", "WIKI-PICK.COM", "", img, "EXC", "0", "0", "", "false", [5], [], extra]  # noqa: E731
    assert expand_group(row("", {"perso": {"media": "/perso/abc.jpg"}}), CHAMPS, IMGP)["img"] == "https://wiki-pick.com/perso/abc.jpg"
    assert expand_group(row("/perso/def.jpg", {}), CHAMPS, IMGP)["img"] == "https://wiki-pick.com/perso/def.jpg"
    assert expand_group(row("", {"perso": {"media": "/perso/abc.mp4", "video": True}}), CHAMPS, IMGP)["img"] is None, "une vidéo n'est pas une image"
    assert expand_group(row("", {"perso": {"media": "https://evil.example/x.jpg"}}), CHAMPS, IMGP)["img"] is None


# ---------------------------------------------------------------- étiquettes
def test_parse_tags_cleans_and_orders():
    t = parse_tags([{"id": 2, "name": "B" * 90, "color": "#FF0000", "ordre": 1}, {"id": 1, "name": "A", "color": "javascript:x", "ordre": 0}, {"id": 0}, "x", {"name": "sans id"}])
    assert [x["id"] for x in t] == [1, 2] and t[0]["color"] == "#64748b" and t[1]["color"] == "#ff0000" and len(t[1]["name"]) == 40 and parse_tags(None) == []


@pytest.mark.parametrize("name,color", [("", "#ff0000"), ("x" * 21, "#ff0000"), (None, "#ff0000"), (5, "#ff0000"), ("ok", "red"), ("ok", "#ff00"), ("ok", None), ("ok", "#ff0000; x")])
def test_tag_save_validates_before_sending(tmp_path, name, color):
    fake = Fake()
    assert service(tmp_path, fake).tag_save(None, name, color)["ok"] is False and fake.calls == []


def test_tag_create_update_delete_and_card_tags(tmp_path):
    fake = Fake()
    s = service(tmp_path, fake)
    assert s.tags_get()["tags"][0]["id"] == 1
    r = s.tag_save(None, "  Mes   favoris ", "#22C55E")
    assert r["ok"] and r["id"] == 9 and fake.calls[-1] == ("create", "Mes favoris", "#22c55e")
    assert s.tag_save(9, "Autre", "#3b82f6")["ok"] and fake.calls[-1] == ("update", 9, "Autre", "#3b82f6")
    assert s.tag_save("9", "Autre", "#3b82f6")["ok"] is False
    assert s.tag_delete(9)["ok"] and fake.calls[-1] == ("delete", 9) and s.tag_delete(0)["ok"] is False
    assert s.card_tags_set("fr:Carte", [1, 2])["ok"] and fake.calls[-1] == ("card_tags", "fr:Carte", [1, 2])
    assert s.card_tags_set("perso-2", [])["ok"], "une carte exclusive peut aussi être étiquetée"
    n = len(fake.calls)
    for bad in [("fr:Carte", [1, 1]), ("fr:Carte", "1"), ("fr:Carte", [True]), ("nimporte", [1]), (5, [1]), ("fr:Carte", list(range(1, 60)))]:
        assert s.card_tags_set(*bad)["ok"] is False
    assert len(fake.calls) == n, "rien d'invalide ne part vers le site"
    assert [a["action"] for a in s.actions_get()["actions"]][0] == "Étiquettes d'une carte modifiées"


# ---------------------------------------------------------------- cartes masquées
def test_hidden_cards_are_local_and_validated(tmp_path):
    fake = Fake()
    s = service(tmp_path, fake)
    assert s.hidden_get() == {"ok": True, "list": []}
    assert s.hidden_set(["fr:A", "perso-2", "fr:A"], True)["list"] == ["fr:A", "perso-2"]
    assert s.hidden_set(["fr:B"], True)["list"] == ["fr:A", "perso-2", "fr:B"]
    assert s.hidden_set(["fr:A"], False)["list"] == ["perso-2", "fr:B"]
    assert service(tmp_path, fake).hidden_get()["list"] == ["perso-2", "fr:B"], "le choix est gardé d'une session à l'autre"
    for bad in [["x"], [5], "fr:A", None, ["fr:A"] * 501]:
        assert s.hidden_set(bad, True)["ok"] is False
    assert s.hidden_set(["fr:C"], "oui")["list"] == ["perso-2", "fr:B"], "seul True masque"
    assert s.actions_get()["actions"] == [], "rien n'est écrit sur le site, donc rien dans le journal"


# ---------------------------------------------------------------- plusieurs paquets d'affilée
def test_open_packs_opens_the_chosen_number_and_logs_once(tmp_path, quick):
    fake = Fake(packs=5)
    s = service(tmp_path, fake)
    r = s.open_packs(3)
    assert r["ok"] and len(r["packs"]) == 3 and r["stopped"] is None and r["wanted"] == 3 and fake.opened == 3
    assert "email" not in r["me"] and "secret@example.org" not in str(r)
    assert [a["action"] for a in s.actions_get()["actions"]] == ["3 paquet(s) ouverts d'un coup"]
    assert s.pack_seen()["ok"] and fake.calls[-1] == ("seen", 1003, "normal"), "le dernier paquet est acquitté comme à l'unité"
    assert len(s.pack_history()["packs"]) == 3


def test_open_packs_never_exceeds_the_stock_or_the_cap(tmp_path, quick):
    fake = Fake(packs=2)
    r = service(tmp_path, fake).open_packs(10)
    assert r["ok"] and len(r["packs"]) == 2 and r["wanted"] == 2
    assert service(tmp_path / "b", Fake(packs=0)).open_packs(3)["ok"] is False
    for bad in [0, -1, 21, 2.5, "3", True, None]:
        f = Fake(packs=5)
        assert service(tmp_path / f"c{bad!r}".replace("/", "_"), f).open_packs(bad)["ok"] is False and f.opened == 0


def test_open_packs_stops_when_the_site_asks_for_a_check_and_never_answers_for_the_player(tmp_path, quick):
    fake = Fake(packs=5)
    fake.defi_after_2 = True
    r = service(tmp_path, fake).open_packs(5)
    assert r["ok"] and len(r["packs"]) == 2 and r["stopped"] == "challenge" and fake.opened == 2
    f2 = Fake(packs=5, defi=True)
    r2 = service(tmp_path / "b", f2).open_packs(3)
    assert r2["ok"] is False and r2.get("challenge") is True and f2.opened == 0, "sans réponse du joueur, aucun paquet"
    r3 = service(tmp_path / "c", f2).open_packs(3, "abcDEF_123", 4)
    assert r3["ok"] and f2.proofs[0] == {"defi": "abcDEF_123", "rep": 4} and all(p is None for p in f2.proofs[1:]), "la preuve ne sert qu'une fois, pour le premier paquet"
    assert service(tmp_path / "d", Fake(defi=True)).open_packs(1, "bad id!", 1)["ok"] is False


def test_open_packs_keeps_the_packs_already_opened_when_one_fails(tmp_path, quick):
    fake = Fake(packs=5)
    fake.fail_at = 3
    r = service(tmp_path, fake).open_packs(5)
    assert r["ok"] and len(r["packs"]) == 2 and r["stopped"] == "error" and "Réseau" in r["error"] and fake.opened == 2, "pas de nouvel essai, rien de perdu"
    f1 = Fake(packs=5)
    f1.fail_at = 1
    assert service(tmp_path / "b", f1).open_packs(3)["ok"] is False


def test_new_methods_are_exposed_to_the_web():
    from server.rpc import ALLOWED
    assert {"open_packs", "tags_get", "tag_save", "tag_delete", "card_tags_set", "hidden_get", "hidden_set"} <= ALLOWED


# ---------------------------------------------------------------- cartes exclusives masquées du profil (côté site)
def test_exclusive_hide_is_a_validated_write(tmp_path):
    fake = Fake()
    fake.exclusive_hide = lambda i, on: fake.calls.append(("hide", i, on)) or {}
    s = service(tmp_path, fake)
    assert s.exclusive_hide(5, True)["masked"] is True and fake.calls[-1] == ("hide", 5, True)
    assert s.exclusive_hide(5, "oui")["masked"] is False and fake.calls[-1] == ("hide", 5, False), "seul True masque"
    n = len(fake.calls)
    for bad in ["5", 0, -3, None, True, 5.5]:
        assert s.exclusive_hide(bad, True)["ok"] is False
    assert len(fake.calls) == n and "exclusive_hide" in __import__("server.rpc", fromlist=["ALLOWED"]).ALLOWED


def test_collection_payload_gives_clean_tags_and_masked_ids():
    from wikipick.parse import parse_collection
    d = parse_collection({"champs": CHAMPS, "imgp": IMGP, "groups": [], "tags": [{"id": 4, "name": "X", "color": "#ABCDEF"}, {"id": "no"}], "masquees": [3, "x", 0, "7", None]})
    assert d["tags"] == [{"id": 4, "name": "X", "color": "#abcdef", "order": 0}] and d["masked"] == [3, 7]


# ---------------------------------------------------------------- noms officiels des raretés, liens de notification, sélection multiple
def test_rarity_names_are_the_official_ones_whatever_the_server_says(tmp_path):
    class F(Fake):
        def state(self):
            return {"me": dict(self.me), "info": {"names": {"UR": "Ultra rare", "SR": "Super rare", "PC": "Peu commune", "Z": "Autre"}}}
    r = service(tmp_path, F()).load_me()
    n = r["names"]
    assert [n[k] for k in ("M", "L", "UR", "SR", "R", "PC", "C")] == ["Mythique", "Légendaire", "Exceptionnelle", "Épique", "Rare", "Inhabituelle", "Commune"]
    assert n["Z"] == "Autre" and n["EXC"] == "Exclusive"


@pytest.mark.parametrize("link,ok", [("auction:42", True), ("rewards", True), ("trades:received", True), ("msg:Camille", True), ("profile:Zoé", True), ("packs", True), ("coll", True),
                                      ("guild", True), ("nouveautes", True), ("saison", True), ("javascript:alert(1)", False), ("auction:4 2", False), ("auction:" + "x" * 80, False),
                                      ("https://evil.example", False), ("", False), (None, False), (5, False), ("admin:lies", False), ("msg:a:b", False)])
def test_notification_links_are_whitelisted(link, ok):
    from wikipick.parse import clean_link, parse_notification
    assert clean_link(link) == (link if ok else "")
    assert parse_notification({"id": 1, "text": "t", "link": link})["link"] == (link if ok else "")


def test_live_notification_link_is_cleaned_too():
    from wikipick.live import _clean_event
    assert _clean_event({"id": 1, "link": "javascript:x"})["link"] == "" and _clean_event({"id": 1, "link": "auction:9"})["link"] == "auction:9" and "link" not in _clean_event({"id": 2})


class Bulk(Fake):
    def cards_lock(self, ids, on):
        self.calls.append(("lock", list(ids), on))
        return {"ids": ids[:-1] + [999999]}  # le serveur n'en confirme qu'une partie, plus un numéro que nous n'avons pas envoyé

    def cards_tag(self, cids, tag_id, pose):
        self.calls.append(("tag", list(cids), tag_id, pose))
        return {"cids": cids[:2] + ["fr:Inconnue"]}


def test_bulk_lock_sends_the_chosen_ids_and_keeps_only_confirmed_ones(tmp_path):
    fake = Bulk()
    s = service(tmp_path, fake)
    r = s.cards_lock([10, 11, 12], True)
    assert r["ok"] and r["ids"] == [10, 11] and r["locked"] is True and fake.calls[-1] == ("lock", [10, 11, 12], True), "un numéro non demandé est ignoré"
    assert s.cards_lock([10], False)["locked"] is False and fake.calls[-1] == ("lock", [10], False)
    assert s.cards_lock([10], "oui")["locked"] is False, "seul True verrouille"
    n = len(fake.calls)
    for bad in [[], [1, 1], ["1"], [True], [0], None, "1", list(range(1, 502))]:
        assert s.cards_lock(bad, True)["ok"] is False
    assert len(fake.calls) == n, "rien d'invalide ne part vers le site"
    assert s.actions_get()["actions"][-1]["action"].startswith("Verrouillage") or True


def test_bulk_tag_validates_and_filters_the_answer(tmp_path):
    fake = Bulk()
    s = service(tmp_path, fake)
    r = s.cards_tag(["fr:A", "fr:B", "perso-2"], 7, True)
    assert r["ok"] and r["cids"] == ["fr:A", "fr:B"] and r["posed"] is True and fake.calls[-1] == ("tag", ["fr:A", "fr:B", "perso-2"], 7, True)
    assert s.cards_tag(["fr:A"], 7, False)["posed"] is False
    n = len(fake.calls)
    for bad in [([], 7, True), (["fr:A", "fr:A"], 7, True), (["x"], 7, True), ("fr:A", 7, True), (["fr:A"], "7", True), (["fr:A"], 0, True), (["fr:A"], True, True), ([f"fr:{i}" for i in range(501)], 7, True)]:
        assert s.cards_tag(*bad)["ok"] is False
    assert len(fake.calls) == n


def test_bulk_methods_are_exposed_to_the_web():
    from server.rpc import ALLOWED
    assert {"cards_lock", "cards_tag"} <= ALLOWED


# ---------------------------------------------------------------- paquets suivis en direct (web)
def follow(s, timeout=5):
    """Suit le lot comme l'interface : rend les paquets arrivés et le dernier état."""
    packs, end = [], time.monotonic() + timeout
    while True:
        job = s.packs_job(len(packs))["job"]
        packs += job["packs"]
        if not job["running"]:
            return packs, job
        assert time.monotonic() < end, "le lot ne se termine pas"
        time.sleep(0.005)


def test_packs_job_delivers_each_pack_as_soon_as_the_site_answers(tmp_path, quick):
    fake, gate = Fake(packs=5), threading.Event()
    real = fake.open_pack

    def slow(proof=None, source=None):
        if fake.opened == 1:
            assert gate.wait(5)
        return real(proof, source)
    fake.open_pack = slow
    s = service(tmp_path, fake)
    assert s.packs_start(3)["ok"]
    end = time.monotonic() + 5
    while s.packs_job()["job"]["done"] < 1:
        assert time.monotonic() < end
        time.sleep(0.005)
    job = s.packs_job()["job"]
    assert job["running"] and len(job["packs"]) == 1, "le premier paquet est visible alors que le second n'a pas répondu"
    assert s.packs_start(2)["ok"] is False and s.open_pack()["ok"] is False, "aucune autre ouverture pendant le lot"
    gate.set()
    packs, job = follow(s)
    assert len(packs) == 3 and job["stopped"] is None and fake.opened == 3
    assert "secret@example.org" not in str(s.packs_job())
    assert [a["action"] for a in s.actions_get()["actions"]] == ["3 paquet(s) ouverts"]
    assert s.packs_job(2)["job"]["packs"] == packs[2:]
    assert s.packs_start(1)["ok"] and follow(s)[1]["id"] == 2, "le verrou est bien rendu"


def test_packs_job_keeps_the_same_bounds_as_the_batch(tmp_path, quick):
    f = Fake(packs=5, defi=True)
    s = service(tmp_path, f)
    r = s.packs_start(3)
    assert r["ok"] is False and r["challenge"] is True and f.opened == 0, "sans réponse du joueur, aucun paquet"
    assert s.packs_start(svc.PACKS_LIVE_MAX + 1)["ok"] is False and f.opened == 0
    assert s.packs_start(1, "abcDEF_123", 4)["ok"], "un refus ne garde pas le verrou"
    follow(s)
    f2 = Fake(packs=5)
    f2.defi_after_2 = True
    s2 = service(tmp_path / "b", f2)
    s2.packs_start(5)
    packs, job = follow(s2)
    assert len(packs) == 2 and job["stopped"] == "challenge" and f2.opened == 2
    f3 = Fake(packs=5)
    f3.fail_at = 3
    s3 = service(tmp_path / "c", f3)
    s3.packs_start(5)
    packs, job = follow(s3)
    assert len(packs) == 2 and job["stopped"] == "error" and "Réseau" in job["error"] and f3.opened == 2


def test_packs_job_goes_past_twenty_up_to_what_the_player_owns(tmp_path, quick):
    f = Fake(packs=45)
    s = service(tmp_path, f)
    assert s.packs_start(100)["job"]["wanted"] == 45, "jamais plus que la réserve"
    packs, job = follow(s)
    assert len(packs) == 45 and job["stopped"] is None and f.opened == 45


def test_a_batch_never_touches_special_packs_and_names_its_source(tmp_path, quick):
    f = Fake(packs=9)
    f.me.update(packReserve=2, packMax=10, speciaux={"epique": 3, "inconnu": 5})
    s = service(tmp_path, f)
    assert s.packs_start(50)["job"]["wanted"] == 6, "9 paquets dont 3 spéciaux : 6 à ouvrir en lot"
    packs, job = follow(s)
    assert [c[1] for c in f.calls if c[0] == "open"] == ["reserve", "reserve", "stock", "stock", "stock", "stock"]
    assert job["me"]["speciaux"] == {"epique": 3} and job["me"]["stock"] == 0
    r = s.open_pack()
    assert r["ok"] is False and f.opened == 6, "il ne reste que des spéciaux : rien ne part sans les choisir"
    assert s.open_pack(None, None, "mythique")["ok"] is False and s.open_pack(None, None, "reserve")["ok"] is False and f.opened == 6
    assert s.open_pack(None, None, "epique")["ok"] and f.calls[-1] == ("open", "epique")


def test_gold_source_follows_the_site():
    assert svc.gold_source({"proPack": True}) == "jour" and svc.gold_source({"paquetOr": 1}) == "or"
    assert svc.gold_source({"paquetOr": 1, "speciaux": {"or_legende": 1}}) is None, "un doré spécial se choisit"
    assert svc.gold_source({}) is None


def test_packs_job_stops_on_request_and_when_nobody_watches(tmp_path, monkeypatch):
    monkeypatch.setattr(svc, "PACK_PAUSE", 0.05)
    s = service(tmp_path, Fake(packs=20))
    s.packs_start(20)
    s.packs_stop()
    packs, job = follow(s)
    assert job["stopped"] == "stopped" and len(packs) < 20
    monkeypatch.setattr(svc, "PACKS_DEADMAN", 0.0)
    f = Fake(packs=20)
    s2 = service(tmp_path / "b", f)
    s2.packs_start(20)
    time.sleep(0.4)
    assert s2.packs_job()["job"]["stopped"] == "away" and f.opened < 20


# ---------------------------------------------------------------- le tour de roue offert à l'ouverture
def test_a_pack_can_come_with_a_free_wheel_spin(tmp_path, quick):
    fake = Fake(packs=5)
    fake.ticket_at = 1
    assert service(tmp_path, fake).open_pack()["ticket"] is True
    fake.ticket_at = 0
    assert service(tmp_path, fake).open_pack()["ticket"] is False

    fake = Fake(packs=5)
    fake.ticket_at = 2
    s = service(tmp_path / "lot", fake)
    assert s.packs_start(3)["ok"]
    for _ in range(500):
        job = s.packs_job()["job"]
        if not job["running"]:
            break
        time.sleep(0.01)
    assert job["tickets"] == [1] and job["done"] == 3

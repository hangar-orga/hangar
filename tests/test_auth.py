import time
from types import SimpleNamespace

from app import auth


def test_password_roundtrip():
    h = auth.hash_password("correct horse battery")
    assert auth.check_password("correct horse battery", h)
    assert not auth.check_password("wrong", h)


def test_totp_accepts_current_and_blocks_replay():
    secret = auth.totp_new_secret()
    code = auth._hotp(secret, int(time.time() // 30))
    used = auth.totp_check(secret, code)
    assert used is not None
    assert auth.totp_check(secret, code, last_counter=used) is None   # same code twice: rejected
    assert auth.totp_check(secret, "000000x") is None


def test_totp_known_vector():
    # RFC 6238 test secret "12345678901234567890", counter 1 -> 287082 (6 digits of 94287082)
    import base64
    secret = base64.b32encode(b"12345678901234567890").decode()
    assert auth._hotp(secret, 1) == "287082"


def test_client_uses_last_forwarded_hop_not_client_supplied():
    # Pentest 0.3.0: Hinter einem vertrauten Proxy (Loopback) hängt dieser die gesehene Absenderadresse rechts an.
    # _client muss diesen letzten Eintrag nehmen, nicht den ersten (den der Client selbst fälschen kann), sonst
    # ließe sich die Sperre pro Absender mit rotierendem X-Forwarded-For umgehen.
    def req(peer, xff):
        headers = {"x-forwarded-for": xff} if xff is not None else {}
        return SimpleNamespace(client=SimpleNamespace(host=peer),
                               headers=SimpleNamespace(get=lambda k, d="": headers.get(k, d)))

    # vertrauter Proxy (Loopback): der Proxy hängt die echte Absenderadresse hinten an -> die zählt
    assert auth._client(req("127.0.0.1", "1.2.3.4, 203.0.113.9")) == "203.0.113.9"
    # gefälschter einzelner Wert eines direkten (nicht vertrauten) Absenders wird ignoriert
    assert auth._client(req("10.0.0.5", "9.9.9.9")) == "10.0.0.5"
    # ohne Header: der Peer selbst
    assert auth._client(req("127.0.0.1", None)) == "127.0.0.1"


def test_session_signing(tmp_path):
    store = auth.AuthStore(str(tmp_path / "a.json"))
    store.data["user"] = {"name": "admin"}
    tok = store.make_session()
    assert store.check_session(tok)
    assert not store.check_session(tok[:-2] + "xx")
    elev = store.make_elev(["password"])
    assert store.elev_until(elev) > time.time()

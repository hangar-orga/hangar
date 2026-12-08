import time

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


def test_session_signing(tmp_path):
    store = auth.AuthStore(str(tmp_path / "a.json"))
    store.data["user"] = {"name": "admin"}
    tok = store.make_session()
    assert store.check_session(tok)
    assert not store.check_session(tok[:-2] + "xx")
    elev = store.make_elev(["password"])
    assert store.elev_until(elev) > time.time()

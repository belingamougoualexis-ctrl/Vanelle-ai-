from app.security import digest_token, hash_password, new_opaque_token, verify_password


def test_password_hash_verifies_without_storing_plaintext():
    raw = "Correct Horse Battery Staple! 2026"
    encoded = hash_password(raw)
    assert encoded != raw
    assert verify_password(raw, encoded)
    assert not verify_password("incorrect password", encoded)


def test_opaque_token_is_random_and_only_digest_is_persistable():
    first = new_opaque_token()
    second = new_opaque_token()
    assert first != second
    assert digest_token(first) != first
    assert len(digest_token(first)) == 64

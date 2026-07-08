from app.core.security import SecretCipher, hash_password, verify_password


def test_password_hashing_round_trip() -> None:
    hashed = hash_password("ChangeMe123!")
    assert hashed != "ChangeMe123!"
    assert verify_password("ChangeMe123!", hashed)


def test_secret_cipher_round_trip() -> None:
    cipher = SecretCipher()
    encrypted = cipher.encrypt("secret-value")
    assert encrypted != "secret-value"
    assert cipher.decrypt(encrypted) == "secret-value"

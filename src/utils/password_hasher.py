import hashlib
import hmac
import os


class PasswordHasher:
    """Salted password hashing with PBKDF2-SHA256 (NFR-02, C-04). Standard library only.

    Stored format: "pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>".
    Every password gets its own random salt, so two users with the same password
    get different hashes.
    """

    ALGORITHM = "pbkdf2_sha256"
    ITERATIONS = 600_000
    SALT_BYTES = 16

    @classmethod
    def hash(cls, password: str) -> str:
        salt = os.urandom(cls.SALT_BYTES)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, cls.ITERATIONS)
        return f"{cls.ALGORITHM}${cls.ITERATIONS}${salt.hex()}${digest.hex()}"

    @classmethod
    def verify(cls, password: str, stored_hash: str) -> bool:
        try:
            algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
            if algorithm != cls.ALGORITHM:
                return False
            digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                         bytes.fromhex(salt_hex), int(iterations))
        except ValueError:
            return False
        # Constant-time comparison so timing does not reveal how much matched.
        return hmac.compare_digest(digest.hex(), digest_hex)

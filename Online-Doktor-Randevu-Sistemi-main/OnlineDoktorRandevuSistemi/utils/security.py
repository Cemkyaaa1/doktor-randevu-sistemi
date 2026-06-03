"""
Basit şifre hash'leme yardımcıları.

NOT: Bu öğrenci projesi seviyesi güvenliktir — SHA-256 düz hash, salt yok,
yavaşlatma (KDF) yok. Gerçek ürün için:
  * bcrypt / argon2 (salt + yavaş hash) kullanılmalı
  * brute-force saldırılarına karşı tekrar sayısı artırılmalı
Mevcut düz-metin kayıtlardan hash'li kayıtlara geçiş için yeterli bir üst
katman; şifreyi DB dump'ında doğrudan okunur olmaktan çıkarır.
"""
import hashlib


def hash_sifre(sifre: str) -> str:
    """
    Verilen şifreyi SHA-256 ile hashler, 64 karakter hex döner.
    None/boş input'lar için de deterministik string üretir
    (yanlışlıkla bir kayıt açtırmamak için).
    """
    if sifre is None:
        sifre = ""
    if not isinstance(sifre, str):
        sifre = str(sifre)
    return hashlib.sha256(sifre.encode("utf-8")).hexdigest()


def hashli_mi(s) -> bool:
    """
    Bir string zaten SHA-256 hex hash'i mi?
    64 karakter + sadece [0-9a-f] → True. Aksi halde False.
    Migration'da plain vs hashed ayırt etmek için kullanılır.
    """
    if not isinstance(s, str) or len(s) != 64:
        return False
    try:
        int(s, 16)
    except ValueError:
        return False
    return True

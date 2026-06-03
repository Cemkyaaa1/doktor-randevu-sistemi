"""
Kisi - Temel sınıf (Hasta ve Doktor bunu miras alır)
"""


class Kisi:
    """Tüm kişi türleri için ortak temel sınıf."""

    def __init__(self, id=None, ad=""):
        self.id = id
        self.ad = ad

    def __str__(self):
        return f"{self.ad}"

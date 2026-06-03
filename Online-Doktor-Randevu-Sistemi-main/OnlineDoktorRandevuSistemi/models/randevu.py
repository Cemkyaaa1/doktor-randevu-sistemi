"""
Randevu modeli
"""


class Randevu:
    """Randevu nesnesi."""

    def __init__(self, randevu_id=None, tarih="", saat="",
                 doktor=None, hasta=None, durum="aktif"):
        self.randevu_id = randevu_id
        self.tarih = tarih
        self.saat = saat
        self.doktor = doktor
        self.hasta = hasta
        self.durum = durum

    def randevu_olustur(self, sistem):
        """Randevuyu sistem üzerinden oluşturur."""
        if self.hasta is None or self.doktor is None:
            raise ValueError("Randevu için hasta ve doktor atanmalı.")
        return sistem.randevu_olustur(
            self.hasta.hasta_id,
            self.doktor.doktor_id,
            self.tarih,
            self.saat,
        )

    def randevu_iptal(self, sistem):
        """Randevuyu iptal eder."""
        self.durum = "iptal"
        return sistem.randevu_iptal(self.randevu_id)

"""
Hasta sınıfı - Kisi'den türetilmiştir.
"""
from models.kisi import Kisi


class Hasta(Kisi):
    """Hasta modeli."""

    def __init__(self, hasta_id=None, ad="", tc="", telefon=""):
        super().__init__(id=hasta_id, ad=ad)
        self.hasta_id = hasta_id
        self.tc = tc
        self.telefon = telefon

    def randevu_al(self, sistem, doktor_id, tarih, saat):
        """Sistem üzerinden randevu oluşturur."""
        return sistem.randevu_olustur(self.hasta_id, doktor_id, tarih, saat)

    def randevularimi_gor(self, sistem):
        """Hastanın tüm randevularını döndürür."""
        return sistem.hasta_randevulari(self.hasta_id)

    def randevu_iptal(self, sistem, randevu_id):
        """Randevuyu iptal eder."""
        return sistem.randevu_iptal(randevu_id)

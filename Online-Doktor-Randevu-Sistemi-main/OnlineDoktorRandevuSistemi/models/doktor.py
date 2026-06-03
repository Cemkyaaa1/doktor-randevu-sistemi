"""
Doktor sınıfı - Kisi'den türetilmiştir.
"""
from models.kisi import Kisi


class Doktor(Kisi):
    """Doktor modeli."""

    def __init__(self, doktor_id=None, ad="", uzmanlik="",
                 uygun_saatler="", kullanici_adi="", sifre="", foto=""):
        super().__init__(id=doktor_id, ad=ad)
        self.doktor_id = doktor_id
        self.uzmanlik = uzmanlik
        # CSV formatında "09:00,09:30,..."
        self.uygun_saatler = uygun_saatler
        self.kullanici_adi = kullanici_adi or ""
        self.sifre = sifre or ""
        # Göreli dosya yolu: assets/doktorlar/{kullanici_adi}.png
        self.foto = foto or ""

    def saat_listesi(self):
        """CSV uygun_saatler alanını listeye çevirir."""
        return [s.strip() for s in self.uygun_saatler.split(",") if s.strip()]

    def uygunluk_kontrol(self, sistem, tarih, saat):
        """Belirtilen tarih/saatte doktor boş mu?"""
        return sistem.saat_uygun_mu(self.doktor_id, tarih, saat)

    def gunluk_randevulari_gor(self, sistem, tarih):
        """Seçilen tarihe ait tüm randevuları döndürür."""
        return sistem.doktor_gunluk_randevu(self.doktor_id, tarih)

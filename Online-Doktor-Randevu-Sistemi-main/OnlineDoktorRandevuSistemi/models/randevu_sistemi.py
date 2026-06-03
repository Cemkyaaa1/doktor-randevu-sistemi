"""
RandevuSistemi - Tüm iş kurallarını yöneten ana servis.
Hasta/Doktor ekleme, randevu oluşturma, iptal, uygunluk kontrolü vb.
"""
from datetime import datetime, timedelta, time as dtime
from models.hasta import Hasta
from models.doktor import Doktor
from utils.security import hash_sifre, hashli_mi


class RandevuSistemi:
    """Uygulamanın iş mantığı katmanı."""

    TUM_SAATLER = [
        "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
        "13:00", "13:30", "14:00", "14:30", "15:00", "15:30",
        "16:00", "16:30",
    ]

    BRANSLAR = [
        "Dahiliye", "Kardiyoloji", "Ortopedi", "Dermatoloji",
        "Göz Hastalıkları", "Nöroloji", "Psikiyatri", "Kulak Burun Boğaz",
        "Genel Cerrahi", "Öğrenci Psikoloğu",
        "Klinik Psikolog (Zeka Testleri)",
    ]

    def __init__(self, db):
        self.db = db

    # ================= HASTA =================
    def hasta_ekle(self, ad, tc, telefon):
        """Yeni hasta kaydı yapar. Alan doğrulamaları ve TC tekilliği burada."""
        if not ad or not tc or not telefon:
            raise ValueError("Lütfen tüm alanları eksiksiz doldurun.")
        if len(tc) != 11 or not tc.isdigit():
            raise ValueError("TC Kimlik Numarası 11 haneli ve sadece rakam olmalıdır.")
        if len(telefon) < 10:
            raise ValueError("Telefon numarası geçersiz.")

        mevcut = self.db.getir_tek("hastalar", "tc=?", [tc])
        if mevcut:
            raise ValueError("Bu TC Kimlik numarası zaten kayıtlı.")

        return self.db.ekle("hastalar", {
            "ad": ad, "tc": tc, "telefon": telefon,
        })

    def hasta_giris(self, tc, telefon):
        """TC + telefon ile hasta girişi yapar."""
        row = self.db.getir_tek(
            "hastalar", "tc=? AND telefon=?", [tc, telefon]
        )
        if row:
            return Hasta(hasta_id=row[0], ad=row[1], tc=row[2], telefon=row[3])
        return None

    def hasta_getir(self, hasta_id):
        row = self.db.getir_tek("hastalar", "hasta_id=?", [hasta_id])
        if row:
            return Hasta(hasta_id=row[0], ad=row[1], tc=row[2], telefon=row[3])
        return None

    def tum_hastalar(self):
        return self.db.getir("hastalar")

    # ================= DOKTOR =================
    @staticmethod
    def _row_to_doktor(row):
        """doktorlar tablosu satırını Doktor nesnesine çevirir.
        Eski şemalar (4-6 kolon) ve yeni şemalar (7 kolon: +foto) uyumlu."""
        return Doktor(
            doktor_id=row[0],
            ad=row[1],
            uzmanlik=row[2],
            uygun_saatler=row[3],
            kullanici_adi=row[4] if len(row) > 4 else "",
            sifre=row[5] if len(row) > 5 else "",
            foto=row[6] if len(row) > 6 else "",
        )

    def doktor_ekle(self, ad, uzmanlik, uygun_saatler=None,
                    kullanici_adi=None, sifre="doktor123"):
        if not ad or not uzmanlik:
            raise ValueError("Doktor adı ve uzmanlık alanı zorunludur.")
        if uygun_saatler is None:
            uygun_saatler = ",".join(self.TUM_SAATLER)
        if not kullanici_adi:
            # Ad-soyaddan otomatik üret (db_manager'daki mantığı kullanır)
            from database.db_manager import VeritabaniYoneticisi
            kullanici_adi = VeritabaniYoneticisi._kullanici_adi_uret(ad, 0)
        # Şifre DB'ye her zaman hash'li yazılır; zaten hash'liyse aynen geçer
        sifre_final = sifre if hashli_mi(sifre) else hash_sifre(sifre or "")
        return self.db.ekle("doktorlar", {
            "ad": ad, "uzmanlik": uzmanlik,
            "uygun_saatler": uygun_saatler,
            "kullanici_adi": kullanici_adi, "sifre": sifre_final,
        })

    def doktor_sil(self, doktor_id):
        # Doktora bağlı randevuları önce kaldır (FK nedeniyle)
        self.db.sil("randevular", "doktor_id=?", [doktor_id])
        self.db.sil("doktorlar", "doktor_id=?", [doktor_id])

    def doktor_getir(self, doktor_id):
        row = self.db.getir_tek("doktorlar", "doktor_id=?", [doktor_id])
        return self._row_to_doktor(row) if row else None

    def tum_doktorlar(self):
        rows = self.db.getir("doktorlar")
        return [self._row_to_doktor(r) for r in rows]

    def bransa_gore_doktorlar(self, brans):
        rows = self.db.getir("doktorlar", "uzmanlik=?", [brans])
        return [self._row_to_doktor(r) for r in rows]

    def doktor_giris(self, kullanici_adi, sifre):
        """Doktor kullanıcı adı + şifre ile giriş yapar.
        Şifre hash'lenip DB'deki hash ile karşılaştırılır.
        Başarılı ise Doktor nesnesi, değilse None döner."""
        if not kullanici_adi or not sifre:
            return None
        row = self.db.getir_tek(
            "doktorlar",
            "LOWER(kullanici_adi)=? AND sifre=?",
            [kullanici_adi.strip().lower(), hash_sifre(sifre)],
        )
        return self._row_to_doktor(row) if row else None

    # ================= RANDEVU =================
    # Slot'u bloklayan durumlar (çakışma kontrolünde dikkate alınır)
    AKTIF_DURUMLAR = ("aktif", "beklemede")
    # Geçerli tüm durumlar
    TUM_DURUMLAR = ("aktif", "beklemede", "gecti", "iptal")

    def uygun_saatler(self, doktor_id, tarih):
        """
        Doktorun o tarihteki (saat, uygun_mu) listesini döner.
        Dolu olanlar (aktif veya beklemede) elenir.
        """
        doktor = self.doktor_getir(doktor_id)
        if not doktor:
            return []
        tum = doktor.saat_listesi()
        dolu_rows = self.db.sorgu(
            "SELECT saat FROM randevular "
            "WHERE doktor_id=? AND tarih=? "
            "AND durum IN ('aktif','beklemede')",
            [doktor_id, tarih],
        )
        dolu = {d[0] for d in dolu_rows}
        return [(s, s not in dolu) for s in tum]

    def saat_uygun_mu(self, doktor_id, tarih, saat):
        row = self.db.getir_tek(
            "randevular",
            "doktor_id=? AND tarih=? AND saat=? "
            "AND durum IN ('aktif','beklemede')",
            [doktor_id, tarih, saat],
        )
        return row is None

    def randevu_olustur(self, hasta_id, doktor_id, tarih, saat,
                        durum="aktif"):
        """
        İş kuralları: geçmiş tarih yasak + çakışma önleme.
        durum parametresiyle 'aktif' (varsayılan) veya 'beklemede' olarak
        oluşturulabilir; başka bir değer verilirse ValueError.
        """
        if durum not in ("aktif", "beklemede"):
            raise ValueError(
                "Yeni randevu yalnızca 'aktif' veya 'beklemede' "
                "olarak oluşturulabilir.")

        try:
            tarih_obj = datetime.strptime(tarih, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Geçersiz tarih formatı.")

        if tarih_obj < datetime.now().date():
            raise ValueError("Geçmiş tarihe randevu oluşturulamaz.")

        if not self.saat_uygun_mu(doktor_id, tarih, saat):
            raise ValueError(
                "Seçilen saat dolu. Lütfen farklı bir saat deneyin.")

        return self.db.ekle("randevular", {
            "tarih": tarih,
            "saat": saat,
            "doktor_id": doktor_id,
            "hasta_id": hasta_id,
            "durum": durum,
        })

    def randevu_iptal(self, randevu_id):
        """Durum alanını 'iptal' olarak günceller. Saat tekrar boşa düşer."""
        self.db.guncelle("randevular",
                         {"durum": "iptal"},
                         "randevu_id=?",
                         [randevu_id])

    def uygun_saatler_duzenleme(self, doktor_id, tarih, haric_rid):
        """Belirli bir randevuyu (haric_rid) çakışma kontrolünden hariç
        tutarak o doktorun o tarihteki (saat, uygun_mu) listesini döner.
        Randevu taşıma / düzenleme diyaloğunda kullanılır — mevcut slot'un
        kendisi 'dolu' olarak görünmesin diye."""
        doktor = self.doktor_getir(doktor_id)
        if not doktor:
            return []
        tum = doktor.saat_listesi()
        dolu_rows = self.db.sorgu(
            "SELECT saat FROM randevular "
            "WHERE doktor_id=? AND tarih=? "
            "AND durum IN ('aktif','beklemede') "
            "AND randevu_id != ?",
            [doktor_id, tarih, haric_rid],
        )
        dolu = {d[0] for d in dolu_rows}
        return [(s, s not in dolu) for s in tum]

    def randevu_tasi(self, randevu_id, yeni_tarih, yeni_saat):
        """Randevuyu yeni tarih+saate taşır (reschedule).
        Kurallar:
          * randevu_id mevcut olmalı
          * durum aktif veya beklemede olmalı (iptal/gecti taşınamaz)
          * yeni tarih geçmiş olamaz
          * yeni slot başka bir aktif/beklemede randevu ile çakışmamalı
            (kendisi hariç)
        Başarılıysa hatırlatma flag'lerini sıfırlar (yeni saate göre tekrar
        hatırlat) ve doğrudan UPDATE ile randevu_id'yi korur."""
        row = self.db.getir_tek(
            "randevular", "randevu_id=?", [randevu_id])
        if not row:
            raise ValueError("Randevu bulunamadı.")
        # randevular kolon sırası: rid, tarih, saat, doktor_id, hasta_id, durum
        doktor_id = row[3]
        durum = row[5]

        if durum not in ("aktif", "beklemede"):
            raise ValueError(
                f"'{durum}' durumundaki bir randevu taşınamaz.")

        try:
            yeni_tarih_obj = datetime.strptime(
                yeni_tarih, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Geçersiz tarih formatı.")
        if yeni_tarih_obj < datetime.now().date():
            raise ValueError("Geçmiş tarihe taşınamaz.")

        # Çakışma kontrolü — kendisi hariç
        c = self.db.cursor()
        c.execute(
            "SELECT 1 FROM randevular "
            "WHERE doktor_id=? AND tarih=? AND saat=? "
            "AND durum IN ('aktif','beklemede') "
            "AND randevu_id != ?",
            [doktor_id, yeni_tarih, yeni_saat, randevu_id],
        )
        if c.fetchone():
            raise ValueError(
                "Yeni slot dolu. Lütfen farklı bir saat seçin.")

        # UPDATE — hatırlatma flag'lerini de sıfırla
        self.db.guncelle(
            "randevular",
            {
                "tarih": yeni_tarih,
                "saat": yeni_saat,
                "hatirlatma_1gun_gosterildi": 0,
                "hatirlatma_1saat_gosterildi": 0,
            },
            "randevu_id=?",
            [randevu_id],
        )

    def randevu_durum_guncelle(self, randevu_id, yeni_durum):
        """
        Randevunun durumunu elle değiştirir (admin akışı için).
        İş kuralı: 'iptal' olmuş bir randevu tekrar 'aktif'/'beklemede'
        yapılamaz — ValueError fırlatır.
        """
        if yeni_durum not in self.TUM_DURUMLAR:
            raise ValueError(f"Geçersiz durum: {yeni_durum}")
        row = self.db.getir_tek(
            "randevular", "randevu_id=?", [randevu_id])
        if not row:
            raise ValueError("Randevu bulunamadı.")
        mevcut = row[5]
        if mevcut == "iptal" and yeni_durum in ("aktif", "beklemede"):
            raise ValueError(
                "İptal edilmiş bir randevu tekrar aktifleştirilemez.")
        self.db.guncelle(
            "randevular", {"durum": yeni_durum},
            "randevu_id=?", [randevu_id])

    def gecmis_randevulari_guncelle(self):
        """Tarihi+saati geçmiş 'aktif' veya 'beklemede' randevuları
        'gecti' olarak işaretler. Her liste sorgusundan önce çağrılır."""
        simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
        c = self.db.cursor()
        c.execute(
            """
            UPDATE randevular
            SET durum='gecti'
            WHERE durum IN ('aktif','beklemede')
              AND (tarih || ' ' || saat) < ?
            """,
            [simdi],
        )
        self.db.conn.commit()

    def hasta_randevulari(self, hasta_id):
        self.gecmis_randevulari_guncelle()
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat, d.ad, d.uzmanlik, r.durum
            FROM randevular r
            JOIN doktorlar d ON r.doktor_id = d.doktor_id
            WHERE r.hasta_id = ?
            ORDER BY r.tarih DESC, r.saat DESC
        """
        return self.db.sorgu(sql, [hasta_id])

    def doktor_gunluk_randevu(self, doktor_id, tarih):
        self.gecmis_randevulari_guncelle()
        sql = """
            SELECT r.randevu_id, r.saat, h.ad, h.tc, h.telefon, r.durum
            FROM randevular r
            JOIN hastalar h ON r.hasta_id = h.hasta_id
            WHERE r.doktor_id = ? AND r.tarih = ?
            ORDER BY r.saat ASC
        """
        return self.db.sorgu(sql, [doktor_id, tarih])

    def tum_randevular(self):
        self.gecmis_randevulari_guncelle()
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat,
                   d.ad, d.uzmanlik,
                   h.ad, h.tc, r.durum
            FROM randevular r
            JOIN doktorlar d ON r.doktor_id = d.doktor_id
            JOIN hastalar h ON r.hasta_id = h.hasta_id
            ORDER BY r.tarih DESC, r.saat DESC
        """
        return self.db.sorgu(sql)

    def gunluk_rapor(self, tarih):
        self.gecmis_randevulari_guncelle()
        sql = """
            SELECT r.tarih, r.saat, d.ad, d.uzmanlik, h.ad, r.durum
            FROM randevular r
            JOIN doktorlar d ON r.doktor_id = d.doktor_id
            JOIN hastalar h  ON r.hasta_id  = h.hasta_id
            WHERE r.tarih = ?
            ORDER BY r.saat ASC
        """
        return self.db.sorgu(sql, [tarih])

    # ================= FİLTRELEME YARDIMCILARI =================
    def en_erken_randevu_hepsi(self, doktorlar, gun_sayisi=14):
        """
        Verilen Doktor listesinin her biri için önümüzdeki gun_sayisi gün
        içindeki en erken uygun (tarih, saat) slot'unu hesaplar.
        Dönüş: {doktor_id: (tarih_str, saat_str) | None}.
        Tek DB sorgusu + in-memory grouping ile O(n·m) çalışır.
        """
        if not doktorlar:
            return {}
        ids = [d.doktor_id for d in doktorlar]
        now = datetime.now()
        bugun_saat = now.time()

        # Tüm meşgul slotları tek seferde çek
        ph = ",".join("?" for _ in ids)
        rows = self.db.sorgu(
            f"SELECT doktor_id, tarih, saat FROM randevular "
            f"WHERE doktor_id IN ({ph}) "
            f"AND durum IN ('aktif','beklemede')",
            ids,
        )
        dolu_map = {}  # (doktor_id, tarih) -> set(saat)
        for did, tarih, saat in rows:
            dolu_map.setdefault((did, tarih), set()).add(saat)

        sonuc = {}
        for d in doktorlar:
            saatler = d.saat_listesi()
            en_erken = None
            if saatler:
                for offset in range(gun_sayisi):
                    tarih_dt = (now + timedelta(days=offset)).date()
                    tarih_str = tarih_dt.strftime("%Y-%m-%d")
                    dolu = dolu_map.get((d.doktor_id, tarih_str), set())
                    for s in saatler:
                        if offset == 0:
                            try:
                                s_t = datetime.strptime(s, "%H:%M").time()
                            except ValueError:
                                continue
                            if s_t <= bugun_saat:
                                continue
                        if s not in dolu:
                            en_erken = (tarih_str, s)
                            break
                    if en_erken:
                        break
            sonuc[d.doktor_id] = en_erken
        return sonuc

    # ================= FAVORİLER =================
    def favori_mi(self, hasta_id, doktor_id):
        """Belirli bir doktor, bu hasta tarafından favorilere alındı mı?"""
        row = self.db.getir_tek(
            "favoriler",
            "hasta_id=? AND doktor_id=?",
            [hasta_id, doktor_id],
        )
        return row is not None

    def favoriye_ekle(self, hasta_id, doktor_id):
        """Favori olarak ekler. Zaten ekliyse ValueError fırlatır."""
        if self.favori_mi(hasta_id, doktor_id):
            raise ValueError("Bu doktor zaten favorilerinizde.")
        return self.db.ekle("favoriler", {
            "hasta_id": hasta_id,
            "doktor_id": doktor_id,
        })

    def favoriden_cikar(self, hasta_id, doktor_id):
        """Favoriden siler (no-op if not exists)."""
        self.db.sil(
            "favoriler",
            "hasta_id=? AND doktor_id=?",
            [hasta_id, doktor_id],
        )

    def hasta_favorileri(self, hasta_id):
        """Hastanın favori doktorlarını Doktor nesneleri listesi olarak döner.
        En yeni favori ilk sırada."""
        sql = """
            SELECT d.doktor_id, d.ad, d.uzmanlik, d.uygun_saatler,
                   d.kullanici_adi, d.sifre, d.foto
            FROM favoriler f
            JOIN doktorlar d ON f.doktor_id = d.doktor_id
            WHERE f.hasta_id = ?
            ORDER BY f.favori_id DESC
        """
        rows = self.db.sorgu(sql, [hasta_id])
        return [self._row_to_doktor(r) for r in rows]

    def hasta_favori_idleri(self, hasta_id):
        """Sadece favori doktor id seti (kart render'ında fast lookup için)."""
        rows = self.db.sorgu(
            "SELECT doktor_id FROM favoriler WHERE hasta_id=?",
            [hasta_id],
        )
        return {r[0] for r in rows}

    # ================= HATIRLATMALAR =================
    def yaklasan_hatirlatmalar(self, hasta_id):
        """
        Hasta için henüz gösterilmemiş yaklaşan randevu hatırlatmalarını döner.
        Dönüş: [(randevu_id, tarih, saat, doktor_ad, brans, tip), ...]
        tip: "1gun" | "1saat"

        Kurallar:
        - Yalnızca durum='aktif' randevular kontrol edilir
        - Geçmiş randevular atlanır
        - 0 < delta <= 1 saat  → "1saat" (hatirlatma_1saat_gosterildi=0 ise)
        - 1 saat < delta <= 24 saat → "1gun" (hatirlatma_1gun_gosterildi=0 ise)
        """
        now = datetime.now()
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat, d.ad, d.uzmanlik,
                   r.hatirlatma_1gun_gosterildi,
                   r.hatirlatma_1saat_gosterildi
            FROM randevular r
            JOIN doktorlar d ON r.doktor_id = d.doktor_id
            WHERE r.hasta_id = ? AND r.durum = 'aktif'
            ORDER BY r.tarih ASC, r.saat ASC
        """
        rows = self.db.sorgu(sql, [hasta_id])

        hatirlatmalar = []
        for rid, tarih, saat, dad, dbr, h1g, h1s in rows:
            try:
                dt = datetime.strptime(f"{tarih} {saat}", "%Y-%m-%d %H:%M")
            except ValueError:
                continue
            delta = dt - now
            if delta <= timedelta(0):
                continue  # geçmiş
            if delta <= timedelta(hours=1):
                if not h1s:
                    hatirlatmalar.append(
                        (rid, tarih, saat, dad, dbr, "1saat"))
            elif delta <= timedelta(days=1):
                if not h1g:
                    hatirlatmalar.append(
                        (rid, tarih, saat, dad, dbr, "1gun"))
        return hatirlatmalar

    def hatirlatma_isaretle(self, randevu_id, tip):
        """Verilen randevuda ilgili hatırlatma flag'ini 1 yapar."""
        if tip == "1gun":
            kolon = "hatirlatma_1gun_gosterildi"
        elif tip == "1saat":
            kolon = "hatirlatma_1saat_gosterildi"
        else:
            return
        c = self.db.cursor()
        c.execute(
            f"UPDATE randevular SET {kolon}=1 WHERE randevu_id=?",
            [randevu_id],
        )
        self.db.conn.commit()

    # ================= DOKTOR PANELİ — YARDIMCI SORGULAR =================
    def doktor_son_hastalar(self, doktor_id, limit=5):
        """Doktorun son N farklı hastası — en yeni randevu tarihine göre.
        Dönüş: [(randevu_id, tarih, saat, hasta_id, hasta_ad, telefon, durum), ...]"""
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat,
                   h.hasta_id, h.ad, h.telefon, r.durum
            FROM randevular r
            JOIN hastalar h ON r.hasta_id = h.hasta_id
            WHERE r.doktor_id = ?
              AND r.randevu_id IN (
                  SELECT MAX(randevu_id) FROM randevular
                  WHERE doktor_id = ? GROUP BY hasta_id
              )
            ORDER BY r.randevu_id DESC
            LIMIT ?
        """
        return self.db.sorgu(sql, [doktor_id, doktor_id, limit])

    def doktor_yaklasan_randevular(self, doktor_id, limit=5):
        """Şu andan sonraki aktif/beklemede ilk N randevu (kronolojik).
        Dönüş: [(randevu_id, tarih, saat, hasta_ad, telefon, durum), ...]"""
        self.gecmis_randevulari_guncelle()
        simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat,
                   h.ad, h.telefon, r.durum
            FROM randevular r
            JOIN hastalar h ON r.hasta_id = h.hasta_id
            WHERE r.doktor_id = ?
              AND r.durum IN ('aktif', 'beklemede')
              AND (r.tarih || ' ' || r.saat) >= ?
            ORDER BY r.tarih ASC, r.saat ASC
            LIMIT ?
        """
        return self.db.sorgu(sql, [doktor_id, simdi, limit])

    # ================= ADMIN / DASHBOARD ANALİTİK =================
    def istatistikler(self):
        """Dashboard için temel sayılar — tek sözlük döner."""
        db = self.db
        bugun = datetime.now().strftime("%Y-%m-%d")
        return {
            "toplam_hasta":      db.sorgu("SELECT COUNT(*) FROM hastalar")[0][0],
            "toplam_doktor":     db.sorgu("SELECT COUNT(*) FROM doktorlar")[0][0],
            "toplam_randevu":    db.sorgu("SELECT COUNT(*) FROM randevular")[0][0],
            "aktif_randevu":     db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE durum='aktif'")[0][0],
            "beklemede_randevu": db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE durum='beklemede'")[0][0],
            "gecti_randevu":     db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE durum='gecti'")[0][0],
            "iptal_randevu":     db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE durum='iptal'")[0][0],
            "bugun_randevu":     db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE tarih=?",
                [bugun])[0][0],
        }

    def iptal_orani(self):
        """İptal edilen randevuların toplam içindeki oranı (0.0-1.0)."""
        db = self.db
        toplam = db.sorgu("SELECT COUNT(*) FROM randevular")[0][0]
        if toplam == 0:
            return 0.0
        iptal = db.sorgu(
            "SELECT COUNT(*) FROM randevular WHERE durum='iptal'")[0][0]
        return iptal / toplam

    def en_cok_randevu_alan_doktorlar(self, limit=5):
        """[(ad, uzmanlik, sayi), ...] en yüksek sayıya göre."""
        sql = """
            SELECT d.ad, d.uzmanlik, COUNT(r.randevu_id) AS n
            FROM doktorlar d
            LEFT JOIN randevular r ON d.doktor_id = r.doktor_id
            GROUP BY d.doktor_id
            ORDER BY n DESC, d.ad ASC
            LIMIT ?
        """
        return self.db.sorgu(sql, [limit])

    def en_yogun_branslar(self, limit=6):
        """[(uzmanlik, sayi), ...] en yoğun branşlar."""
        sql = """
            SELECT d.uzmanlik, COUNT(r.randevu_id) AS n
            FROM doktorlar d
            LEFT JOIN randevular r ON d.doktor_id = r.doktor_id
            GROUP BY d.uzmanlik
            ORDER BY n DESC, d.uzmanlik ASC
            LIMIT ?
        """
        return self.db.sorgu(sql, [limit])

    def en_yogun_gun(self):
        """En çok randevu olan gün (tarih, sayi) veya None."""
        sql = """
            SELECT tarih, COUNT(*) AS n
            FROM randevular
            GROUP BY tarih
            ORDER BY n DESC, tarih DESC
            LIMIT 1
        """
        rows = self.db.sorgu(sql)
        return rows[0] if rows else None

    def son_eklenen_hastalar(self, limit=5):
        """[(hasta_id, ad, tc, telefon), ...] en yeni kayıt ilk."""
        return self.db.sorgu(
            "SELECT hasta_id, ad, tc, telefon FROM hastalar "
            "ORDER BY hasta_id DESC LIMIT ?",
            [limit],
        )

    def son_randevular(self, limit=5):
        """[(rid, tarih, saat, d_ad, d_uz, h_ad, durum), ...]"""
        sql = """
            SELECT r.randevu_id, r.tarih, r.saat,
                   d.ad, d.uzmanlik, h.ad, r.durum
            FROM randevular r
            JOIN doktorlar d ON r.doktor_id = d.doktor_id
            JOIN hastalar h  ON r.hasta_id  = h.hasta_id
            ORDER BY r.randevu_id DESC
            LIMIT ?
        """
        return self.db.sorgu(sql, [limit])

    def son_7_gun_randevu_hareketi(self):
        """[(tarih_str, sayi), ...] 6 gün önceden bugüne (kronolojik)."""
        now = datetime.now().date()
        sonuc = []
        for offset in range(6, -1, -1):
            t = (now - timedelta(days=offset))
            t_str = t.strftime("%Y-%m-%d")
            n = self.db.sorgu(
                "SELECT COUNT(*) FROM randevular WHERE tarih=?",
                [t_str],
            )[0][0]
            sonuc.append((t_str, n))
        return sonuc

    # ================= ADMIN =================
    def admin_giris(self, kullanici_adi, sifre):
        """Admin girişi — şifre hash'lenip DB'deki hash ile karşılaştırılır."""
        if not kullanici_adi or not sifre:
            return False
        row = self.db.getir_tek(
            "admin",
            "kullanici_adi=? AND sifre=?",
            [kullanici_adi, hash_sifre(sifre)],
        )
        return row is not None

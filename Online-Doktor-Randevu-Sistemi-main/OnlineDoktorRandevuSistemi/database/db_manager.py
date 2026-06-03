"""
VeritabaniYoneticisi
SQLite bağlantısı, tablo oluşturma, migration ve temel CRUD işlemleri
"""
import random
import sqlite3
from datetime import datetime, timedelta

from utils.security import hash_sifre, hashli_mi


# ============================================================
# Rastgele hasta üretimi için Türkçe isim havuzları
# ============================================================
_TR_ADLAR = [
    # Erkek isimleri
    "Ahmet", "Mehmet", "Mustafa", "Ali", "Hasan", "Hüseyin", "İbrahim",
    "İsmail", "Ömer", "Osman", "Yusuf", "Murat", "Emre", "Burak", "Can",
    "Cem", "Serkan", "Tolga", "Oğuz", "Kerem", "Deniz", "Ekrem", "Kaan",
    "Koray", "Levent", "Mert", "Onur", "Selim", "Taner", "Tarık", "Uğur",
    "Yiğit", "Erdem", "Batuhan", "Arda", "Eren", "Furkan", "Sinan",
    "Volkan", "Barış", "Cenk", "Efe", "Berk", "Doruk", "Kaya",
    # Kadın isimleri
    "Ayşe", "Fatma", "Hatice", "Zeynep", "Emine", "Hacer", "Meryem",
    "Selma", "Sevgi", "Sibel", "Şeyma", "Tuğçe", "Yasemin", "Yeliz",
    "Zehra", "Aslı", "Belgin", "Canan", "Defne", "Ece", "Elif", "Esra",
    "Fulya", "Gamze", "Gizem", "Hande", "İpek", "Kübra", "Lale", "Merve",
    "Nazlı", "Neslihan", "Özge", "Pelin", "Pınar", "Selin", "Seda",
    "Selen", "Tuba", "Duygu", "Melis", "Nil", "Eda", "Ceren", "Beril",
]

_TR_SOYADLAR = [
    "Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Yıldırım",
    "Öztürk", "Aydın", "Özdemir", "Arslan", "Doğan", "Kılıç", "Aslan",
    "Çetin", "Kara", "Koç", "Kurt", "Özkan", "Şimşek", "Polat",
    "Erdoğan", "Taş", "Aksoy", "Güneş", "Bulut", "Keskin", "Tekin",
    "Korkmaz", "Erdem", "Acar", "Duman", "Güler", "Eren", "Avcı",
    "Çakır", "Güven", "Yavuz", "Pekcan", "Yalçın", "Özer", "Can",
    "Boz", "Öz", "Yüksel", "Gül", "Sezer", "Türk", "Tunç", "Bayram",
    "Uçar", "Kocaman", "Tuna", "Kartal", "Sarı", "Aksu",
]

_TEL_KODLARI = [
    "0530", "0531", "0532", "0533", "0534", "0535", "0536", "0537",
    "0538", "0539",
    "0541", "0542", "0543", "0544", "0545", "0546",
    "0551", "0552", "0553", "0554", "0555",
]


class VeritabaniYoneticisi:
    """SQLite veritabanı yönetici sınıfı."""

    def __init__(self, db_path="hastane.db"):
        self.db_path = db_path
        self.conn: sqlite3.Connection = self.baglan()

    # --- Bağlantı ---
    def baglan(self) -> sqlite3.Connection:
        """SQLite bağlantısını açar. Foreign key desteğini etkinleştirir."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        return self.conn

    def cursor(self):
        return self.conn.cursor()

    def kapat(self):
        if self.conn:
            self.conn.close()

    # --- Tablolar ---
    def olustur_tablolari(self):
        """Gerekli tabloları oluşturur (eğer yoksa) ve şema migration uygular."""
        c = self.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS hastalar (
                hasta_id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad       TEXT NOT NULL,
                tc       TEXT NOT NULL UNIQUE,
                telefon  TEXT NOT NULL
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS doktorlar (
                doktor_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                ad             TEXT NOT NULL,
                uzmanlik       TEXT NOT NULL,
                uygun_saatler  TEXT NOT NULL,
                kullanici_adi  TEXT,
                sifre          TEXT,
                foto           TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS randevular (
                randevu_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarih      TEXT NOT NULL,
                saat       TEXT NOT NULL,
                doktor_id  INTEGER NOT NULL,
                hasta_id   INTEGER NOT NULL,
                durum      TEXT NOT NULL DEFAULT 'aktif',
                hatirlatma_1gun_gosterildi  INTEGER NOT NULL DEFAULT 0,
                hatirlatma_1saat_gosterildi INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (doktor_id) REFERENCES doktorlar(doktor_id),
                FOREIGN KEY (hasta_id)  REFERENCES hastalar(hasta_id)
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS admin (
                admin_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_adi  TEXT NOT NULL UNIQUE,
                sifre          TEXT NOT NULL
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS favoriler (
                favori_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                hasta_id   INTEGER NOT NULL,
                doktor_id  INTEGER NOT NULL,
                UNIQUE(hasta_id, doktor_id),
                FOREIGN KEY (hasta_id)  REFERENCES hastalar(hasta_id),
                FOREIGN KEY (doktor_id) REFERENCES doktorlar(doktor_id)
            )
        """)

        self.conn.commit()
        # Eski DB varsa yeni kolonları ekle (migration)
        self._migrate_doktor_kullanici()
        self._migrate_randevu_hatirlatma()
        self._migrate_doktor_foto()
        # Düz metin şifreleri hash'e çevir (şema migration'larından sonra)
        self._migrate_sifreleri_hashle()

    def _migrate_doktor_kullanici(self):
        """Önceki sürümlerden kalma doktorlar tablosuna
        kullanici_adi ve sifre kolonlarını ekler."""
        c = self.cursor()
        c.execute("PRAGMA table_info(doktorlar)")
        mevcut = {row[1] for row in c.fetchall()}
        if "kullanici_adi" not in mevcut:
            c.execute("ALTER TABLE doktorlar ADD COLUMN kullanici_adi TEXT")
        if "sifre" not in mevcut:
            c.execute("ALTER TABLE doktorlar ADD COLUMN sifre TEXT")
        self.conn.commit()

    def _migrate_doktor_foto(self):
        """doktorlar tablosuna foto kolonunu ekler (eski DB'lerde yoksa)."""
        c = self.cursor()
        c.execute("PRAGMA table_info(doktorlar)")
        mevcut = {row[1] for row in c.fetchall()}
        if "foto" not in mevcut:
            c.execute("ALTER TABLE doktorlar ADD COLUMN foto TEXT")
        self.conn.commit()

    def _migrate_randevu_hatirlatma(self):
        """randevular tablosuna hatırlatma flag kolonlarını ekler
        (eski DB'lerde yoksa)."""
        c = self.cursor()
        c.execute("PRAGMA table_info(randevular)")
        mevcut = {row[1] for row in c.fetchall()}
        if "hatirlatma_1gun_gosterildi" not in mevcut:
            c.execute(
                "ALTER TABLE randevular ADD COLUMN "
                "hatirlatma_1gun_gosterildi INTEGER NOT NULL DEFAULT 0"
            )
        if "hatirlatma_1saat_gosterildi" not in mevcut:
            c.execute(
                "ALTER TABLE randevular ADD COLUMN "
                "hatirlatma_1saat_gosterildi INTEGER NOT NULL DEFAULT 0"
            )
        self.conn.commit()

    def _migrate_sifreleri_hashle(self):
        """admin ve doktorlar tablolarındaki düz-metin şifreleri
        SHA-256 hash'e çevirir. İdempotent: zaten hash'li (64-hex) kayıtları
        atlayarak tekrar çalıştırmada NO-OP olur."""
        c = self.cursor()

        # Admin tablosu
        c.execute("SELECT admin_id, sifre FROM admin")
        for admin_id, sifre in c.fetchall():
            if sifre and not hashli_mi(sifre):
                c.execute(
                    "UPDATE admin SET sifre=? WHERE admin_id=?",
                    [hash_sifre(sifre), admin_id],
                )

        # Doktorlar tablosu (boş/NULL şifreler atlanır)
        c.execute(
            "SELECT doktor_id, sifre FROM doktorlar "
            "WHERE sifre IS NOT NULL AND sifre != ''"
        )
        for doktor_id, sifre in c.fetchall():
            if not hashli_mi(sifre):
                c.execute(
                    "UPDATE doktorlar SET sifre=? WHERE doktor_id=?",
                    [hash_sifre(sifre), doktor_id],
                )

        self.conn.commit()

    # --- Örnek Veri ---
    def ornek_veri_ekle(self):
        """Uygulama ilk açıldığında örnek admin ve doktorları yükler.
        Kullanıcı adı ve şifre alanı boş olan eski doktorlara da otomatik
        kullanıcı adı üretir (ad-soyaddan) ve demo şifre (doktor123) atar."""
        c = self.cursor()

        # Admin hesabı — şifre SHA-256 hash olarak saklanır
        c.execute("SELECT COUNT(*) FROM admin")
        if c.fetchone()[0] == 0:
            c.execute(
                "INSERT INTO admin (kullanici_adi, sifre) VALUES (?, ?)",
                ("admin", hash_sifre("admin123")),
            )

        # Örnek doktor kadrosu
        c.execute("SELECT COUNT(*) FROM doktorlar")
        if c.fetchone()[0] == 0:
            saatler = ",".join([
                "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
                "13:00", "13:30", "14:00", "14:30", "15:00", "15:30",
                "16:00", "16:30",
            ])
            ornek_doktorlar = [
                # (ad, uzmanlik, kullanici_adi, sifre)
                ("Dr. Ayşe Kaya",      "Dahiliye",            "ayse.kaya",      "doktor123"),
                ("Dr. Mehmet Yılmaz",  "Kardiyoloji",         "mehmet.yilmaz",  "doktor123"),
                ("Dr. Fatma Demir",    "Dermatoloji",         "fatma.demir",    "doktor123"),
                ("Dr. Ali Çelik",      "Ortopedi",            "ali.celik",      "doktor123"),
                ("Dr. Zeynep Şahin",   "Göz Hastalıkları",    "zeynep.sahin",   "doktor123"),
                ("Dr. Hasan Arslan",   "Nöroloji",            "hasan.arslan",   "doktor123"),
                ("Dr. Elif Yıldız",    "Psikiyatri",          "elif.yildiz",    "doktor123"),
                ("Dr. Mustafa Koç",    "Kulak Burun Boğaz",   "mustafa.koc",    "doktor123"),
                ("Dr. Selin Aydın",    "Kardiyoloji",         "selin.aydin",    "doktor123"),
                ("Dr. Emre Doğan",     "Dahiliye",            "emre.dogan",     "doktor123"),
                ("Dr. Canan Polat",    "Dermatoloji",         "canan.polat",    "doktor123"),
                ("Dr. Burak Özdemir",  "Ortopedi",            "burak.ozdemir",  "doktor123"),
                ("Dr. Dença Diktaş",   "Genel Cerrahi",       "denca.diktas",   "doktor123"),
                ("Dr. Erdem Yücesan",  "Öğrenci Psikoloğu",   "erdem.yucesan",  "doktor123"),
            ]
            c.executemany(
                "INSERT INTO doktorlar "
                "(ad, uzmanlik, uygun_saatler, kullanici_adi, sifre) "
                "VALUES (?, ?, ?, ?, ?)",
                [(ad, uz, saatler, kul, hash_sifre(sif))
                 for (ad, uz, kul, sif) in ornek_doktorlar],
            )
        else:
            # Eski DB'de kullanıcı adı/şifresi olmayan doktorlara üret
            c.execute(
                "SELECT doktor_id, ad FROM doktorlar "
                "WHERE kullanici_adi IS NULL OR kullanici_adi = ''"
            )
            eksikler = c.fetchall()
            for doktor_id, ad in eksikler:
                kul = self._kullanici_adi_uret(ad, doktor_id)
                c.execute(
                    "UPDATE doktorlar SET kullanici_adi=?, sifre=? "
                    "WHERE doktor_id=?",
                    [kul, hash_sifre("doktor123"), doktor_id],
                )

        # Yeni eklenen doktorlar — mevcut DB'lerde de oluşsun
        saatler_def = ",".join([
            "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
            "13:00", "13:30", "14:00", "14:30", "15:00", "15:30",
            "16:00", "16:30",
        ])
        yeni_doktorlar = [
            ("Dr. Dença Diktaş",    "Genel Cerrahi",                    "denca.diktas",    "doktor123"),
            ("Dr. Erdem Yücesan",   "Öğrenci Psikoloğu",                "erdem.yucesan",   "doktor123"),
            ("Dr. Beytullah Özen",  "Aşk Doktoru",                      "beytullah.ozen",  "doktor123"),
            ("Dr. Cem Kaya",        "Klinik Psikolog (Zeka Testleri)",  "cem.kaya",        "doktor123"),
        ]
        for ad, uz, kul, sif in yeni_doktorlar:
            c.execute(
                "SELECT 1 FROM doktorlar WHERE kullanici_adi=?", [kul])
            if c.fetchone() is None:
                c.execute(
                    "INSERT INTO doktorlar "
                    "(ad, uzmanlik, uygun_saatler, kullanici_adi, sifre) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [ad, uz, saatler_def, kul, hash_sifre(sif)],
                )

        # Foto path'lerini kullanıcı adından türet (tüm doktorlar için)
        # assets/doktorlar/{kullanici_adi}.png — dosya fiziksel olarak
        # yoksa UI tarafında fallback (initials) devreye girer.
        c.execute(
            "SELECT doktor_id, kullanici_adi FROM doktorlar "
            "WHERE (foto IS NULL OR foto = '') "
            "AND kullanici_adi IS NOT NULL AND kullanici_adi != ''"
        )
        for did, kul in c.fetchall():
            foto_path = f"assets/doktorlar/{kul}.png"
            c.execute(
                "UPDATE doktorlar SET foto=? WHERE doktor_id=?",
                [foto_path, did],
            )

        # --- Örnek hasta kadrosu (yalnızca tablo boşsa tamamı eklenir) ---
        c.execute("SELECT COUNT(*) FROM hastalar")
        if c.fetchone()[0] == 0:
            ornek_hastalar = [
                # Kolay test hesabı
                ("Ata Ersoy",       "1",           "1"),
                # Gerçekçi sahte hastalar
                ("Ahmet Yıldız",    "12345678901", "05321234567"),
                ("Mehmet Kara",     "12345678902", "05332345678"),
                ("Ayşe Güneş",      "12345678903", "05343456789"),
                ("Fatma Çetin",     "12345678904", "05354567890"),
                ("Ali Demir",       "12345678905", "05365678901"),
                ("Zeynep Öztürk",   "12345678906", "05376789012"),
                ("Selin Aksoy",     "12345678907", "05387890123"),
                ("Burak Yavuz",     "12345678908", "05398901234"),
                ("Elif Korkmaz",    "12345678909", "05309012345"),
                ("Mert Aydın",      "12345678910", "05310123456"),
            ]
            c.executemany(
                "INSERT INTO hastalar (ad, tc, telefon) VALUES (?, ?, ?)",
                ornek_hastalar,
            )
        else:
            # Tablo doluysa bile Ata Ersoy kolay giriş hesabı yoksa ekle
            c.execute("SELECT 1 FROM hastalar WHERE tc=?", ["1"])
            if c.fetchone() is None:
                c.execute(
                    "INSERT INTO hastalar (ad, tc, telefon) VALUES (?, ?, ?)",
                    ("Ata Ersoy", "1", "1"),
                )

        # --- Hasta sayısını 70'e yükselt (idempotent bulk boost) ---
        self._ornek_hasta_bulk_ekle(c, hedef=70)

        # --- Rastgele örnek randevular (70 hasta için hedef yükseltildi) ---
        self._ornek_randevu_ekle(c)

        self.conn.commit()

    def _ornek_hasta_bulk_ekle(self, c, hedef=70):
        """
        Rastgele Türkçe isimli hastaları hedef sayıya tamamlar.
        İdempotent: mevcut hasta sayısı hedef'ten az ise fark kadar üretir,
        eşit/fazla ise no-op. TC uniq'liği hem in-memory set hem DB UNIQUE
        constraint ile garantili.
        """
        c.execute("SELECT COUNT(*) FROM hastalar")
        mevcut = c.fetchone()[0]
        if mevcut >= hedef:
            return
        eksik = hedef - mevcut

        # Mevcut TC'leri al — çakışma önle
        c.execute("SELECT tc FROM hastalar")
        mevcut_tc = {r[0] for r in c.fetchall()}

        random.seed(1001 + mevcut)
        satirlar = []
        tried = 0
        limit = eksik * 20  # retry bütçesi (TC collision ihtimali çok düşük)

        while len(satirlar) < eksik and tried < limit:
            tried += 1
            ad = (
                f"{random.choice(_TR_ADLAR)} "
                f"{random.choice(_TR_SOYADLAR)}"
            )
            tc = str(random.randint(10000000000, 99999999999))
            if tc in mevcut_tc:
                continue
            mevcut_tc.add(tc)
            tel = (
                f"{random.choice(_TEL_KODLARI)}"
                f"{random.randint(1000000, 9999999):07d}"
            )
            satirlar.append((ad, tc, tel))

        if satirlar:
            c.executemany(
                "INSERT INTO hastalar (ad, tc, telefon) VALUES (?, ?, ?)",
                satirlar,
            )

    def _ornek_randevu_ekle(self, c):
        """Sistem 'dolu gözüksün' diye rastgele randevu boost'u.
        İdempotent: toplam randevu sayısı HEDEF'in altındaysa eksik kadar
        ekler; HEDEF'e ulaştığında no-op. Çakışmalar (aynı doktor+tarih+saat)
        atlanır. Hem yeni kurulumda hem mevcut DB'de çalışır.
        HEDEF 70 hasta için ortalama ~7 randevu/hasta verir."""
        HEDEF = 500  # sistem dolu görünsün

        c.execute("SELECT COUNT(*) FROM randevular")
        mevcut_sayi = c.fetchone()[0]
        if mevcut_sayi >= HEDEF:
            return
        hedef_ek = HEDEF - mevcut_sayi

        c.execute("SELECT hasta_id FROM hastalar")
        hasta_ids = [r[0] for r in c.fetchall()]

        c.execute("SELECT doktor_id, uygun_saatler FROM doktorlar")
        doktorlar = [
            (r[0], [s.strip() for s in (r[1] or "").split(",") if s.strip()])
            for r in c.fetchall()
        ]
        doktorlar = [d for d in doktorlar if d[1]]

        if not hasta_ids or not doktorlar:
            return

        # Mevcut slot'ları (doktor_id, tarih, saat) set'ine al → çakışma önle
        c.execute("SELECT doktor_id, tarih, saat FROM randevular")
        kullanilan = {(r[0], r[1], r[2]) for r in c.fetchall()}

        # Seed — mevcut sayıya bağlı: her boost'ta farklı rastgele dağılım
        random.seed(42 + mevcut_sayi)
        bugun = datetime.now().date()
        satirlar = []
        tried = 0
        limit = hedef_ek * 15  # yeterli deneme bütçesi

        while len(satirlar) < hedef_ek and tried < limit:
            tried += 1
            hasta_id   = random.choice(hasta_ids)
            doktor_id, saatler = random.choice(doktorlar)
            # Geniş tarih penceresi: -45 .. +45 gün
            gun_offset = random.randint(-45, 45)
            tarih = (bugun + timedelta(days=gun_offset)).strftime("%Y-%m-%d")
            saat = random.choice(saatler)
            key = (doktor_id, tarih, saat)
            if key in kullanilan:
                continue
            kullanilan.add(key)

            # Durum dağılımı: %8 iptal, %7 beklemede, %85 aktif.
            # Geçmiş tarihli aktif/beklemede'ler açılışta 'gecti'ye çevrilir.
            r = random.random()
            if r < 0.08:
                durum = "iptal"
            elif r < 0.15:
                durum = "beklemede"
            else:
                durum = "aktif"
            satirlar.append((tarih, saat, doktor_id, hasta_id, durum))

        if satirlar:
            c.executemany(
                "INSERT INTO randevular "
                "(tarih, saat, doktor_id, hasta_id, durum) "
                "VALUES (?, ?, ?, ?, ?)",
                satirlar,
            )

    @staticmethod
    def _kullanici_adi_uret(ad, doktor_id):
        """'Dr. Ayşe Kaya' -> 'ayse.kaya'. Türkçe karakterleri sadeleştirir."""
        esle = str.maketrans({
            "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g",
            "ı": "i", "İ": "i", "ö": "o", "Ö": "o",
            "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
        })
        temiz = ad.replace("Dr.", "").strip().lower().translate(esle)
        parcalar = [p for p in temiz.split() if p]
        if len(parcalar) >= 2:
            return f"{parcalar[0]}.{parcalar[-1]}"
        if parcalar:
            return parcalar[0]
        return f"doktor{doktor_id}"

    # --- Jenerik CRUD ---
    def ekle(self, tablo, veri):
        """Dict olarak verilen alanlarla kayıt ekler. lastrowid döner."""
        sutunlar = ", ".join(veri.keys())
        yer_tutucular = ", ".join(["?"] * len(veri))
        sql = f"INSERT INTO {tablo} ({sutunlar}) VALUES ({yer_tutucular})"
        c = self.cursor()
        c.execute(sql, list(veri.values()))
        self.conn.commit()
        return c.lastrowid

    def getir(self, tablo, where=None, params=None):
        sql = f"SELECT * FROM {tablo}"
        if where:
            sql += f" WHERE {where}"
        c = self.cursor()
        c.execute(sql, params or [])
        return c.fetchall()

    def getir_tek(self, tablo, where, params):
        sonuclar = self.getir(tablo, where, params)
        return sonuclar[0] if sonuclar else None

    def guncelle(self, tablo, veri, where, params):
        atamalar = ", ".join([f"{k}=?" for k in veri.keys()])
        sql = f"UPDATE {tablo} SET {atamalar} WHERE {where}"
        c = self.cursor()
        c.execute(sql, list(veri.values()) + list(params))
        self.conn.commit()

    def sil(self, tablo, where, params):
        sql = f"DELETE FROM {tablo} WHERE {where}"
        c = self.cursor()
        c.execute(sql, params)
        self.conn.commit()

    def sorgu(self, sql, params=None):
        """Özel SQL (JOIN vb.) çalıştırır."""
        c = self.cursor()
        c.execute(sql, params or [])
        return c.fetchall()

"""
LandingWindow - Modern, kurumsal hastane ana sayfası (landing).
Navbar linkleri scroll-to-section çalışır; Giriş/Kayıt login ekranını açar.
Bölümler: Hero, İstatistik kartları, Branşlar, Öne çıkan doktorlar, Footer.
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QGridLayout, QSizePolicy,
)
from PySide6.QtCore import Qt, QTimer

from models.randevu_sistemi import RandevuSistemi
from ui.components import ThemeToggle, DoktorAvatar


class LandingWindow(QMainWindow):
    """Hastane ana tanıtım sayfası."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.sistem = RandevuSistemi(db)
        self.setWindowTitle("Sağlık Grubu — Online Randevu")
        self.resize(1280, 820)
        self.setMinimumSize(1024, 680)

        # Bölüm referansları (scroll hedefleri için)
        self.hero_frame = None
        self.branslar_frame = None
        self.doktorlar_frame = None
        self.footer_frame = None

        self._kur_ui()

    # ============================================================
    # KÖK İSKELET
    # ============================================================
    def _kur_ui(self):
        central = QWidget()
        central.setObjectName("landingKok")
        # BG app-level QSS'ten (QWidget#landingKok)
        self.setCentralWidget(central)

        ana = QVBoxLayout(central)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        # Sabit navbar
        ana.addWidget(self._navbar())

        # Kaydırılabilir içerik
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Stil app QSS'ten (QScrollArea genel kuralı)

        self.icerik = QWidget()
        self.icerik.setObjectName("landingIcerik")
        # BG app-level QSS'ten (QWidget#landingIcerik)
        ic_l = QVBoxLayout(self.icerik)
        ic_l.setContentsMargins(0, 0, 0, 0)
        ic_l.setSpacing(0)

        self.hero_frame = self._hero()
        self.branslar_frame = self._hizmetler()
        self.doktorlar_frame = self._doktorlar_bolumu()
        self.footer_frame = self._footer()

        ic_l.addWidget(self.hero_frame)
        ic_l.addWidget(self._istatistikler())
        ic_l.addWidget(self.branslar_frame)
        ic_l.addWidget(self.doktorlar_frame)
        ic_l.addWidget(self._avantajlar())
        ic_l.addWidget(self.footer_frame)

        self._scroll_area.setWidget(self.icerik)
        ana.addWidget(self._scroll_area, 1)

    # ============================================================
    # NAVBAR
    # ============================================================
    def _navbar(self):
        bar = QFrame()
        bar.setObjectName("navbar")
        bar.setFixedHeight(78)
        # BG app-level QSS'ten (QFrame#navbar)
        l = QHBoxLayout(bar)
        l.setContentsMargins(54, 0, 54, 0)
        l.setSpacing(12)

        # --- SOL: Logo ---
        logo_kap = QFrame()
        logo_kap.setStyleSheet("background: transparent;")
        logo_l = QHBoxLayout(logo_kap)
        logo_l.setContentsMargins(0, 0, 0, 0)
        logo_l.setSpacing(6)

        logo_badge = QLabel("⚕")
        logo_badge.setFixedSize(40, 40)
        logo_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_badge.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 20px; font-weight: 800;
            border-radius: 12px;
        """)
        logo_metin = QLabel("Sağlık Grubu")
        logo_metin.setObjectName("brandText")
        # Renk app QSS'ten (QLabel#brandText)
        logo_metin.setStyleSheet(
            "font-size: 19px; font-weight: 800; background: transparent;"
        )
        logo_l.addWidget(logo_badge)
        logo_l.addSpacing(4)
        logo_l.addWidget(logo_metin)

        l.addWidget(logo_kap)
        l.addStretch()

        # --- ORTA: Linkler (tıklanabilir) ---
        self._navlink(l, "Ana Sayfa",  lambda: self._scroll_to(None))
        self._navlink(l, "Branşlar",   lambda: self._scroll_to(self.branslar_frame))
        self._navlink(l, "Doktorlar",  lambda: self._scroll_to(self.doktorlar_frame))
        self._navlink(l, "İletişim",   lambda: self._scroll_to(self.footer_frame))

        l.addSpacing(16)

        # --- SAĞ: Tema + Giriş / Kayıt ---
        tema_btn = ThemeToggle()

        giris = QPushButton("Giriş Yap")
        giris.setObjectName("secondary")
        giris.setCursor(Qt.CursorShape.PointingHandCursor)
        giris.setFixedHeight(42)
        giris.setMinimumWidth(118)
        giris.clicked.connect(lambda: self._login_ac(0))

        kayit = QPushButton("Kayıt Ol")
        kayit.setCursor(Qt.CursorShape.PointingHandCursor)
        kayit.setFixedHeight(42)
        kayit.setMinimumWidth(118)
        kayit.clicked.connect(lambda: self._login_ac(1))

        l.addWidget(tema_btn)
        l.addWidget(giris)
        l.addWidget(kayit)
        return bar

    def _navlink(self, layout, metin, aksiyon):
        btn = QPushButton(metin)
        btn.setObjectName("navlink")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFlat(True)
        btn.clicked.connect(aksiyon)
        layout.addWidget(btn)
        return btn

    # ============================================================
    # HERO
    # ============================================================
    def _hero(self):
        hero = QFrame()
        hero.setObjectName("hero")
        # BG gradient app-level QSS'ten (QFrame#hero) — tema-duyarlı
        l = QHBoxLayout(hero)
        l.setContentsMargins(54, 72, 54, 84)
        l.setSpacing(40)

        # --- SOL: metin kolonu ---
        sol = QVBoxLayout()
        sol.setSpacing(16)
        sol.setAlignment(Qt.AlignmentFlag.AlignTop)

        rozet = QLabel("⚕  ONLINE SAĞLIK HİZMETİ")
        rozet.setObjectName("badge")
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)

        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()

        baslik = QLabel("Sağlığınız İçin\nDoğru Adres")
        baslik.setObjectName("heroTitle")
        # Renk app QSS'ten (QLabel#heroTitle)
        baslik.setStyleSheet(
            "font-size: 52px; font-weight: 800;"
            " background: transparent; line-height: 110%;"
        )

        alt = QLabel(
            "Alanında uzman doktorlarımızla hızlı ve güvenli online "
            "randevu oluşturun. Modern teknoloji, kurumsal hizmet."
        )
        alt.setObjectName("heroSubtitle")
        alt.setStyleSheet(
            "font-size: 16px; background: transparent;"
        )
        alt.setWordWrap(True)

        # CTA'lar
        cta1 = QPushButton("Randevu Al   →")
        cta1.setObjectName("cta")
        cta1.setCursor(Qt.CursorShape.PointingHandCursor)
        cta1.setMinimumWidth(210)
        cta1.clicked.connect(lambda: self._login_ac(0))

        cta2 = QPushButton("Doktorlarımızı İncele")
        cta2.setObjectName("ctaSecondary")
        cta2.setCursor(Qt.CursorShape.PointingHandCursor)
        cta2.setMinimumWidth(210)
        cta2.clicked.connect(lambda: self._scroll_to(self.doktorlar_frame))

        cta_row = QHBoxLayout()
        cta_row.setSpacing(14)
        cta_row.addWidget(cta1)
        cta_row.addWidget(cta2)
        cta_row.addStretch()

        # Güven satırı
        guven = QHBoxLayout()
        guven.setSpacing(8)
        gi = QLabel("✓")
        gi.setStyleSheet(
            "color: #10B981; font-size: 14px; font-weight: 800;"
            " background: transparent;"
        )
        gt = QLabel("Güvenli  •  Anında onay  •  7/24 destek")
        gt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
            " font-weight: 600;"
        )
        guven.addWidget(gi)
        guven.addWidget(gt)
        guven.addStretch()

        sol.addLayout(rozet_sar)
        sol.addSpacing(4)
        sol.addWidget(baslik)
        sol.addWidget(alt)
        sol.addSpacing(18)
        sol.addLayout(cta_row)
        sol.addSpacing(6)
        sol.addLayout(guven)
        sol.addStretch()

        # --- SAĞ: illüstrasyon placeholder ---
        sag = self._hero_gorsel()

        sol_kap = QWidget()
        sol_kap.setLayout(sol)

        l.addWidget(sol_kap, 6)
        l.addWidget(sag, 5)
        return hero

    def _hero_gorsel(self):
        """Placeholder illüstrasyon: gradient kart + ikon + mini floating kartlar."""
        kap = QFrame()
        kap.setMinimumHeight(420)
        kap.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(kap)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Ana gradient kart
        ana_kart = QFrame()
        ana_kart.setObjectName("heroKart")
        ana_kart.setStyleSheet("""
            QFrame#heroKart {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.6 #088185, stop:1 #005F73);
                border-radius: 28px;
                border: none;
            }
        """)
        ana_kart.setMinimumHeight(380)
        al = QVBoxLayout(ana_kart)
        al.setContentsMargins(40, 40, 40, 40)
        al.setSpacing(18)

        # Büyük ikon (illüstrasyon temsili)
        buyuk_ikon = QLabel("⚕")
        buyuk_ikon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        buyuk_ikon.setStyleSheet(
            "color: rgba(255,255,255,0.95); font-size: 160px; font-weight: 700;"
            " background: transparent;"
        )

        # Dr. bilgi kartı (iç mini kart)
        mini = QFrame()
        mini.setObjectName("heroMini1")
        # objectName selector — border yalnızca bu QFrame'e uygulanır,
        # child QLabel'lara cascade etmez (underline illüzyonu önlenir)
        mini.setStyleSheet("""
            QFrame#heroMini1 {
                background: rgba(255,255,255,0.14);
                border-radius: 18px;
                border: 1px solid rgba(255,255,255,0.22);
            }
        """)
        ml = QHBoxLayout(mini)
        ml.setContentsMargins(18, 14, 18, 14)
        ml.setSpacing(12)

        avatar = QLabel("DR")
        avatar.setFixedSize(44, 44)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: white; color: #005F73;
            border-radius: 22px;
            font-size: 14px; font-weight: 800;
        """)
        bilgi = QVBoxLayout()
        bilgi.setSpacing(2)
        ad = QLabel("Uzman Doktor Kadrosu")
        ad.setStyleSheet(
            "color: white; font-size: 14px; font-weight: 700;"
            " background: transparent;"
        )
        uz = QLabel("50+ branşta kurumsal hizmet")
        uz.setStyleSheet(
            "color: rgba(255,255,255,0.85); font-size: 12px;"
            " background: transparent;"
        )
        bilgi.addWidget(ad)
        bilgi.addWidget(uz)

        onay = QLabel("✓")
        onay.setFixedSize(28, 28)
        onay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        onay.setStyleSheet("""
            background: #10B981; color: white;
            border-radius: 14px;
            font-size: 13px; font-weight: 800;
        """)
        ml.addWidget(avatar)
        ml.addLayout(bilgi, 1)
        ml.addWidget(onay)

        # İkinci mini kart — randevu onay
        mini2 = QFrame()
        mini2.setObjectName("heroMini2")
        mini2.setStyleSheet("""
            QFrame#heroMini2 {
                background: rgba(255,255,255,0.96);
                border-radius: 16px;
                border: none;
            }
        """)
        m2l = QHBoxLayout(mini2)
        m2l.setContentsMargins(16, 12, 16, 12)
        m2l.setSpacing(12)

        tak_ikon = QLabel("📅")
        tak_ikon.setFixedSize(40, 40)
        tak_ikon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tak_ikon.setStyleSheet("""
            background: #E8F5F4; color: #0A9396;
            border-radius: 12px;
            font-size: 18px;
        """)
        b2 = QVBoxLayout()
        b2.setSpacing(2)
        b2b = QLabel("Randevunuz Onaylandı")
        b2b.setStyleSheet(
            "color: #0B1F2A; font-size: 13px; font-weight: 700;"
            " background: transparent;"
        )
        b2s = QLabel("Yarın • 10:30 • Kardiyoloji")
        b2s.setStyleSheet(
            "color: #64748B; font-size: 11px; background: transparent;"
        )
        b2.addWidget(b2b)
        b2.addWidget(b2s)
        m2l.addWidget(tak_ikon)
        m2l.addLayout(b2, 1)

        al.addSpacing(6)
        al.addWidget(buyuk_ikon)
        al.addSpacing(6)
        al.addWidget(mini)
        al.addWidget(mini2)
        al.addStretch()

        lay.addWidget(ana_kart)
        return kap

    # ============================================================
    # İSTATİSTİK KARTLARI
    # ============================================================
    def _istatistikler(self):
        bolum = QFrame()
        bolum.setObjectName("istFrame")
        # BG app-level QSS'ten (QFrame#istFrame)
        l = QVBoxLayout(bolum)
        l.setContentsMargins(54, 40, 54, 20)
        l.setSpacing(0)

        grid = QGridLayout()
        grid.setSpacing(20)
        istler = [
            ("50+",   "Uzman Doktor",    "Deneyimli kadro"),
            ("15K+",  "Mutlu Hasta",     "Güvenle tercih edilen"),
            ("24/7",  "Online Destek",   "Kesintisiz erişim"),
            ("Aynı",  "Gün Randevu",     "Hızlı ve pratik"),
        ]
        for i, (sayi, ad, alt) in enumerate(istler):
            grid.addWidget(self._istatistik_karti(sayi, ad, alt),
                           0, i)
        l.addLayout(grid)
        return bolum

    def _istatistik_karti(self, sayi, ad, alt):
        k = QFrame()
        k.setObjectName("softCard")
        k.setMinimumHeight(120)
        l = QVBoxLayout(k)
        l.setContentsMargins(24, 20, 24, 20)
        l.setSpacing(4)

        s = QLabel(sayi)
        s.setStyleSheet(
            "color: #0A9396; font-size: 30px; font-weight: 800;"
            " background: transparent;"
        )
        a = QLabel(ad)
        a.setObjectName("cardTitle")
        a.setStyleSheet(
            "font-size: 14px; font-weight: 700; background: transparent;"
        )
        al = QLabel(alt)
        al.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        l.addWidget(s)
        l.addWidget(a)
        l.addWidget(al)
        return k

    # ============================================================
    # HİZMETLER / UZMANLIK ALANLARI
    # ============================================================
    def _hizmetler(self):
        bolum = QFrame()
        bolum.setObjectName("hizmetlerBolum")
        # BG app-level QSS'ten (QFrame#hizmetlerBolum)
        l = QVBoxLayout(bolum)
        l.setContentsMargins(54, 60, 54, 80)
        l.setSpacing(10)

        bolum_rozet = QLabel("UZMANLIK ALANLARIMIZ")
        bolum_rozet.setObjectName("badge")
        bolum_rozet.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bolum_rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                                  QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addStretch()
        rozet_sar.addWidget(bolum_rozet)
        rozet_sar.addStretch()

        baslik = QLabel("İhtiyacınıza Uygun Branşlar")
        baslik.setObjectName("sectionTitle")
        baslik.setStyleSheet(
            "font-size: 32px; font-weight: 800; background: transparent;"
        )
        baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        alt = QLabel(
            "Alanında deneyimli kadromuzla, ihtiyacınıza uygun\n"
            "sağlık hizmetini sunuyoruz."
        )
        alt.setStyleSheet(
            "color: #64748B; font-size: 14px; background: transparent;"
        )
        alt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        l.addLayout(rozet_sar)
        l.addSpacing(10)
        l.addWidget(baslik)
        l.addSpacing(4)
        l.addWidget(alt)
        l.addSpacing(36)

        kartlar = [
            ("❤",  "Kardiyoloji",
             "Kalp ve damar sağlığınız için uzman kardiyologlarımızdan randevu alın."),
            ("🩺", "Dermatoloji",
             "Cilt sağlığınız için dermatoloji uzmanlarımızın ayrıcalıklı hizmeti."),
            ("🦴", "Ortopedi",
             "Kas-iskelet sistemi için deneyimli ortopedi uzmanlarımız yanınızda."),
            ("🧠", "Nöroloji",
             "Sinir sistemi hastalıklarında tecrübeli kadro ile güvenli bakım."),
            ("👁", "Göz Sağlığı",
             "Göz muayenesi ve ileri tedavilerde kapsamlı çözümler sunuyoruz."),
            ("👶", "Çocuk Sağlığı",
             "Çocuklarınız için şefkatli ve uzman pediatri hizmeti."),
        ]
        grid = QGridLayout()
        grid.setSpacing(22)
        for i, (ikon, ad, aciklama) in enumerate(kartlar):
            grid.addWidget(self._hizmet_karti(ikon, ad, aciklama),
                           i // 3, i % 3)
        l.addLayout(grid)
        return bolum

    def _hizmet_karti(self, ikon, ad, aciklama):
        k = QFrame()
        k.setObjectName("softCard")
        k.setMinimumHeight(210)
        l = QVBoxLayout(k)
        l.setContentsMargins(28, 26, 28, 26)
        l.setSpacing(12)

        ik_kap = QFrame()
        ik_kap.setObjectName("ikonKap")
        ik_kap.setStyleSheet("""
            QFrame#ikonKap {
                background: #E8F5F4; border: none; border-radius: 14px;
            }
        """)
        ik_kap.setFixedSize(56, 56)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ik = QLabel(ikon)
        ik.setStyleSheet(
            "color: #0A9396; font-size: 26px; background: transparent;"
        )
        ik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ikl.addWidget(ik)

        basl = QLabel(ad)
        basl.setObjectName("cardTitle")
        basl.setStyleSheet(
            "font-size: 18px; font-weight: 800; background: transparent;"
        )
        aciklama_lbl = QLabel(aciklama)
        aciklama_lbl.setStyleSheet(
            "color: #64748B; font-size: 13px; background: transparent;"
        )
        aciklama_lbl.setWordWrap(True)

        detay = QPushButton("Doktorları Gör  →")
        detay.setObjectName("ghost")
        detay.setCursor(Qt.CursorShape.PointingHandCursor)
        detay.clicked.connect(lambda: self._scroll_to(self.doktorlar_frame))

        l.addWidget(ik_kap)
        l.addSpacing(2)
        l.addWidget(basl)
        l.addWidget(aciklama_lbl)
        l.addStretch()
        detay_sar = QHBoxLayout()
        detay_sar.addWidget(detay)
        detay_sar.addStretch()
        l.addLayout(detay_sar)
        return k

    # ============================================================
    # DOKTORLAR BÖLÜMÜ
    # ============================================================
    def _doktorlar_bolumu(self):
        bolum = QFrame()
        bolum.setObjectName("doktorlarBolum")
        # BG + border'lar app-level QSS'ten (QFrame#doktorlarBolum)
        l = QVBoxLayout(bolum)
        l.setContentsMargins(54, 70, 54, 80)
        l.setSpacing(10)

        rozet = QLabel("DOKTOR KADROMUZ")
        rozet.setObjectName("badge")
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addStretch()
        rsar.addWidget(rozet)
        rsar.addStretch()

        baslik = QLabel("Öne Çıkan Doktorlarımız")
        baslik.setObjectName("sectionTitle")
        baslik.setStyleSheet(
            "font-size: 30px; font-weight: 800; background: transparent;"
        )
        baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        alt = QLabel(
            "Kurumsal kadromuzdan öne çıkan uzman doktorlarımızla tanışın."
        )
        alt.setStyleSheet(
            "color: #64748B; font-size: 14px; background: transparent;"
        )
        alt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        l.addLayout(rsar)
        l.addSpacing(10)
        l.addWidget(baslik)
        l.addSpacing(4)
        l.addWidget(alt)
        l.addSpacing(34)

        doktorlar = self.sistem.tum_doktorlar()[:3]
        grid = QGridLayout()
        grid.setSpacing(22)
        # Sabit deneyim/kısa açıklama placeholder (DB'de yok)
        placeholderlar = [
            ("12+ yıl",
             "Güvenilir tanı ve tedavi yaklaşımıyla, hasta odaklı sağlık hizmeti."),
            ("9+ yıl",
             "Modern teknolojilerle donatılmış kliniğimizde kapsamlı muayene."),
            ("15+ yıl",
             "Uzun yıllara dayanan deneyimi ile güven veren bir uzman kadro."),
        ]
        for i, dok in enumerate(doktorlar):
            deneyim, aciklama = placeholderlar[i % len(placeholderlar)]
            grid.addWidget(self._doktor_karti(dok, deneyim, aciklama),
                           0, i)
        if not doktorlar:
            bos = QLabel("Henüz doktor tanımlanmadı.")
            bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bos.setStyleSheet(
                "color: #64748B; font-size: 13px;"
            )
            l.addWidget(bos)
        else:
            l.addLayout(grid)

        # Alt CTA — tüm kadro için login'e git
        tum_sar = QHBoxLayout()
        tum_sar.addStretch()
        tum_btn = QPushButton("Tüm Kadroyu Gör  →")
        tum_btn.setObjectName("secondary")
        tum_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        tum_btn.setMinimumHeight(44)
        tum_btn.setMinimumWidth(200)
        tum_btn.clicked.connect(lambda: self._login_ac(0))
        tum_sar.addWidget(tum_btn)
        tum_sar.addStretch()
        l.addSpacing(30)
        l.addLayout(tum_sar)

        return bolum

    def _doktor_karti(self, doktor, deneyim, aciklama):
        k = QFrame()
        k.setObjectName("softCard")
        k.setMinimumHeight(280)
        l = QVBoxLayout(k)
        l.setContentsMargins(26, 26, 26, 22)
        l.setSpacing(10)

        ust = QHBoxLayout()
        ust.setSpacing(14)

        # Foto varsa pixmap, yoksa gradient+initials fallback
        avatar = DoktorAvatar(
            self._initials(doktor.ad),
            foto_path=getattr(doktor, "foto", None),
            size=58,
            show_status=True,
        )
        bilgi = QVBoxLayout()
        bilgi.setSpacing(2)
        ad_lbl = QLabel(doktor.ad)
        ad_lbl.setObjectName("cardTitle")
        ad_lbl.setStyleSheet(
            "font-size: 17px; font-weight: 800; background: transparent;"
        )
        uz_lbl = QLabel(doktor.uzmanlik)
        uz_lbl.setStyleSheet(
            "color: #0A9396; font-size: 13px; font-weight: 700;"
            " background: transparent;"
        )
        bilgi.addWidget(ad_lbl)
        bilgi.addWidget(uz_lbl)

        ust.addWidget(avatar)
        ust.addLayout(bilgi, 1)

        # Deneyim rozeti
        den_sar = QHBoxLayout()
        den = QLabel(f"⏱  {deneyim} deneyim")
        den.setStyleSheet(
            "color: #005F73; background: #E8F5F4;"
            " padding: 5px 12px; border-radius: 12px;"
            " font-size: 11px; font-weight: 700;"
        )
        den.setSizePolicy(QSizePolicy.Policy.Maximum,
                          QSizePolicy.Policy.Fixed)
        den_sar.addWidget(den)
        den_sar.addStretch()

        aciklama_lbl = QLabel(aciklama)
        aciklama_lbl.setStyleSheet(
            "color: #64748B; font-size: 13px; background: transparent;"
        )
        aciklama_lbl.setWordWrap(True)

        randevu = QPushButton("Randevu Al  →")
        randevu.setCursor(Qt.CursorShape.PointingHandCursor)
        randevu.clicked.connect(lambda: self._login_ac(0))

        l.addLayout(ust)
        l.addSpacing(4)
        l.addLayout(den_sar)
        l.addWidget(aciklama_lbl)
        l.addStretch()
        l.addWidget(randevu)
        return k

    def _initials(self, ad):
        ad = ad.replace("Dr.", "").strip()
        parcalar = [p for p in ad.split() if p]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[1][0]).upper()
        if parcalar:
            return parcalar[0][:2].upper()
        return "DR"

    # ============================================================
    # AVANTAJLAR
    # ============================================================
    def _avantajlar(self):
        bolum = QFrame()
        bolum.setObjectName("avantajlarBolum")
        # BG app-level QSS'ten (QFrame#avantajlarBolum)
        l = QVBoxLayout(bolum)
        l.setContentsMargins(54, 70, 54, 80)
        l.setSpacing(10)

        rozet = QLabel("NEDEN BİZ")
        rozet.setObjectName("badge")
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addStretch()
        rsar.addWidget(rozet)
        rsar.addStretch()

        baslik = QLabel("Fark Yaratan Hizmet Anlayışımız")
        baslik.setObjectName("sectionTitle")
        baslik.setStyleSheet(
            "font-size: 28px; font-weight: 800; background: transparent;"
        )
        baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        l.addLayout(rsar)
        l.addSpacing(10)
        l.addWidget(baslik)
        l.addSpacing(30)

        grid = QGridLayout()
        grid.setSpacing(18)
        avantajlar = [
            ("📅", "Online Randevu",
             "Birkaç adımda hızlıca randevu oluşturun."),
            ("⚡", "Hızlı İşlem",
             "Zamanınızı boşa harcamadan işlemleri tamamlayın."),
            ("🕑", "7/24 Erişim",
             "İstediğiniz an sisteme erişin, randevunuzu yönetin."),
            ("🔒", "Güvenli Sistem",
             "Kişisel verileriniz güvenle korunur."),
        ]
        for i, (ikon, ad, aciklama) in enumerate(avantajlar):
            grid.addWidget(self._avantaj_karti(ikon, ad, aciklama),
                           0, i)
        l.addLayout(grid)
        return bolum

    def _avantaj_karti(self, ikon, ad, aciklama):
        k = QFrame()
        k.setObjectName("softCard")
        l = QVBoxLayout(k)
        l.setContentsMargins(22, 22, 22, 22)
        l.setSpacing(10)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        ik_kap = QFrame()
        ik_kap.setObjectName("avIkonKap")
        ik_kap.setStyleSheet("""
            QFrame#avIkonKap {
                background: #E8F5F4; border: none; border-radius: 12px;
            }
        """)
        ik_kap.setFixedSize(46, 46)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ik = QLabel(ikon)
        ik.setStyleSheet(
            "color: #0A9396; font-size: 20px; background: transparent;"
        )
        ik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ikl.addWidget(ik)

        basl = QLabel(ad)
        basl.setObjectName("cardTitle")
        basl.setStyleSheet(
            "font-size: 15px; font-weight: 800; background: transparent;"
        )
        aciklama_lbl = QLabel(aciklama)
        aciklama_lbl.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        aciklama_lbl.setWordWrap(True)

        l.addWidget(ik_kap)
        l.addSpacing(2)
        l.addWidget(basl)
        l.addWidget(aciklama_lbl)
        l.addStretch()
        return k

    # ============================================================
    # FOOTER / İLETİŞİM
    # ============================================================
    def _footer(self):
        kapsayici = QFrame()
        kapsayici.setObjectName("footerKap")
        kapsayici.setStyleSheet("QFrame#footerKap { background: #005F73; }")
        kl = QVBoxLayout(kapsayici)
        kl.setContentsMargins(0, 0, 0, 0)
        kl.setSpacing(0)

        f = QFrame()
        f.setObjectName("footerAna")
        f.setStyleSheet("QFrame#footerAna { background: #005F73; }")
        fl = QHBoxLayout(f)
        fl.setContentsMargins(54, 56, 54, 40)
        fl.setSpacing(48)

        # Sütun 1: Marka + açıklama + sosyal placeholder
        s1 = QVBoxLayout()
        s1.setSpacing(12)
        logo_sat = QHBoxLayout()
        logo_sat.setSpacing(8)
        li = QLabel("⚕")
        li.setFixedSize(34, 34)
        li.setAlignment(Qt.AlignmentFlag.AlignCenter)
        li.setStyleSheet("""
            background: rgba(255,255,255,0.18);
            color: white; font-size: 18px; font-weight: 800;
            border-radius: 10px;
        """)
        lm = QLabel("Sağlık Grubu")
        lm.setStyleSheet(
            "color: white; font-size: 19px; font-weight: 800;"
            " background: transparent;"
        )
        logo_sat.addWidget(li)
        logo_sat.addWidget(lm)
        logo_sat.addStretch()

        aciklama = QLabel(
            "Modern sağlık hizmetleri için\n"
            "kurumsal online randevu platformu."
        )
        aciklama.setStyleSheet(
            "color: #B2DDD8; font-size: 12px; background: transparent;"
        )
        aciklama.setWordWrap(True)

        sosyal = QHBoxLayout()
        sosyal.setSpacing(8)
        for ikon in ("f", "in", "ig", "tw"):
            s_btn = QLabel(ikon)
            s_btn.setFixedSize(32, 32)
            s_btn.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s_btn.setStyleSheet("""
                background: rgba(255,255,255,0.14);
                color: white; border-radius: 10px;
                font-size: 11px; font-weight: 700;
            """)
            sosyal.addWidget(s_btn)
        sosyal.addStretch()

        s1.addLayout(logo_sat)
        s1.addWidget(aciklama)
        s1.addSpacing(6)
        s1.addLayout(sosyal)
        s1.addStretch()

        # Sütun 2: İletişim
        s2 = self._footer_sutun(
            "İletişim",
            ["📞  0850 000 00 00",
             "✉   info@saglikgrubu.com",
             "🌐  www.saglikgrubu.com"],
        )

        # Sütun 3: Adres + Çalışma saatleri
        s3 = QVBoxLayout()
        s3.setSpacing(8)
        s3b = QLabel("Adres")
        s3b.setStyleSheet(
            "color: white; font-size: 14px; font-weight: 700;"
            " background: transparent;"
        )
        s3.addWidget(s3b)
        s3.addSpacing(2)
        adres = QLabel(
            "Sağlık Mah. Hastane Cad.\n"
            "No: 1 Merkez / İstanbul"
        )
        adres.setStyleSheet(
            "color: #B2DDD8; font-size: 12px; background: transparent;"
        )
        s3.addWidget(adres)
        s3.addSpacing(10)
        s3c = QLabel("Çalışma Saatleri")
        s3c.setStyleSheet(
            "color: white; font-size: 14px; font-weight: 700;"
            " background: transparent;"
        )
        s3.addWidget(s3c)
        csaat = QLabel("Hafta içi  09:00 — 19:00\nCumartesi  09:00 — 14:00")
        csaat.setStyleSheet(
            "color: #B2DDD8; font-size: 12px; background: transparent;"
        )
        s3.addWidget(csaat)
        s3.addStretch()

        # Sütun 4: Hızlı bağlantılar (tıklanabilir)
        s4 = QVBoxLayout()
        s4.setSpacing(6)
        s4b = QLabel("Hızlı Bağlantılar")
        s4b.setStyleSheet(
            "color: white; font-size: 14px; font-weight: 700;"
            " background: transparent;"
        )
        s4.addWidget(s4b)
        s4.addSpacing(4)
        baglar = [
            ("Ana Sayfa",  lambda: self._scroll_to(None)),
            ("Branşlar",   lambda: self._scroll_to(self.branslar_frame)),
            ("Doktorlar",  lambda: self._scroll_to(self.doktorlar_frame)),
            ("Giriş Yap",  lambda: self._login_ac(0)),
            ("Kayıt Ol",   lambda: self._login_ac(1)),
        ]
        for metin, akt in baglar:
            b = QPushButton(metin)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFlat(True)
            b.setStyleSheet("""
                QPushButton {
                    background: transparent; color: #B2DDD8;
                    border: none; padding: 4px 0;
                    text-align: left; font-size: 12px;
                }
                QPushButton:hover { color: white; }
            """)
            b.clicked.connect(akt)
            s4.addWidget(b)
        s4.addStretch()

        fl.addLayout(s1, 2)
        fl.addLayout(s2, 1)
        fl.addLayout(s3, 1)
        fl.addLayout(s4, 1)

        # Telif şeridi
        telif_kap = QFrame()
        telif_kap.setObjectName("telifKap")
        telif_kap.setStyleSheet(
            "QFrame#telifKap { background: #004C5C;"
            " border-top: 1px solid #0A6F82; }"
        )
        tl = QHBoxLayout(telif_kap)
        tl.setContentsMargins(54, 16, 54, 16)
        telif = QLabel("© 2026 Sağlık Grubu  •  Tüm hakları saklıdır.")
        telif.setStyleSheet(
            "color: #88B8B5; font-size: 11px; background: transparent;"
        )
        yasal = QLabel("Gizlilik  •  Kullanım Koşulları  •  KVKK")
        yasal.setStyleSheet(
            "color: #88B8B5; font-size: 11px; background: transparent;"
        )
        tl.addWidget(telif)
        tl.addStretch()
        tl.addWidget(yasal)

        kl.addWidget(f)
        kl.addWidget(telif_kap)
        return kapsayici

    def _footer_sutun(self, baslik, satirlar):
        s = QVBoxLayout()
        s.setSpacing(8)
        b = QLabel(baslik)
        b.setStyleSheet(
            "color: white; font-size: 14px; font-weight: 700;"
            " background: transparent;"
        )
        s.addWidget(b)
        s.addSpacing(2)
        for txt in satirlar:
            lbl = QLabel(txt)
            lbl.setStyleSheet(
                "color: #B2DDD8; font-size: 12px; background: transparent;"
            )
            s.addWidget(lbl)
        s.addStretch()
        return s

    # ============================================================
    # NAVİGASYON
    # ============================================================
    def _scroll_to(self, widget):
        """widget = None ise en üste döner."""
        bar = self._scroll_area.verticalScrollBar()
        if widget is None:
            bar.setValue(0)
            return
        # Geometri henüz oluşmadıysa bir frame sonrasına ertele
        def _git():
            try:
                y = widget.mapTo(self.icerik,
                                 widget.rect().topLeft()).y()
                bar.setValue(max(0, y - 12))
            except RuntimeError:
                pass
        QTimer.singleShot(0, _git)

    def _login_ac(self, sekme: int = 0):
        """LoginWindow'u belirtilen sekmeyle açar.
        0 = Hasta Girişi, 1 = Kayıt Ol, 2 = Doktor, 3 = Admin"""
        from ui.login_window import LoginWindow
        self.login_penceresi = LoginWindow(self.db, baslangic_sekmesi=sekme)
        self.login_penceresi.show()
        self.close()

"""
LoginWindow - Kurumsal iki sütunlu giriş ekranı.
Sol: Marka paneli / Sağ: Hasta Giriş, Kayıt, Doktor, Admin sekmeleri.
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTabWidget, QFrame,
)
from PySide6.QtCore import Qt, QTimer

from models.randevu_sistemi import RandevuSistemi
from models.session import Session
from models.router import panele_yonlendir
from ui.components import flash_error, golge_efekti, Toast, LoadingOverlay


class LoginWindow(QMainWindow):
    """Giriş / Kayıt ana penceresi."""

    def __init__(self, db, baslangic_sekmesi: int = 0):
        super().__init__()
        self.db = db
        self.sistem = RandevuSistemi(db)
        self.setWindowTitle("Online Doktor Randevu Sistemi — Giriş")
        self.resize(1180, 760)
        self.setMinimumSize(1000, 680)
        self._kur_ui()
        if 0 <= baslangic_sekmesi < self.tabs.count():
            self.tabs.setCurrentIndex(baslangic_sekmesi)

    # ============================================================
    # Ana İskelet
    # ============================================================
    def _kur_ui(self):
        central = QWidget()
        central.setObjectName("loginKok")
        central.setStyleSheet(
            "QWidget#loginKok { background: #FFFFFF; }"
        )
        self.setCentralWidget(central)
        ana = QHBoxLayout(central)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        sol = self._sol_marka_paneli()
        ana.addWidget(sol)
        ana.addWidget(self._sag_form_paneli(), 1)
        golge_efekti(sol, blur=40, dx=6, dy=0, alpha=36, renk=(0, 95, 115))

        # Toast (her paneldeki feedback için)
        self.toast = Toast(central)
        # Loading overlay (giriş/kayıt sırasında gösterilir)
        self.loading = LoadingOverlay(central)

    # ============================================================
    # SOL — Marka Paneli
    # ============================================================
    def _sol_marka_paneli(self):
        """Turkuaz gradient marka paneli."""
        sol = QFrame()
        sol.setObjectName("solMarka")
        sol.setFixedWidth(500)
        sol.setStyleSheet("""
            QFrame#solMarka {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.55 #088185, stop:1 #005F73);
            }
        """)
        lay = QVBoxLayout(sol)
        lay.setContentsMargins(54, 60, 54, 52)
        lay.setSpacing(14)

        # --- Logo rozeti ---
        logo_sat = QHBoxLayout()
        logo_sat.setSpacing(10)
        lbadge = QLabel("⚕")
        lbadge.setFixedSize(52, 52)
        lbadge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbadge.setStyleSheet("""
            background: rgba(255,255,255,0.22);
            color: white; font-size: 26px; font-weight: 800;
            border-radius: 14px;
        """)
        lname = QLabel("Sağlık Grubu")
        lname.setStyleSheet(
            "color: white; font-size: 20px; font-weight: 800;"
            " background: transparent;"
        )
        logo_sat.addWidget(lbadge)
        logo_sat.addWidget(lname)
        logo_sat.addStretch()
        lay.addLayout(logo_sat)

        lay.addSpacing(32)

        # --- Başlık ---
        baslik = QLabel("Modern Sağlık\nPlatformu")
        baslik.setStyleSheet(
            "color: white; font-size: 34px; font-weight: 800;"
            " background: transparent; line-height: 110%;"
        )
        lay.addWidget(baslik)

        alt = QLabel(
            "Sağlıklı bir yaşam için uzman doktorlarımızdan "
            "kolayca online randevu alın."
        )
        alt.setStyleSheet(
            "color: #DDEEEE; font-size: 14px; background: transparent;"
        )
        alt.setWordWrap(True)
        lay.addWidget(alt)

        lay.addSpacing(30)

        # --- Özellik listesi (check satırları) ---
        ozellikler = [
            "Kurumsal hastane kalitesinde hizmet",
            "7/24 online randevu ve takip",
            "50+ branşta uzman doktor kadrosu",
            "Güvenli, şifreli, KVKK uyumlu altyapı",
        ]
        for metin in ozellikler:
            satir = QHBoxLayout()
            satir.setSpacing(10)
            tik = QLabel("✓")
            tik.setFixedSize(22, 22)
            tik.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tik.setStyleSheet("""
                background: rgba(255,255,255,0.22);
                color: white; font-size: 12px; font-weight: 800;
                border-radius: 11px;
            """)
            mt = QLabel(metin)
            mt.setStyleSheet(
                "color: white; font-size: 13px; background: transparent;"
                " font-weight: 500;"
            )
            mt.setWordWrap(True)
            satir.addWidget(tik)
            satir.addWidget(mt, 1)
            lay.addLayout(satir)
            lay.addSpacing(4)

        lay.addStretch()

        # --- Alt mini kart ---
        mini = QFrame()
        mini.setObjectName("loginSolMini")
        # objectName selector — border child'lara cascade etmesin
        mini.setStyleSheet("""
            QFrame#loginSolMini {
                background: rgba(255,255,255,0.14);
                border-radius: 14px;
                border: 1px solid rgba(255,255,255,0.22);
            }
        """)
        ml = QHBoxLayout(mini)
        ml.setContentsMargins(16, 14, 16, 14)
        ml.setSpacing(12)
        ai = QLabel("★")
        ai.setFixedSize(38, 38)
        ai.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ai.setStyleSheet("""
            background: white; color: #F59E0B;
            border-radius: 12px; font-size: 18px; font-weight: 800;
        """)
        mv = QVBoxLayout()
        mv.setSpacing(2)
        mt1 = QLabel("15.000+ mutlu hasta")
        mt1.setStyleSheet(
            "color: white; font-size: 13px; font-weight: 700;"
            " background: transparent;"
        )
        mt2 = QLabel("4.9 / 5 ortalama memnuniyet puanı")
        mt2.setStyleSheet(
            "color: #DDEEEE; font-size: 11px; background: transparent;"
        )
        mv.addWidget(mt1)
        mv.addWidget(mt2)
        ml.addWidget(ai)
        ml.addLayout(mv, 1)
        lay.addWidget(mini)

        # --- Telif ---
        alt_yazi = QLabel("© 2026 Sağlık Grubu  •  Tüm hakları saklıdır.")
        alt_yazi.setStyleSheet(
            "color: #B2DDD8; font-size: 11px; background: transparent;"
        )
        lay.addSpacing(12)
        lay.addWidget(alt_yazi)
        return sol

    # ============================================================
    # SAĞ — Form Paneli
    # ============================================================
    def _sag_form_paneli(self):
        sag = QFrame()
        sag.setObjectName("sagFormPaneli")
        sag.setStyleSheet(
            "QFrame#sagFormPaneli { background: #F5F9F9; }"
        )
        lay = QVBoxLayout(sag)
        lay.setContentsMargins(72, 60, 72, 50)
        lay.setSpacing(0)

        # Landing'e dön butonu (küçük, sağ üst)
        geri_sar = QHBoxLayout()
        geri_sar.addStretch()
        geri = QPushButton("←  Ana Sayfa")
        geri.setObjectName("ghost")
        geri.setCursor(Qt.CursorShape.PointingHandCursor)
        geri.clicked.connect(self._landing_a_don)
        geri_sar.addWidget(geri)
        lay.addLayout(geri_sar)

        lay.addSpacing(14)

        rozet = QLabel("HESABINIZA GİRİN")
        rozet.setObjectName("badge")
        rozet.setStyleSheet(
            "background: rgba(10, 147, 150, 0.14); color: #005F73;"
            " padding: 5px 12px; border-radius: 12px;"
            " font-size: 11px; font-weight: 700; letter-spacing: 0.4px;"
        )
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()
        lay.addLayout(rozet_sar)

        lay.addSpacing(10)

        hos_geldiniz = QLabel("Hoş Geldiniz 👋")
        hos_geldiniz.setStyleSheet(
            "font-size: 28px; font-weight: 800; color: #0B1F2A;"
            " background: transparent;"
        )
        aciklama = QLabel(
            "Devam etmek için hesabınıza giriş yapın veya "
            "yeni bir kayıt oluşturun."
        )
        aciklama.setStyleSheet(
            "color: #64748B; font-size: 13px; background: transparent;"
        )
        aciklama.setWordWrap(True)

        lay.addWidget(hos_geldiniz)
        lay.addSpacing(4)
        lay.addWidget(aciklama)
        lay.addSpacing(24)

        # Sekmeler
        self.tabs = QTabWidget()
        self.tabs.addTab(self._hasta_giris_tab(),  "Hasta Girişi")
        self.tabs.addTab(self._hasta_kayit_tab(),  "Kayıt Ol")
        self.tabs.addTab(self._doktor_giris_tab(), "Doktor")
        self.tabs.addTab(self._admin_giris_tab(),  "Admin")
        lay.addWidget(self.tabs)
        lay.addStretch()

        return sag

    # ------------------ FORM YARDIMCISI ------------------
    def _form_alani(self, label_metin, placeholder, sifre=False):
        kap = QWidget()
        v = QVBoxLayout(kap)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        lbl = QLabel(label_metin)
        lbl.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        ie = QLineEdit()
        ie.setPlaceholderText(placeholder)
        ie.setMinimumHeight(46)
        if sifre:
            ie.setEchoMode(QLineEdit.EchoMode.Password)
        v.addWidget(lbl)
        v.addWidget(ie)
        return kap, ie

    def _ipucu(self, metin):
        lbl = QLabel(metin)
        lbl.setStyleSheet(
            "color: #64748B; font-size: 11px; background: transparent;"
        )
        lbl.setWordWrap(True)
        return lbl

    def _buton(self, metin):
        btn = QPushButton(metin)
        btn.setObjectName("primaryLg")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(48)
        return btn

    # ------------------ HASTA GİRİŞİ ------------------
    def _hasta_giris_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(24, 28, 24, 24)
        l.setSpacing(16)

        tc_k, self.gtc = self._form_alani(
            "TC Kimlik No", "11 haneli TC Kimlik numaranız")
        tel_k, self.gtel = self._form_alani(
            "Telefon Numarası", "05XX XXX XX XX")

        btn = self._buton("Giriş Yap")
        btn.clicked.connect(self.hasta_giris_yap)

        ipucu = self._ipucu(
            "ℹ  Henüz hesabınız yoksa üstteki \"Kayıt Ol\" "
            "sekmesinden kayıt olabilirsiniz."
        )

        l.addWidget(tc_k)
        l.addWidget(tel_k)
        l.addSpacing(6)
        l.addWidget(btn)
        l.addWidget(ipucu)
        l.addStretch()
        return w

    # ------------------ KAYIT ------------------
    def _hasta_kayit_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(24, 28, 24, 24)
        l.setSpacing(16)

        ad_k, self.kad = self._form_alani(
            "Ad Soyad", "Adınız ve soyadınız")
        tc_k, self.ktc = self._form_alani(
            "TC Kimlik No", "11 haneli TC Kimlik numaranız")
        tel_k, self.ktel = self._form_alani(
            "Telefon", "05XX XXX XX XX")

        btn = self._buton("Kayıt Ol")
        btn.clicked.connect(self.hasta_kayit_ol)

        ipucu = self._ipucu(
            "ℹ  Kayıt olduktan sonra TC ve telefon bilginizle "
            "giriş yapabilirsiniz."
        )

        l.addWidget(ad_k)
        l.addWidget(tc_k)
        l.addWidget(tel_k)
        l.addSpacing(6)
        l.addWidget(btn)
        l.addWidget(ipucu)
        l.addStretch()
        return w

    # ------------------ DOKTOR GİRİŞİ ------------------
    def _doktor_giris_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(24, 28, 24, 24)
        l.setSpacing(16)

        kul_k, self.dkul = self._form_alani(
            "Doktor Kullanıcı Adı", "örn. ayse.kaya")
        sif_k, self.dsif = self._form_alani(
            "Şifre", "••••••••", sifre=True)

        btn = self._buton("Doktor Girişi")
        btn.clicked.connect(self.doktor_giris_yap)

        ipucu = self._ipucu(
            "ℹ  Demo hesap:  kullanıcı adı  ayse.kaya   /   şifre  doktor123"
        )

        l.addWidget(kul_k)
        l.addWidget(sif_k)
        l.addSpacing(6)
        l.addWidget(btn)
        l.addWidget(ipucu)
        l.addStretch()
        return w

    # ------------------ ADMIN GİRİŞİ ------------------
    def _admin_giris_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(24, 28, 24, 24)
        l.setSpacing(16)

        kul_k, self.akul = self._form_alani("Kullanıcı Adı", "admin")
        sif_k, self.asif = self._form_alani("Şifre", "••••••••", sifre=True)

        btn = self._buton("Yönetici Girişi")
        btn.clicked.connect(self.admin_giris_yap)

        ipucu = self._ipucu(
            "ℹ  Demo hesap:  kullanıcı adı  admin   /   şifre  admin123"
        )

        l.addWidget(kul_k)
        l.addWidget(sif_k)
        l.addSpacing(6)
        l.addWidget(btn)
        l.addWidget(ipucu)
        l.addStretch()
        return w

    # ============================================================
    # Olaylar
    # ============================================================
    def hasta_giris_yap(self):
        tc = self.gtc.text().strip()
        tel = self.gtel.text().strip()
        if not tc or not tel:
            if not tc:
                flash_error(self.gtc)
            if not tel:
                flash_error(self.gtel)
            self.toast.goster("Lütfen tüm alanları doldurunuz.", "error")
            return

        # Loading göster, işi bir sonraki event loop tick'ine ertele
        self.loading.goster("Giriş yapılıyor...")
        QTimer.singleShot(
            280, lambda: self._hasta_giris_devam(tc, tel))

    def _hasta_giris_devam(self, tc, tel):
        hasta = self.sistem.hasta_giris(tc, tel)
        if not hasta:
            self.loading.kapat()
            flash_error(self.gtc)
            flash_error(self.gtel)
            self.toast.goster(
                "TC veya telefon bilgileri hatalı", "error")
            return

        # Session'ı başlat — panel guard'ı bu role göre doğrulayacak
        Session.login(hasta, Session.ROLE_HASTA)

        ilk_ad = hasta.ad.split()[0] if hasta.ad.split() else hasta.ad
        self.loading.success(f"✓ Hoş geldin, {ilk_ad}", sure=600)
        QTimer.singleShot(720, lambda: self._hasta_paneli_ac(ilk_ad))

    def _hasta_paneli_ac(self, ilk_ad):
        """Router üzerinden panel aç — rol Session'dan okunur."""
        self.hasta_penceresi = panele_yonlendir(
            self.sistem,
            welcome_msg=f"✓ Hoş geldin, {ilk_ad}!",
        )
        self.hasta_penceresi.showMaximized()
        self.close()

    def hasta_kayit_ol(self):
        ad = self.kad.text().strip()
        tc = self.ktc.text().strip()
        tel = self.ktel.text().strip()

        self.loading.goster("Kayıt oluşturuluyor...")
        QTimer.singleShot(
            260, lambda: self._hasta_kayit_devam(ad, tc, tel))

    def _hasta_kayit_devam(self, ad, tc, tel):
        try:
            self.sistem.hasta_ekle(ad, tc, tel)
            self.loading.success("✓ Kayıt tamamlandı", sure=700)
            QTimer.singleShot(820, lambda: self._kayit_sonrasi(tc, tel))
        except ValueError as e:
            self.loading.kapat()
            mesaj = str(e)
            if "TC" in mesaj or "tc" in mesaj.lower():
                flash_error(self.ktc)
            elif "Telefon" in mesaj or "telefon" in mesaj.lower():
                flash_error(self.ktel)
            else:
                if not ad: flash_error(self.kad)
                if not tc: flash_error(self.ktc)
                if not tel: flash_error(self.ktel)
            self.toast.goster(mesaj, "error", sure=3600)

    def _kayit_sonrasi(self, tc, tel):
        self.tabs.setCurrentIndex(0)
        self.gtc.setText(tc)
        self.gtel.setText(tel)
        self.kad.clear()
        self.ktc.clear()
        self.ktel.clear()
        self.toast.goster(
            "✓ Kaydınız oluşturuldu. Şimdi giriş yapabilirsiniz.",
            "success", sure=3200)

    def doktor_giris_yap(self):
        kul = self.dkul.text().strip()
        sif = self.dsif.text().strip()
        if not kul or not sif:
            if not kul: flash_error(self.dkul)
            if not sif: flash_error(self.dsif)
            self.toast.goster(
                "Kullanıcı adı ve şifre gerekli", "error")
            return

        self.loading.goster("Doğrulanıyor...")
        QTimer.singleShot(
            280, lambda: self._doktor_giris_devam(kul, sif))

    def _doktor_giris_devam(self, kul, sif):
        doktor = self.sistem.doktor_giris(kul, sif)
        if not doktor:
            self.loading.kapat()
            flash_error(self.dkul)
            flash_error(self.dsif)
            self.toast.goster(
                "Kullanıcı adı veya şifre hatalı", "error")
            return

        # Session'ı başlat
        Session.login(doktor, Session.ROLE_DOKTOR)

        self.loading.success("✓ Giriş başarılı", sure=600)
        QTimer.singleShot(720, self._doktor_paneli_ac)

    def _doktor_paneli_ac(self):
        self.doktor_penceresi = panele_yonlendir(self.sistem)
        self.doktor_penceresi.showMaximized()
        self.close()

    def admin_giris_yap(self):
        kul = self.akul.text().strip()
        sif = self.asif.text().strip()
        if not kul or not sif:
            if not kul: flash_error(self.akul)
            if not sif: flash_error(self.asif)
            self.toast.goster(
                "Kullanıcı adı ve şifre gerekli", "error")
            return

        self.loading.goster("Doğrulanıyor...")
        QTimer.singleShot(
            280, lambda: self._admin_giris_devam(kul, sif))

    def _admin_giris_devam(self, kul, sif):
        if self.sistem.admin_giris(kul, sif):
            # Admin için user objesi yok — basit dict ile session doldurulur
            Session.login(
                {"kullanici_adi": kul}, Session.ROLE_ADMIN)
            self.loading.success("✓ Giriş başarılı", sure=600)
            QTimer.singleShot(720, self._admin_paneli_ac)
        else:
            self.loading.kapat()
            flash_error(self.akul)
            flash_error(self.asif)
            self.toast.goster(
                "Yönetici bilgileri hatalı", "error")

    def _admin_paneli_ac(self):
        self.admin_penceresi = panele_yonlendir(self.sistem)
        self.admin_penceresi.showMaximized()
        self.close()

    def _landing_a_don(self):
        """Kullanıcı ana sayfaya dönmek isterse LandingWindow'u tekrar açar."""
        from ui.landing_window import LandingWindow
        self.landing_penceresi = LandingWindow(self.db)
        self.landing_penceresi.showMaximized()
        self.close()

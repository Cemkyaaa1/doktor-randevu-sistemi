"""
HastaPanel - Modern, premium hasta paneli.
- Beyaz top bar: logo + breadcrumb + profil kartı + çıkış
- Hero welcome satırı (gradient) + kompakt hasta bilgileri kartı
- 4 mini istatistik kartı
- Randevu oluştur: filtre toolbar (branş + arama) + doktor grid
  → doktor seçilince modal (RandevuDialog) açılır
- Randevularım: badge'li tablo veya EmptyState
- Global: drop shadow + Toast bildirim
"""
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QScrollArea, QGridLayout, QHeaderView, QLineEdit,
    QSizePolicy, QCalendarWidget,
)
from PySide6.QtCore import Qt, QTimer, QDate
from PySide6.QtGui import QTextCharFormat, QColor

from ui.components import (
    DoktorKarti, StatMini, EmptyState, RandevuDialog, Toast, golge_efekti,
    durum_badge_widget, ThemeToggle, HastaProfilDialog,
)
from models.randevu_sistemi import RandevuSistemi
from utils.helpers import tarih_formatla, tc_maskele


class HastaPanel(QMainWindow):
    def __init__(self, sistem, hasta, welcome_msg=None):
        super().__init__()
        # Rol guard'ı — yetkisiz açılımı engeller (router üzerinden gelmeli)
        from models.session import Session
        Session.require_role(Session.ROLE_HASTA)

        self.sistem = sistem
        self.hasta = hasta
        self._tum_doktorlar = []  # arama cache

        self.setWindowTitle(f"Hasta Paneli — {hasta.ad}")
        self.resize(1340, 860)
        self._favori_idleri = set()  # _doktorlari_yukle bunu okuyacak
        self._kur_ui()
        self._favorileri_yukle()     # favori_idleri'ni gerçek set'e doldurur
        self._doktorlari_yukle()     # favori_mi durumunu doğru gösterir
        self._randevularimi_yukle()
        # Panel tamamen çizildikten sonra hatırlatmaları kontrol et
        QTimer.singleShot(800, self._hatirlatmalari_kontrol_et)
        # Login'den gelen hoş geldin toast'ı (opsiyonel)
        if welcome_msg:
            QTimer.singleShot(
                600, lambda: self.toast.goster(welcome_msg, "success", 3000))

    # ============================================================
    # KÖK
    # ============================================================
    def _kur_ui(self):
        central = QWidget()
        central.setObjectName("hastaKok")
        # BG app-level QSS'ten (QWidget#hastaKok)
        self.setCentralWidget(central)

        ana = QVBoxLayout(central)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        ana.addWidget(self._ust_bar())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Stil app QSS'ten (QScrollArea genel kuralı)

        icerik = QWidget()
        icerik.setObjectName("hastaIcerik")
        # BG app-level QSS'ten (QWidget#hastaIcerik)
        l = QVBoxLayout(icerik)
        l.setContentsMargins(36, 28, 36, 32)
        l.setSpacing(22)

        l.addLayout(self._hero_satiri())
        l.addLayout(self._stat_satiri())
        l.addWidget(self._favori_karti())
        l.addWidget(self._randevu_karti())
        l.addWidget(self._takvim_karti())
        l.addWidget(self._randevularim_karti())

        scroll.setWidget(icerik)
        ana.addWidget(scroll, 1)

        # Toast widget — central'ın üstüne bindirilir
        self.toast = Toast(central)

    # ============================================================
    # TOP BAR
    # ============================================================
    def _ust_bar(self):
        bar = QFrame()
        bar.setObjectName("hastaTopBar")
        bar.setFixedHeight(86)
        # BG app-level QSS'ten (QFrame#hastaTopBar)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(36, 0, 36, 0)
        lay.setSpacing(16)

        # SOL: Logo + marka + breadcrumb
        sol = QHBoxLayout()
        sol.setSpacing(12)

        logo = QLabel("⚕")
        logo.setFixedSize(46, 46)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 22px; font-weight: 800;
            border-radius: 13px;
        """)

        brand_v = QVBoxLayout()
        brand_v.setSpacing(2)
        brand = QLabel("Sağlık Grubu")
        brand.setObjectName("brandText")
        # Renk app QSS'ten; burada sadece boyut
        brand.setStyleSheet(
            "font-size: 17px; font-weight: 800; background: transparent;"
        )
        crumb = QLabel("Ana Sayfa  /  Hasta Paneli")
        crumb.setObjectName("brandSub")
        crumb.setStyleSheet(
            "font-size: 11px; font-weight: 600;"
            " background: transparent; letter-spacing: 0.3px;"
        )
        brand_v.addWidget(brand)
        brand_v.addWidget(crumb)

        sol.addWidget(logo)
        sol.addSpacing(2)
        sol.addLayout(brand_v)
        lay.addLayout(sol)
        lay.addStretch()

        # SAĞ: Profil mini kart + Çıkış
        prof = QFrame()
        prof.setObjectName("profKart")
        # Stil app-level QSS'ten (QFrame#profKart + :hover)
        pl = QHBoxLayout(prof)
        pl.setContentsMargins(10, 6, 16, 6)
        pl.setSpacing(10)

        p_avatar = QLabel(self._initials(self.hasta.ad))
        p_avatar.setFixedSize(38, 38)
        p_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p_avatar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 13px; font-weight: 800;
            border-radius: 19px;
        """)

        p_v = QVBoxLayout()
        p_v.setSpacing(1)
        p_ad = QLabel(self.hasta.ad)
        p_ad.setObjectName("profileName")
        # Renk app QSS'ten (QLabel#profileName)
        p_ad.setStyleSheet(
            "font-size: 13px; font-weight: 800; background: transparent;"
        )
        p_rol = QLabel("HASTA")
        p_rol.setStyleSheet(
            "color: #64748B; font-size: 9px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.8px;"
        )
        p_v.addWidget(p_ad)
        p_v.addWidget(p_rol)

        pl.addWidget(p_avatar)
        pl.addLayout(p_v)

        cikis = QPushButton("Çıkış")
        cikis.setObjectName("secondary")
        cikis.setCursor(Qt.CursorShape.PointingHandCursor)
        cikis.setFixedHeight(40)
        cikis.setMinimumWidth(90)
        cikis.clicked.connect(self.cikis_yap)

        tema_btn = ThemeToggle()

        # Sağlık Asistanı butonu — rule-based chat danışmanı
        asistan_btn = QPushButton("🤖  Asistan")
        asistan_btn.setObjectName("secondary")
        asistan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        asistan_btn.setFixedHeight(40)
        asistan_btn.setMinimumWidth(120)
        asistan_btn.setToolTip(
            "Sağlık Asistanı — randevularınız hakkında sohbet edin")
        asistan_btn.clicked.connect(self._asistan_ac)

        lay.addWidget(prof)
        lay.addWidget(asistan_btn)
        lay.addWidget(tema_btn)
        lay.addWidget(cikis)
        return bar

    def _asistan_ac(self):
        """Sağlık Asistanı chat modal'ını açar."""
        from ui.asistan import AsistanDialog
        dlg = AsistanDialog(self.sistem, self.hasta, parent=self)
        dlg.exec()

    # ============================================================
    # HERO SATIRI (Welcome + Hasta Bilgi)
    # ============================================================
    def _hero_satiri(self):
        satir = QHBoxLayout()
        satir.setSpacing(22)
        satir.addWidget(self._welcome_karti(), 1)
        satir.addWidget(self._hasta_bilgi_karti())
        return satir

    def _welcome_karti(self):
        hero = QFrame()
        hero.setObjectName("welcomeHero")
        hero.setStyleSheet("""
            QFrame#welcomeHero {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.6 #088185, stop:1 #005F73);
                border: none;
                border-radius: 20px;
            }
        """)
        hero.setMinimumHeight(220)

        lay = QHBoxLayout(hero)
        lay.setContentsMargins(34, 28, 20, 28)
        lay.setSpacing(20)

        v = QVBoxLayout()
        v.setSpacing(10)

        rozet = QLabel("⚕  HASTA PANELİ")
        rozet.setStyleSheet("""
            color: white;
            background: rgba(255,255,255,0.18);
            padding: 5px 12px;
            border-radius: 12px;
            font-size: 10px;
            font-weight: 800;
            letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()

        ilk_ad = (self.hasta.ad.split()[0]
                  if self.hasta.ad.split() else self.hasta.ad)
        bs = QLabel(f"Merhaba, {ilk_ad} 👋")
        bs.setStyleSheet(
            "color: white; font-size: 30px; font-weight: 800;"
            " background: transparent;"
        )

        alt = QLabel(
            "Sağlığınız bizim için önemli. Aşağıdan kolayca\n"
            "online randevunuzu oluşturabilirsiniz."
        )
        alt.setStyleSheet(
            "color: rgba(255,255,255,0.88); font-size: 13px;"
            " background: transparent;"
        )

        pill_row = QHBoxLayout()
        pill_row.setSpacing(10)
        self.hero_pill_aktif = self._hero_pill("📅", "0 aktif randevu")
        self.hero_pill_doktor = self._hero_pill("👨‍⚕️", "0 uzman doktor")
        self.hero_pill_son = self._hero_pill("🕐", "Son randevu: —")
        pill_row.addWidget(self.hero_pill_aktif)
        pill_row.addWidget(self.hero_pill_doktor)
        pill_row.addWidget(self.hero_pill_son)
        pill_row.addStretch()

        v.addLayout(rozet_sar)
        v.addSpacing(2)
        v.addWidget(bs)
        v.addWidget(alt)
        v.addStretch()
        v.addLayout(pill_row)

        dek = QLabel("⚕")
        dek.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dek.setFixedWidth(220)
        dek.setStyleSheet(
            "color: rgba(255,255,255,0.14); font-size: 170px;"
            " background: transparent; font-weight: 700;"
        )

        lay.addLayout(v, 1)
        lay.addWidget(dek)

        # Drop shadow
        golge_efekti(hero, blur=38, dy=10, alpha=48, renk=(10, 95, 115))
        return hero

    def _hero_pill(self, ikon, metin):
        p = QFrame()
        p.setObjectName("heroPill")
        p.setStyleSheet("""
            QFrame#heroPill {
                background: rgba(255,255,255,0.18);
                border: 1px solid rgba(255,255,255,0.24);
                border-radius: 14px;
            }
        """)
        p.setFixedHeight(34)
        l = QHBoxLayout(p)
        l.setContentsMargins(12, 0, 14, 0)
        l.setSpacing(6)
        ik = QLabel(ikon)
        ik.setStyleSheet(
            "color: white; font-size: 13px; background: transparent;"
        )
        txt = QLabel(metin)
        txt.setStyleSheet(
            "color: white; font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        l.addWidget(ik)
        l.addWidget(txt)
        setattr(p, "_text_lbl", txt)
        return p

    def _hero_pill_guncelle(self, pill: QFrame, metin: str):
        lbl = getattr(pill, "_text_lbl", None)
        if lbl is not None:
            lbl.setText(metin)

    def _hasta_bilgi_karti(self):
        k = QFrame()
        k.setObjectName("softCard")
        k.setMinimumWidth(340)
        k.setMaximumWidth(380)
        l = QVBoxLayout(k)
        l.setContentsMargins(24, 22, 24, 20)
        l.setSpacing(14)

        head = QHBoxLayout()
        h_baslik = QLabel("Profil Bilgilerim")
        h_baslik.setObjectName("cardTitle")
        h_baslik.setStyleSheet(
            "font-size: 14px; font-weight: 800; background: transparent;"
        )
        h_badge = QLabel("● AKTİF")
        h_badge.setStyleSheet("""
            color: #059669; background: #D1FAE5;
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.4px;
        """)
        head.addWidget(h_baslik)
        head.addStretch()
        head.addWidget(h_badge)

        av_row = QHBoxLayout()
        av_row.setSpacing(14)
        avatar = QLabel(self._initials(self.hasta.ad))
        avatar.setFixedSize(58, 58)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 19px; font-weight: 800;
            border-radius: 29px;
        """)
        name_v = QVBoxLayout()
        name_v.setSpacing(3)
        nm = QLabel(self.hasta.ad)
        nm.setObjectName("profileName")
        nm.setStyleSheet(
            "font-size: 15px; font-weight: 800; background: transparent;"
        )
        nm.setWordWrap(True)
        no = QLabel(f"Hasta No  #{self.hasta.hasta_id:05d}")
        no.setStyleSheet(
            "color: #64748B; font-size: 11px; font-weight: 600;"
            " background: transparent;"
        )
        name_v.addWidget(nm)
        name_v.addWidget(no)
        av_row.addWidget(avatar)
        av_row.addLayout(name_v, 1)

        sep = QFrame()
        sep.setStyleSheet("background: #EEF3F4; border: none;")
        sep.setFixedHeight(1)

        blocks = QVBoxLayout()
        blocks.setSpacing(10)
        for ikon, etiket, deger in [
            ("🆔", "TC KİMLİK",  tc_maskele(self.hasta.tc)),
            ("📞", "TELEFON",    self.hasta.telefon),
            ("📧", "E-POSTA",    "Belirtilmemiş"),
        ]:
            blocks.addLayout(self._bilgi_satiri(ikon, etiket, deger))

        act = QPushButton("Profili Görüntüle")
        act.setObjectName("secondary")
        act.setCursor(Qt.CursorShape.PointingHandCursor)
        act.setFixedHeight(40)
        act.clicked.connect(self._profili_goster)

        l.addLayout(head)
        l.addLayout(av_row)
        l.addWidget(sep)
        l.addLayout(blocks)
        l.addStretch()
        l.addWidget(act)

        # Shadow
        golge_efekti(k)
        return k

    def _bilgi_satiri(self, ikon, etiket, deger):
        r = QHBoxLayout()
        r.setSpacing(12)
        ik_kap = QFrame()
        ik_kap.setFixedSize(34, 34)
        ik_kap.setStyleSheet("""
            background: #E8F5F4;
            border: none;
            border-radius: 10px;
        """)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ik_lbl = QLabel(ikon)
        ik_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ik_lbl.setStyleSheet(
            "color: #0A9396; font-size: 14px; background: transparent;"
        )
        ikl.addWidget(ik_lbl)

        v = QVBoxLayout()
        v.setSpacing(1)
        et = QLabel(etiket)
        et.setObjectName("labelKey")
        et.setStyleSheet(
            "font-size: 10px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.5px;"
        )
        de = QLabel(deger)
        de.setObjectName("labelValue")
        de.setStyleSheet(
            "font-size: 12px; font-weight: 700; background: transparent;"
        )
        v.addWidget(et)
        v.addWidget(de)

        r.addWidget(ik_kap)
        r.addLayout(v, 1)
        return r

    # ============================================================
    # STAT SATIRI
    # ============================================================
    def _stat_satiri(self):
        satir = QHBoxLayout()
        satir.setSpacing(18)

        self.stat_aktif  = StatMini("📅", "0", "Aktif Randevu",    "#0A9396")
        self.stat_doktor = StatMini("👨‍⚕️", "0", "Uygun Doktor",   "#6366F1")
        self.stat_bugun  = StatMini("📆",
                                    datetime.now().strftime("%d.%m.%Y"),
                                    "Bugünkü Tarih",               "#F59E0B")
        self.stat_son    = StatMini("🕐", "—", "Son İşlem",         "#10B981")

        for s in (self.stat_aktif, self.stat_doktor,
                  self.stat_bugun, self.stat_son):
            satir.addWidget(s)
            golge_efekti(s, blur=22, dy=4, alpha=24)
        return satir

    # ============================================================
    # RANDEVU OLUŞTUR KARTI
    # ============================================================
    def _randevu_karti(self):
        card = QFrame()
        card.setObjectName("softCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(30, 28, 30, 28)
        l.setSpacing(18)

        head_v = QVBoxLayout()
        head_v.setSpacing(4)
        rozet = QLabel("RANDEVU OLUŞTUR")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()
        baslik = QLabel("Uzman Doktorlarımız")
        baslik.setStyleSheet(
            "color: #0B1F2A; font-size: 22px; font-weight: 800;"
            " background: transparent;"
        )
        alt = QLabel("Doktor kartına tıklayarak randevu modalını açın. "
                     "Tarih ve saat seçimi modal içinden yapılır.")
        alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        head_v.addLayout(rozet_sar)
        head_v.addSpacing(4)
        head_v.addWidget(baslik)
        head_v.addWidget(alt)
        l.addLayout(head_v)

        # ===================== FİLTRE TOOLBAR =====================
        tb = QFrame()
        tb.setObjectName("filterBar")
        tb.setStyleSheet("""
            QFrame#filterBar {
                background: #F5F9F9;
                border: 1px solid #EEF3F4;
                border-radius: 14px;
            }
        """)
        tl = QHBoxLayout(tb)
        tl.setContentsMargins(14, 10, 14, 10)
        tl.setSpacing(8)

        # -------- Branş --------
        b_ik = QLabel("🎯")
        b_ik.setStyleSheet(
            "color: #0A9396; font-size: 15px; background: transparent;"
        )
        b_lbl = QLabel("BRANŞ")
        b_lbl.setStyleSheet(
            "color: #64748B; font-size: 10px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.5px;"
        )
        self.brans_combo = QComboBox()
        self.brans_combo.addItem("Tüm Branşlar", None)
        for b in RandevuSistemi.BRANSLAR:
            self.brans_combo.addItem(b, b)
        self.brans_combo.setMinimumWidth(180)
        self.brans_combo.setFixedHeight(40)
        self.brans_combo.currentIndexChanged.connect(self._doktorlari_yukle)

        # -------- Sıralama --------
        sir_ik = QLabel("↕")
        sir_ik.setStyleSheet(
            "color: #0A9396; font-size: 17px; font-weight: 800;"
            " background: transparent;"
        )
        sir_lbl = QLabel("SIRALA")
        sir_lbl.setStyleSheet(
            "color: #64748B; font-size: 10px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.5px;"
        )
        self.sira_combo = QComboBox()
        self.sira_combo.addItem("Varsayılan",        None)
        self.sira_combo.addItem("Ad (A-Z)",          "alfabetik")
        self.sira_combo.addItem("En Erken Randevu",  "en_erken")
        self.sira_combo.setMinimumWidth(180)
        self.sira_combo.setFixedHeight(40)
        self.sira_combo.currentIndexChanged.connect(
            self._doktorlari_filtrele)

        # -------- Sadece Müsaitler toggle (tema-duyarlı QSS) --------
        self.musait_btn = QPushButton("● Sadece Müsaitler")
        self.musait_btn.setObjectName("musaitToggle")
        self.musait_btn.setCheckable(True)
        self.musait_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.musait_btn.setFixedHeight(40)
        # Stil app-level QSS'ten (QPushButton#musaitToggle)
        self.musait_btn.toggled.connect(self._doktorlari_filtrele)

        # -------- Arama --------
        s_ik = QLabel("🔍")
        s_ik.setStyleSheet(
            "color: #0A9396; font-size: 15px; background: transparent;"
        )
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Doktor adı veya branş ile ara...")
        self.arama.setMinimumWidth(200)
        self.arama.setFixedHeight(40)
        self.arama.textChanged.connect(self._doktorlari_filtrele)

        # -------- Layout birleştirme --------
        def _vsep():
            v = QFrame()
            v.setStyleSheet("background: #E1E8ED; border: none;")
            v.setFixedSize(1, 24)
            return v

        tl.addWidget(b_ik)
        tl.addWidget(b_lbl)
        tl.addWidget(self.brans_combo)
        tl.addSpacing(6); tl.addWidget(_vsep()); tl.addSpacing(6)

        tl.addWidget(sir_ik)
        tl.addWidget(sir_lbl)
        tl.addWidget(self.sira_combo)
        tl.addSpacing(6); tl.addWidget(_vsep()); tl.addSpacing(6)

        tl.addWidget(self.musait_btn)
        tl.addSpacing(6); tl.addWidget(_vsep()); tl.addSpacing(6)

        tl.addWidget(s_ik)
        tl.addWidget(self.arama, 1)
        l.addWidget(tb)

        # Grid
        self.doktor_grid_host = QWidget()
        self.doktor_grid_host.setStyleSheet("background: transparent;")
        self.doktor_grid = QGridLayout(self.doktor_grid_host)
        self.doktor_grid.setSpacing(18)
        self.doktor_grid.setContentsMargins(0, 4, 0, 4)
        l.addWidget(self.doktor_grid_host)

        golge_efekti(card, blur=28, dy=6, alpha=30)
        return card

    # ============================================================
    # FAVORİ DOKTORLARIM KARTI
    # ============================================================
    def _favori_karti(self):
        card = QFrame()
        card.setObjectName("softCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(30, 28, 30, 28)
        l.setSpacing(18)

        # Header
        head_v = QVBoxLayout()
        head_v.setSpacing(4)
        rozet = QLabel("⭐  FAVORİ DOKTORLARIM")
        rozet.setStyleSheet("""
            color: #92400E; background: #FEF3C7;
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()

        baslik = QLabel("Favori Doktorlarım")
        baslik.setStyleSheet(
            "color: #0B1F2A; font-size: 22px; font-weight: 800;"
            " background: transparent;"
        )
        self.fav_alt = QLabel(
            "Favorilerinize eklediğiniz doktorlar burada listelenir."
        )
        self.fav_alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        head_v.addLayout(rozet_sar)
        head_v.addSpacing(4)
        head_v.addWidget(baslik)
        head_v.addWidget(self.fav_alt)
        l.addLayout(head_v)

        # Grid (doktor kartları ya da empty state burada render edilir)
        self.fav_grid_host = QWidget()
        self.fav_grid_host.setStyleSheet("background: transparent;")
        self.fav_grid = QGridLayout(self.fav_grid_host)
        self.fav_grid.setSpacing(18)
        self.fav_grid.setContentsMargins(0, 4, 0, 4)
        l.addWidget(self.fav_grid_host)

        golge_efekti(card, blur=28, dy=6, alpha=30)
        return card

    def _favorileri_yukle(self):
        """Favori doktorları çeker, _favori_idleri set'ini tazeler,
        favori grid'ini yeniden render eder."""
        favoriler = self.sistem.hasta_favorileri(self.hasta.hasta_id)
        self._favori_idleri = {d.doktor_id for d in favoriler}

        # Grid'i temizle
        while self.fav_grid.count():
            it = self.fav_grid.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        if hasattr(self, "fav_alt"):
            self.fav_alt.setText(
                f"{len(favoriler)} favori doktorunuz bulunuyor."
                if favoriler else
                "Henüz favori doktorunuz yok."
            )

        if not favoriler:
            es = EmptyState(
                "⭐",
                "Henüz favori doktorunuz yok",
                "Aşağıdaki doktor kartlarında sağ üstteki ☆ ikonuna "
                "basarak istediğiniz doktoru favorilerinize "
                "ekleyebilirsiniz.",
            )
            self.fav_grid.addWidget(es, 0, 0, 1, 3)
            return

        cols = 3
        for i, d in enumerate(favoriler):
            kart = DoktorKarti(
                d,
                deneyim=self._deneyim_tahmin(d),
                favori_mi=True,
            )
            kart.secildi.connect(self._doktor_sec)
            kart.favori_degisti.connect(self._fav_toggle)
            self.fav_grid.addWidget(kart, i // cols, i % cols)

    def _fav_toggle(self, doktor, yeni_durum):
        """DoktorKarti.favori_degisti sinyalini yakalar; DB'yi günceller,
        toast gösterir ve her iki grid'i (favori + tüm doktorlar) yeniden
        render eder. Böylece ★ durumları senkron kalır."""
        try:
            if yeni_durum:
                self.sistem.favoriye_ekle(
                    self.hasta.hasta_id, doktor.doktor_id)
                self.toast.goster(
                    f"⭐  {doktor.ad} favorilere eklendi",
                    tip="success",
                )
            else:
                self.sistem.favoriden_cikar(
                    self.hasta.hasta_id, doktor.doktor_id)
                self.toast.goster(
                    f"☆  {doktor.ad} favorilerden çıkarıldı",
                    tip="info",
                )
        except ValueError as e:
            self.toast.goster(str(e), tip="error")
            return

        # Her iki grid'i yeniden render et — ★ durumları senkron kalsın
        self._favorileri_yukle()
        self._doktorlari_filtrele()

    # ============================================================
    # TAKVİM KARTI
    # ============================================================
    def _takvim_karti(self):
        card = QFrame()
        card.setObjectName("softCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(30, 28, 30, 28)
        l.setSpacing(18)

        # Header
        head_v = QVBoxLayout()
        head_v.setSpacing(4)
        rozet = QLabel("TAKVİM GÖRÜNÜMÜ")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()
        baslik = QLabel("Randevu Takvimim")
        baslik.setStyleSheet(
            "color: #0B1F2A; font-size: 22px; font-weight: 800;"
            " background: transparent;"
        )
        alt = QLabel(
            "Renklenmiş günler randevu içerir. Bir gün seçerek "
            "o günün randevularını görüntüleyebilirsiniz."
        )
        alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        head_v.addLayout(rozet_sar)
        head_v.addSpacing(4)
        head_v.addWidget(baslik)
        head_v.addWidget(alt)
        l.addLayout(head_v)

        # Body: calendar + side panel
        body = QHBoxLayout()
        body.setSpacing(18)

        self.takvim = QCalendarWidget()
        self.takvim.setGridVisible(False)
        self.takvim.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.takvim.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.takvim.setMinimumHeight(340)
        self.takvim.setNavigationBarVisible(True)
        self.takvim.clicked.connect(self._takvim_gun_secildi)
        self._isaretli_gunler = []

        body.addWidget(self.takvim, 3)
        body.addWidget(self._takvim_yan_panel(), 2)
        l.addLayout(body)

        # Legend
        l.addLayout(self._takvim_legend())

        golge_efekti(card, blur=28, dy=6, alpha=30)
        return card

    def _takvim_yan_panel(self):
        f = QFrame()
        f.setObjectName("takvimYan")
        f.setStyleSheet("""
            QFrame#takvimYan {
                background: #F5F9F9;
                border: 1px solid #EEF3F4;
                border-radius: 14px;
            }
        """)
        f.setMinimumWidth(280)
        l = QVBoxLayout(f)
        l.setContentsMargins(20, 18, 20, 18)
        l.setSpacing(10)

        self._ty_baslik = QLabel("Seçili Gün")
        self._ty_baslik.setStyleSheet(
            "color: #0B1F2A; font-size: 15px; font-weight: 800;"
            " background: transparent;"
        )
        self._ty_alt = QLabel("Takvimden bir gün seçin.")
        self._ty_alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )

        l.addWidget(self._ty_baslik)
        l.addWidget(self._ty_alt)
        l.addSpacing(4)

        # Scrollable list host (basit vbox — az sayıda olacak)
        self._ty_liste = QVBoxLayout()
        self._ty_liste.setSpacing(8)
        l.addLayout(self._ty_liste)
        l.addStretch()
        return f

    def _takvim_legend(self):
        row = QHBoxLayout()
        row.setSpacing(18)
        row.setContentsMargins(2, 6, 2, 0)
        row.addStretch()
        for metin, renk in [
            ("Aktif",         "#059669"),
            ("Beklemede",     "#B45309"),
            ("Süresi Doldu",  "#64748B"),
            ("İptal",         "#DC2626"),
        ]:
            sub = QHBoxLayout()
            sub.setSpacing(6)
            dot = QLabel("●")
            dot.setStyleSheet(
                f"color: {renk}; font-size: 14px; background: transparent;"
            )
            lbl = QLabel(metin)
            lbl.setStyleSheet(
                "color: #64748B; font-size: 11px; font-weight: 700;"
                " background: transparent;"
            )
            sub.addWidget(dot)
            sub.addWidget(lbl)
            row.addLayout(sub)
        row.addStretch()
        return row

    # ---------------- Takvim davranışı ----------------
    @staticmethod
    def _qdate_to_str(qdate):
        return qdate.toString("yyyy-MM-dd")

    def _takvim_isaretle(self):
        """self._tum_randevular_cache üzerinden günleri renklendirir."""
        if not hasattr(self, "takvim"):
            return

        # Önce eski işaretleri temizle
        default_fmt = QTextCharFormat()
        for qd in self._isaretli_gunler:
            self.takvim.setDateTextFormat(qd, default_fmt)
        self._isaretli_gunler = []

        # Grupla: tarih → {durum: sayı}
        date_info = {}
        for r in self._tum_randevular_cache:
            rid, tarih, saat, dad, dbr, durum = r
            date_info.setdefault(tarih, {})
            date_info[tarih][durum] = date_info[tarih].get(durum, 0) + 1

        # Öncelik: aktif > beklemede > gecti > iptal
        oncelik = [
            ("aktif",     "#D1FAE5", "#065F46"),
            ("beklemede", "#FEF3C7", "#92400E"),
            ("gecti",     "#F1F5F9", "#64748B"),
            ("iptal",     "#FEE2E2", "#B91C1C"),
        ]

        for tarih_str, counts in date_info.items():
            try:
                y, m, d = tarih_str.split("-")
                qd = QDate(int(y), int(m), int(d))
            except ValueError:
                continue
            if not qd.isValid():
                continue

            bg = fg = None
            for durum, bgc, fgc in oncelik:
                if counts.get(durum, 0) > 0:
                    bg, fg = bgc, fgc
                    break
            if bg is None:
                continue

            fmt = QTextCharFormat()
            fmt.setBackground(QColor(bg))
            fmt.setForeground(QColor(fg))
            fmt.setFontWeight(700)
            self.takvim.setDateTextFormat(qd, fmt)
            self._isaretli_gunler.append(qd)

    def _takvim_gun_secildi(self, qdate):
        """Sağ panel: o günkü randevuları listeler (cache'ten)."""
        if not hasattr(self, "_tum_randevular_cache"):
            return
        tarih_str = self._qdate_to_str(qdate)
        gun_rand = [r for r in self._tum_randevular_cache if r[1] == tarih_str]

        self._ty_baslik.setText(qdate.toString("dd MMMM yyyy"))

        # Liste temizle
        while self._ty_liste.count():
            it = self._ty_liste.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        if not gun_rand:
            self._ty_alt.setText("ℹ  Bu günde randevunuz yok.")
            return

        self._ty_alt.setText(f"{len(gun_rand)} randevu bulundu")
        for r in gun_rand:
            rid, tarih, saat, dad, dbr, durum = r
            self._ty_liste.addWidget(
                self._takvim_liste_satiri(saat, dad, dbr, durum))

    def _takvim_liste_satiri(self, saat, dad, dbr, durum):
        from utils.helpers import DURUM_PALETI
        p = DURUM_PALETI.get(durum, DURUM_PALETI["iptal"])
        row = QFrame()
        row.setObjectName("takvimRow")
        row.setStyleSheet("""
            QFrame#takvimRow {
                background: white;
                border: 1px solid #EEF3F4;
                border-radius: 10px;
            }
        """)
        rl = QHBoxLayout(row)
        rl.setContentsMargins(12, 10, 12, 10)
        rl.setSpacing(10)

        dot = QLabel("●")
        dot.setStyleSheet(
            f"color: {p['fg']}; font-size: 14px; background: transparent;"
        )

        v = QVBoxLayout()
        v.setSpacing(1)
        s = QLabel(saat)
        s.setStyleSheet(
            "color: #0B1F2A; font-size: 13px; font-weight: 800;"
            " background: transparent;"
        )
        d = QLabel(f"{dad}  —  {dbr}")
        d.setStyleSheet(
            "color: #64748B; font-size: 11px; background: transparent;"
        )
        v.addWidget(s)
        v.addWidget(d)

        rl.addWidget(dot)
        rl.addLayout(v, 1)
        return row

    # ============================================================
    # RANDEVULARIM KARTI
    # ============================================================
    def _randevularim_karti(self):
        card = QFrame()
        card.setObjectName("softCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(30, 28, 30, 28)
        l.setSpacing(18)

        head = QHBoxLayout()
        hv = QVBoxLayout()
        hv.setSpacing(4)
        rozet = QLabel("GEÇMİŞ & AKTİF")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rozet_sar = QHBoxLayout()
        rozet_sar.addWidget(rozet)
        rozet_sar.addStretch()
        baslik = QLabel("Randevularım")
        baslik.setStyleSheet(
            "color: #0B1F2A; font-size: 22px; font-weight: 800;"
            " background: transparent;"
        )
        alt = QLabel("Tüm randevu geçmişinizi buradan yönetebilirsiniz.")
        alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        hv.addLayout(rozet_sar)
        hv.addSpacing(4)
        hv.addWidget(baslik)
        hv.addWidget(alt)

        yenile = QPushButton("🔄  Yenile")
        yenile.setObjectName("secondary")
        yenile.setCursor(Qt.CursorShape.PointingHandCursor)
        yenile.setFixedHeight(42)
        yenile.setMinimumWidth(130)
        yenile.clicked.connect(self._randevularimi_yukle)

        head.addLayout(hv)
        head.addStretch()
        head.addWidget(yenile)
        l.addLayout(head)

        self.rand_tablo = QTableWidget(0, 6)
        self.rand_tablo.setHorizontalHeaderLabels(
            ["TARİH", "SAAT", "DOKTOR", "BRANŞ", "DURUM", "İŞLEM"]
        )
        self.rand_tablo.verticalHeader().setVisible(False)
        self.rand_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.rand_tablo.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.rand_tablo.setShowGrid(False)
        self.rand_tablo.setAlternatingRowColors(True)
        # Per-column resize
        rh = self.rand_tablo.horizontalHeader()
        rh.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)       # TARİH
        rh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)       # SAAT
        rh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)     # DOKTOR
        rh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)     # BRANŞ
        rh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)       # DURUM
        rh.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)       # İŞLEM
        self.rand_tablo.setColumnWidth(0, 110)
        self.rand_tablo.setColumnWidth(1, 80)
        self.rand_tablo.setColumnWidth(4, 170)
        self.rand_tablo.setColumnWidth(5, 140)
        self.rand_tablo.setMinimumHeight(320)

        self.rand_empty = EmptyState(
            "📅",
            "Henüz randevunuz yok",
            "Hemen yukarıdan doktor seçerek ilk randevunuzu oluşturabilirsiniz.",
        )
        self.rand_empty.setMinimumHeight(260)

        l.addWidget(self.rand_tablo)
        l.addWidget(self.rand_empty)

        golge_efekti(card, blur=28, dy=6, alpha=30)
        return card

    # ============================================================
    # VERİ YÜKLEME
    # ============================================================
    def _doktorlari_yukle(self):
        brans = self.brans_combo.currentData()
        self._tum_doktorlar = (
            self.sistem.bransa_gore_doktorlar(brans)
            if brans else self.sistem.tum_doktorlar()
        )
        self._doktorlari_filtrele()
        self.stat_doktor.setDeger(len(self._tum_doktorlar))
        self._hero_pill_guncelle(
            self.hero_pill_doktor,
            f"{len(self._tum_doktorlar)} uzman doktor")

    def _doktorlari_filtrele(self):
        """Pipeline: arama → (opsiyonel en-erken hesabı) → müsait filter
        → sıralama → render. Hiç sonuç yoksa EmptyState."""
        # Grid temizle
        while self.doktor_grid.count():
            it = self.doktor_grid.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        arama = (self.arama.text()
                 if hasattr(self, "arama") else "").strip().lower()
        sira_mod = (self.sira_combo.currentData()
                    if hasattr(self, "sira_combo") else None)
        sadece_musait = (self.musait_btn.isChecked()
                         if hasattr(self, "musait_btn") else False)

        # 1) Arama (metin) filtresi
        goster = [
            d for d in self._tum_doktorlar
            if not arama
            or arama in d.ad.lower()
            or arama in d.uzmanlik.lower()
        ]

        # 2) En erken uygun randevu haritası (gerekliyse)
        en_erken_map = {}
        if sadece_musait or sira_mod == "en_erken":
            en_erken_map = self.sistem.en_erken_randevu_hepsi(goster)

        # 3) Müsait filtresi
        if sadece_musait:
            goster = [
                d for d in goster
                if en_erken_map.get(d.doktor_id) is not None
            ]

        # 4) Sıralama
        if sira_mod == "alfabetik":
            goster.sort(
                key=lambda d: d.ad.replace("Dr.", "").strip().lower())
        elif sira_mod == "en_erken":
            def _key(d):
                e = en_erken_map.get(d.doktor_id)
                # Uygun slot bulamayanlar en sona
                if e is None:
                    return (1, "9999-12-31", "23:59")
                return (0, e[0], e[1])
            goster.sort(key=_key)

        # 5) Empty state
        if not goster:
            # Empty state mesajını bağlama göre özelleştir
            if sadece_musait:
                baslik = "Müsait doktor bulunamadı"
                alt = ("Önümüzdeki 14 gün içinde uygun slot bulunmuyor. "
                       "Sadece Müsaitler filtresini kapatın veya branş/"
                       "arama kriterlerini değiştirin.")
            elif arama:
                baslik = "Sonuç bulunamadı"
                alt = ("Aradığınız kriterlere uygun doktor yok. "
                       "Farklı bir arama terimi deneyin.")
            else:
                baslik = "Doktor bulunamadı"
                alt = "Seçtiğiniz branşta doktor kaydı yok."
            self.doktor_grid.addWidget(
                EmptyState("🔍", baslik, alt), 0, 0, 1, 3)
            return

        # 6) Render
        cols = 3
        for i, d in enumerate(goster):
            is_fav = d.doktor_id in self._favori_idleri
            kart = DoktorKarti(
                d,
                deneyim=self._deneyim_tahmin(d),
                favori_mi=is_fav,
            )
            kart.secildi.connect(self._doktor_sec)
            kart.favori_degisti.connect(self._fav_toggle)
            self.doktor_grid.addWidget(kart, i // cols, i % cols)

    @staticmethod
    def _deneyim_tahmin(d):
        yillar = [8, 10, 12, 14, 15, 18, 20, 9, 11, 13, 16, 22]
        return f"{yillar[(d.doktor_id or 0) % len(yillar)]}+ yıl"

    # ============================================================
    # DOKTOR SEÇ → MODAL AÇ
    # ============================================================
    def _doktor_sec(self, doktor):
        dlg = RandevuDialog(self.sistem, self.hasta, doktor, parent=self)
        dlg.randevu_olusturuldu.connect(self._randevu_basarili)
        dlg.exec()

    def _randevu_basarili(self, tarih_saat):
        tarih, saat = tarih_saat
        self._randevularimi_yukle()
        self.toast.goster(
            f"✓ Randevunuz oluşturuldu — {tarih_formatla(tarih)} {saat}",
            tip="success",
        )

    # ============================================================
    # RANDEVULARIM YÜKLE
    # ============================================================
    def _randevularimi_yukle(self):
        randevular = self.sistem.hasta_randevulari(self.hasta.hasta_id)
        # Takvim + side panel için cache
        self._tum_randevular_cache = randevular
        if hasattr(self, "takvim"):
            self._takvim_isaretle()
            self._takvim_gun_secildi(self.takvim.selectedDate())

        aktif_sayi = sum(1 for r in randevular if r[5] == "aktif")
        self.stat_aktif.setDeger(aktif_sayi)
        self._hero_pill_guncelle(
            self.hero_pill_aktif, f"{aktif_sayi} aktif randevu")

        if randevular:
            son_tarih = tarih_formatla(randevular[0][1])
            self.stat_son.setDeger(son_tarih)
            self._hero_pill_guncelle(
                self.hero_pill_son, f"Son randevu: {son_tarih}")
        else:
            self.stat_son.setDeger("—")
            self._hero_pill_guncelle(self.hero_pill_son, "Son randevu: —")

        if not randevular:
            self.rand_tablo.setVisible(False)
            self.rand_empty.setVisible(True)
            return
        self.rand_tablo.setVisible(True)
        self.rand_empty.setVisible(False)

        self.rand_tablo.setRowCount(0)
        for r in randevular:
            rid, tarih, saat, dad, dbr, durum = r
            row = self.rand_tablo.rowCount()
            self.rand_tablo.insertRow(row)

            self.rand_tablo.setItem(row, 0,
                QTableWidgetItem(tarih_formatla(tarih)))
            self.rand_tablo.setItem(row, 1, QTableWidgetItem(saat))
            self.rand_tablo.setItem(row, 2, QTableWidgetItem(dad))
            self.rand_tablo.setItem(row, 3, QTableWidgetItem(dbr))

            self.rand_tablo.setCellWidget(
                row, 4, durum_badge_widget(durum))

            # Aktif ve beklemede olanlar iptal edilebilir
            if durum in ("aktif", "beklemede"):
                self.rand_tablo.setCellWidget(
                    row, 5, self._iptal_et_widget(rid))
            else:
                bos = QLabel("—")
                bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
                bos.setStyleSheet(
                    "color: #94A3B8; font-size: 14px;"
                    " background: transparent;"
                )
                self.rand_tablo.setCellWidget(row, 5, bos)

            self.rand_tablo.setRowHeight(row, 56)

    def _iptal_et_widget(self, rid):
        btn = QPushButton("İptal Et")
        btn.setObjectName("danger")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(32)
        btn.setMinimumWidth(100)
        btn.clicked.connect(lambda _, r=rid: self._randevu_iptal(r))
        w = QWidget()
        wl = QHBoxLayout(w)
        wl.setContentsMargins(6, 4, 6, 4)
        wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wl.addWidget(btn)
        return w

    # ============================================================
    # HATIRLATMA SİSTEMİ
    # ============================================================
    def _hatirlatmalari_kontrol_et(self):
        """Panel açılınca çağrılır. Yaklaşan randevular için toast gösterir.
        Birden fazla hatırlatma varsa 3.4 sn arayla sıralı belirirler."""
        try:
            hatirlatmalar = self.sistem.yaklasan_hatirlatmalar(
                self.hasta.hasta_id)
        except Exception:
            return
        for i, bilgi in enumerate(hatirlatmalar):
            # i=0 hemen (200ms), sonrakiler 3400ms arayla
            gecikme = 200 + i * 3400
            QTimer.singleShot(
                gecikme,
                lambda b=bilgi: self._hatirlatma_goster(b),
            )

    def _hatirlatma_goster(self, bilgi):
        rid, tarih, saat, dad, dbr, tip = bilgi
        tarih_fmt = tarih_formatla(tarih)
        if tip == "1saat":
            mesaj = (
                f"⏰  1 saat içinde randevunuz var  —  "
                f"{dad} ({dbr})  •  {saat}"
            )
        else:
            mesaj = (
                f"📅  Yarın randevunuz var  —  "
                f"{dad} ({dbr})  •  {tarih_fmt} {saat}"
            )
        self.toast.goster(mesaj, tip="info", sure=3200)
        self.sistem.hatirlatma_isaretle(rid, tip)

    # ============================================================
    # EYLEMLER
    # ============================================================
    def _randevu_iptal(self, randevu_id):
        cevap = QMessageBox.question(
            self, "Randevu İptali",
            "Bu randevuyu iptal etmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sistem.randevu_iptal(randevu_id)
            self._randevularimi_yukle()
            self.toast.goster(
                "Randevunuz iptal edildi", tip="info")

    def _profili_goster(self):
        """Premium HastaProfilDialog'u açar — gerçek DB verileriyle dolu
        profil modalı (stat kartları + kişisel/hesap/sağlık bilgileri)."""
        dlg = HastaProfilDialog(self.sistem, self.hasta, parent=self)
        dlg.exec()

    def cikis_yap(self):
        # Session'ı temizle + login ekranına dön
        from models.router import login_ekranina_don
        self.login = login_ekranina_don(self.sistem.db)
        self.login.show()
        self.close()

    # ============================================================
    # YARDIMCI
    # ============================================================
    @staticmethod
    def _initials(ad):
        parcalar = [p for p in (ad or "").strip().split() if p]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        if parcalar:
            return parcalar[0][:2].upper()
        return "KL"

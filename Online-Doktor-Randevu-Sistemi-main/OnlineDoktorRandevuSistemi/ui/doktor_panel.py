"""
DoktorPanel — Modern sağlık dashboard'u.
Yapı (HastaPanel pattern):
  * Sabit top bar
  * QScrollArea içinde tüm içerik:
      - Hero welcome card (gradient + bugün info pill'leri)
      - 5 Stat kart satırı (Seçilen Gün / Aktif / Beklemede / İptal / Toplam)
      - Takvim + gün detay (side panel) + legend
      - Son Hastalar + Yaklaşan Randevular (2-sütun)
      - Günlük randevu listesi (filtreli tablo + empty state)
"""
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QDateEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QCalendarWidget, QSizePolicy, QScrollArea,
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QTextCharFormat, QColor

from ui.components import (
    Card, StatCard, EmptyState, golge_efekti, durum_badge_widget,
)
from utils.helpers import tc_maskele, DURUM_FILTRE_MAP, tarih_formatla


class DoktorPanel(QMainWindow):
    def __init__(self, sistem, doktor):
        super().__init__()
        # Rol guard'ı
        from models.session import Session
        Session.require_role(Session.ROLE_DOKTOR)

        self.sistem = sistem
        self.doktor = doktor
        self.setWindowTitle(f"Doktor Paneli - {doktor.ad}")
        self.resize(1300, 820)
        self._kur_ui()
        self._yukle()

    # ============================================================
    # KÖK
    # ============================================================
    def _kur_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        ana = QVBoxLayout(central)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        # Sabit top bar
        ana.addWidget(self._ust_bar())

        # Scroll area (HastaPanel pattern)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Stil app QSS'ten (QScrollArea genel kuralı)

        icerik = QWidget()
        icerik.setObjectName("doktorIcerik")
        # BG app-level QSS'ten (QWidget#doktorIcerik)
        l = QVBoxLayout(icerik)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        l.addWidget(self._hosgeldin_karti())
        l.addLayout(self._stat_satiri())
        l.addWidget(self._takvim_karti())
        l.addLayout(self._son_hastalar_ve_yaklasan_satiri())
        l.addWidget(self._randevu_karti())

        scroll.setWidget(icerik)
        ana.addWidget(scroll, 1)

    # ============================================================
    # TOP BAR
    # ============================================================
    def _ust_bar(self):
        bar = QFrame()
        bar.setFixedHeight(74)
        bar.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0A9396, stop:1 #005F73);
            }
        """)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(32, 0, 32, 0)

        logo = QLabel("⚕  Doktor Paneli")
        logo.setStyleSheet(
            "color: white; font-size: 20px; font-weight: 700;"
            " background: transparent;"
        )
        isim = QLabel(f"👨‍⚕️  {self.doktor.ad}  •  {self.doktor.uzmanlik}")
        isim.setStyleSheet(
            "color: white; font-size: 14px; background: transparent;"
        )
        cikis = QPushButton("Çıkış Yap")
        cikis.setCursor(Qt.CursorShape.PointingHandCursor)
        cikis.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.15); color: white;
                padding: 8px 16px; border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.4);
                font-weight: 600;
            }
            QPushButton:hover { background: rgba(255,255,255,0.28); }
        """)
        cikis.clicked.connect(self.cikis_yap)

        lay.addWidget(logo)
        lay.addStretch()
        lay.addWidget(isim)
        lay.addSpacing(20)
        lay.addWidget(cikis)
        return bar

    # ============================================================
    # HERO — Welcome Card
    # ============================================================
    def _hosgeldin_karti(self):
        hero = QFrame()
        hero.setObjectName("doktorHero")
        hero.setStyleSheet("""
            QFrame#doktorHero {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.6 #088185, stop:1 #005F73);
                border: none;
                border-radius: 20px;
            }
        """)
        hero.setMinimumHeight(200)

        lay = QHBoxLayout(hero)
        lay.setContentsMargins(34, 26, 20, 26)
        lay.setSpacing(20)

        # --- Sol sütun: rozet + başlık + alt + pill'ler ---
        v = QVBoxLayout()
        v.setSpacing(10)

        rozet = QLabel("⚕  DOKTOR PANELİ")
        rozet.setStyleSheet("""
            color: white;
            background: rgba(255,255,255,0.18);
            padding: 5px 12px; border-radius: 12px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()

        bs = QLabel(f"Merhaba, {self.doktor.ad}")
        bs.setStyleSheet(
            "color: white; font-size: 28px; font-weight: 800;"
            " background: transparent;"
        )
        alt = QLabel(
            f"{self.doktor.uzmanlik} uzmanlığınız altında günlük randevu\n"
            "akışınızı ve hasta takibinizi buradan yönetin."
        )
        alt.setStyleSheet(
            "color: rgba(255,255,255,0.88); font-size: 13px;"
            " background: transparent;"
        )

        # Hero info pill satırı (_yukle'da güncellenir)
        pill_row = QHBoxLayout()
        pill_row.setSpacing(10)
        self.hero_pill_bugun = self._hero_pill("📅", "0 randevu bugün")
        self.hero_pill_aktif = self._hero_pill("✓", "0 aktif")
        self.hero_pill_bekle = self._hero_pill("⏳", "0 beklemede")
        pill_row.addWidget(self.hero_pill_bugun)
        pill_row.addWidget(self.hero_pill_aktif)
        pill_row.addWidget(self.hero_pill_bekle)
        pill_row.addStretch()

        v.addLayout(rsar)
        v.addSpacing(2)
        v.addWidget(bs)
        v.addWidget(alt)
        v.addStretch()
        v.addLayout(pill_row)

        # --- Sağ: dekoratif yarı-saydam stetoskop ikonu ---
        dek = QLabel("⚕")
        dek.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dek.setFixedWidth(200)
        dek.setStyleSheet(
            "color: rgba(255,255,255,0.14); font-size: 150px;"
            " background: transparent; font-weight: 700;"
        )

        lay.addLayout(v, 1)
        lay.addWidget(dek)

        golge_efekti(hero, blur=38, dy=10, alpha=48, renk=(10, 95, 115))
        return hero

    def _hero_pill(self, ikon, metin):
        p = QFrame()
        p.setObjectName("doktorHeroPill")
        p.setStyleSheet("""
            QFrame#doktorHeroPill {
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

    # ============================================================
    # STAT SATIRI (5 kart)
    # ============================================================
    def _stat_satiri(self):
        lay = QHBoxLayout()
        lay.setSpacing(14)
        self.s_bugun   = StatCard("Seçilen Günün Randevuları", "0", "#0A9396")
        self.s_aktif   = StatCard("Aktif Randevular",           "0", "#10B981")
        self.s_bekleme = StatCard("Beklemede",                  "0", "#F59E0B")
        self.s_iptal   = StatCard("İptal Edilenler",            "0", "#EF4444")
        self.s_toplam  = StatCard("Toplam Randevu",             "0", "#005F73")
        for s in (self.s_bugun, self.s_aktif, self.s_bekleme,
                  self.s_iptal, self.s_toplam):
            lay.addWidget(s)
            golge_efekti(s, blur=22, dy=4, alpha=26)
        return lay

    # ============================================================
    # TAKVİM
    # ============================================================
    def _takvim_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(28, 24, 28, 24)
        l.setSpacing(16)

        head_v = QVBoxLayout()
        head_v.setSpacing(2)
        baslik = QLabel("Takvim Görünümü")
        baslik.setObjectName("cardTitle")
        baslik.setStyleSheet(
            "font-size: 18px; font-weight: 800; background: transparent;"
        )
        alt = QLabel(
            "Renkli günler randevulu günlerinizdir. Bir gün seçince "
            "altındaki detay tablosu o güne ayarlanır."
        )
        alt.setObjectName("cardSubtitle")
        alt.setStyleSheet(
            "font-size: 12px; background: transparent;"
        )
        head_v.addWidget(baslik)
        head_v.addWidget(alt)
        l.addLayout(head_v)

        body = QHBoxLayout()
        body.setSpacing(18)

        self.takvim = QCalendarWidget()
        self.takvim.setGridVisible(False)
        self.takvim.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.takvim.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.takvim.setMinimumHeight(340)
        self.takvim.clicked.connect(self._takvim_gun_secildi)
        self._isaretli_gunler = []

        body.addWidget(self.takvim, 3)
        body.addWidget(self._takvim_yan_panel(), 2)
        l.addLayout(body)

        l.addLayout(self._takvim_legend())

        golge_efekti(card, blur=26, dy=6, alpha=28)
        return card

    def _takvim_yan_panel(self):
        f = QFrame()
        f.setObjectName("doktorTakvimYan")
        # Stil app QSS'ten (QFrame#doktorTakvimYan)
        f.setMinimumWidth(260)
        l = QVBoxLayout(f)
        l.setContentsMargins(20, 18, 20, 18)
        l.setSpacing(10)

        self._ty_baslik = QLabel("Seçili Gün")
        self._ty_baslik.setObjectName("cardTitle")
        self._ty_baslik.setStyleSheet(
            "font-size: 15px; font-weight: 800; background: transparent;"
        )
        self._ty_alt = QLabel("Takvimden bir gün seçin.")
        self._ty_alt.setObjectName("cardSubtitle")
        self._ty_alt.setStyleSheet(
            "font-size: 12px; background: transparent;"
        )

        l.addWidget(self._ty_baslik)
        l.addWidget(self._ty_alt)
        l.addSpacing(8)

        self._ty_rows = QVBoxLayout()
        self._ty_rows.setSpacing(6)
        l.addLayout(self._ty_rows)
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
            lbl.setObjectName("cardSubtitle")
            lbl.setStyleSheet(
                "font-size: 11px; font-weight: 700; background: transparent;"
            )
            sub.addWidget(dot)
            sub.addWidget(lbl)
            row.addLayout(sub)
        row.addStretch()
        return row

    def _takvim_isaretle(self):
        if not hasattr(self, "takvim"):
            return
        default_fmt = QTextCharFormat()
        for qd in self._isaretli_gunler:
            self.takvim.setDateTextFormat(qd, default_fmt)
        self._isaretli_gunler = []

        rows = self.sistem.db.sorgu(
            "SELECT tarih, durum FROM randevular WHERE doktor_id=?",
            [self.doktor.doktor_id],
        )
        self._doktor_tum_cache = rows

        date_info = {}
        for tarih, durum in rows:
            date_info.setdefault(tarih, {})
            date_info[tarih][durum] = date_info[tarih].get(durum, 0) + 1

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
        self._takvim_yan_guncelle(qdate)
        if hasattr(self, "tarih") and self.tarih.date() != qdate:
            self.tarih.setDate(qdate)

    def _takvim_yan_guncelle(self, qdate):
        from utils.helpers import DURUM_PALETI
        self._ty_baslik.setText(qdate.toString("dd MMMM yyyy"))

        while self._ty_rows.count():
            it = self._ty_rows.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        tarih_str = qdate.toString("yyyy-MM-dd")
        if not hasattr(self, "_doktor_tum_cache"):
            self._ty_alt.setText("—")
            return
        gun = [r for r in self._doktor_tum_cache if r[0] == tarih_str]
        if not gun:
            self._ty_alt.setText("ℹ  Bu günde randevu yok.")
            return
        self._ty_alt.setText(f"{len(gun)} randevu — durum dağılımı:")

        counts = {}
        for _, durum in gun:
            counts[durum] = counts.get(durum, 0) + 1

        for key in ("aktif", "beklemede", "gecti", "iptal"):
            n = counts.get(key, 0)
            if n == 0:
                continue
            p = DURUM_PALETI[key]
            row = QFrame()
            row.setObjectName("tyRow")
            row.setStyleSheet("""
                QFrame#tyRow {
                    background: white;
                    border: 1px solid #EEF3F4;
                    border-radius: 10px;
                }
            """)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(14, 9, 14, 9)
            rl.setSpacing(10)

            dot = QLabel("●")
            dot.setStyleSheet(
                f"color: {p['fg']}; font-size: 14px; background: transparent;"
            )
            ad = QLabel(p["metin"].replace("● ", ""))
            ad.setStyleSheet(
                "color: #0B1F2A; font-size: 12px; font-weight: 700;"
                " background: transparent;"
            )
            sayac = QLabel(str(n))
            sayac.setStyleSheet(f"""
                color: {p["fg"]}; background: {p["bg"]};
                padding: 2px 10px; border-radius: 8px;
                font-size: 11px; font-weight: 800;
            """)
            sayac.setSizePolicy(QSizePolicy.Policy.Maximum,
                                QSizePolicy.Policy.Fixed)

            rl.addWidget(dot)
            rl.addWidget(ad, 1)
            rl.addWidget(sayac)
            self._ty_rows.addWidget(row)

    # ============================================================
    # SON HASTALAR + YAKLAŞAN RANDEVULAR
    # ============================================================
    def _son_hastalar_ve_yaklasan_satiri(self):
        row = QHBoxLayout()
        row.setSpacing(20)
        row.addWidget(self._son_hastalar_karti(), 1)
        row.addWidget(self._yaklasan_randevular_karti(), 1)
        return row

    # --- Son Hastalar kartı ---
    def _son_hastalar_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(26, 22, 26, 22)
        l.setSpacing(10)

        rozet = QLabel("SON HASTALAR")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.5px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()
        baslik = QLabel("Son Hastalarım")
        baslik.setObjectName("cardTitle")
        baslik.setStyleSheet(
            "font-size: 17px; font-weight: 800; background: transparent;"
        )
        alt = QLabel("Son görüştüğünüz 5 hasta.")
        alt.setObjectName("cardSubtitle")
        alt.setStyleSheet(
            "font-size: 12px; background: transparent;"
        )

        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(baslik)
        l.addWidget(alt)
        l.addSpacing(6)

        self._son_hasta_l = QVBoxLayout()
        self._son_hasta_l.setSpacing(6)
        l.addLayout(self._son_hasta_l)
        l.addStretch()

        golge_efekti(card, blur=22, dy=5, alpha=24)
        return card

    def _son_hasta_satiri(self, hasta_ad, tel, tarih, saat, durum):
        from utils.helpers import DURUM_PALETI
        w = QFrame()
        w.setObjectName("sonHastaRow")
        w.setStyleSheet("""
            QFrame#sonHastaRow {
                background: #FAFCFC;
                border: 1px solid #EEF3F4;
                border-radius: 10px;
            }
            QFrame#sonHastaRow:hover {
                background: #F0FAF9;
                border: 1px solid #94D2BD;
            }
        """)
        l = QHBoxLayout(w)
        l.setContentsMargins(12, 10, 12, 10)
        l.setSpacing(12)

        parcalar = [p for p in (hasta_ad or "").strip().split() if p]
        if len(parcalar) >= 2:
            ini = (parcalar[0][0] + parcalar[-1][0]).upper()
        elif parcalar:
            ini = parcalar[0][:2].upper()
        else:
            ini = "HA"

        avatar = QLabel(ini)
        avatar.setFixedSize(38, 38)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 12px; font-weight: 800;
            border-radius: 19px;
        """)

        v = QVBoxLayout()
        v.setSpacing(2)
        ad_lbl = QLabel(hasta_ad)
        ad_lbl.setObjectName("cardTitle")
        ad_lbl.setStyleSheet(
            "font-size: 13px; font-weight: 800; background: transparent;"
        )
        alt_lbl = QLabel(
            f"{tel}  ·  {tarih_formatla(tarih)} {saat}"
        )
        alt_lbl.setObjectName("cardSubtitle")
        alt_lbl.setStyleSheet(
            "font-size: 11px; background: transparent;"
        )
        v.addWidget(ad_lbl)
        v.addWidget(alt_lbl)

        p = DURUM_PALETI.get(durum, DURUM_PALETI["iptal"])
        dot = QLabel("●")
        dot.setStyleSheet(
            f"color: {p['fg']}; font-size: 14px; background: transparent;"
        )

        l.addWidget(avatar)
        l.addLayout(v, 1)
        l.addWidget(dot)
        return w

    def _son_hastalari_yukle(self):
        while self._son_hasta_l.count():
            it = self._son_hasta_l.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        rows = self.sistem.doktor_son_hastalar(self.doktor.doktor_id, 5)
        if not rows:
            es = EmptyState(
                "👥",
                "Henüz hasta yok",
                "Size bağlı randevusu bulunan hasta kaydı yok.",
            )
            es.setMinimumHeight(160)
            self._son_hasta_l.addWidget(es)
            return

        for rid, tarih, saat, hid, ad, tel, durum in rows:
            self._son_hasta_l.addWidget(
                self._son_hasta_satiri(ad, tel, tarih, saat, durum))

    # --- Yaklaşan Randevular kartı ---
    def _yaklasan_randevular_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(26, 22, 26, 22)
        l.setSpacing(10)

        rozet = QLabel("⏰  YAKLAŞAN")
        rozet.setStyleSheet("""
            color: #92400E; background: #FEF3C7;
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.5px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()
        baslik = QLabel("Sıradaki Randevular")
        baslik.setObjectName("cardTitle")
        baslik.setStyleSheet(
            "font-size: 17px; font-weight: 800; background: transparent;"
        )
        alt = QLabel("Önümüzdeki 5 randevunuz (aktif + beklemede).")
        alt.setObjectName("cardSubtitle")
        alt.setStyleSheet(
            "font-size: 12px; background: transparent;"
        )

        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(baslik)
        l.addWidget(alt)
        l.addSpacing(6)

        self._yaklasan_l = QVBoxLayout()
        self._yaklasan_l.setSpacing(6)
        l.addLayout(self._yaklasan_l)
        l.addStretch()

        golge_efekti(card, blur=22, dy=5, alpha=24)
        return card

    def _yaklasan_satiri(self, tarih, saat, hasta_ad, tel, durum):
        from utils.helpers import DURUM_PALETI
        w = QFrame()
        w.setObjectName("yaklasanRow")
        w.setStyleSheet("""
            QFrame#yaklasanRow {
                background: #FAFCFC;
                border: 1px solid #EEF3F4;
                border-radius: 10px;
            }
            QFrame#yaklasanRow:hover {
                background: #F0FAF9;
                border: 1px solid #94D2BD;
            }
        """)
        l = QHBoxLayout(w)
        l.setContentsMargins(14, 10, 14, 10)
        l.setSpacing(14)

        # Saat kapsülü
        saat_kap = QFrame()
        saat_kap.setFixedSize(66, 48)
        saat_kap.setObjectName("yaklasanSaat")
        saat_kap.setStyleSheet("""
            QFrame#yaklasanSaat {
                background: #E8F5F4;
                border: none;
                border-radius: 10px;
            }
        """)
        skl = QVBoxLayout(saat_kap)
        skl.setContentsMargins(0, 0, 0, 0)
        skl.setSpacing(0)
        skl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_lbl = QLabel(saat)
        s_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s_lbl.setStyleSheet(
            "color: #005F73; font-size: 13px; font-weight: 800;"
            " background: transparent;"
        )
        t_lbl = QLabel(tarih_formatla(tarih))
        t_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t_lbl.setStyleSheet(
            "color: #64748B; font-size: 9px;"
            " background: transparent;"
        )
        skl.addWidget(s_lbl)
        skl.addWidget(t_lbl)

        # Hasta bilgi
        v = QVBoxLayout()
        v.setSpacing(2)
        ad_lbl = QLabel(hasta_ad)
        ad_lbl.setObjectName("cardTitle")
        ad_lbl.setStyleSheet(
            "font-size: 13px; font-weight: 800; background: transparent;"
        )
        tel_lbl = QLabel(tel)
        tel_lbl.setObjectName("cardSubtitle")
        tel_lbl.setStyleSheet(
            "font-size: 11px; background: transparent;"
        )
        v.addWidget(ad_lbl)
        v.addWidget(tel_lbl)

        # Mini status badge
        p = DURUM_PALETI.get(durum, DURUM_PALETI["aktif"])
        badge = QLabel(p["metin"].replace("● ", ""))
        badge.setStyleSheet(f"""
            color: {p['fg']}; background: {p['bg']};
            padding: 3px 10px; border-radius: 9px;
            font-size: 10px; font-weight: 800;
        """)
        badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)

        l.addWidget(saat_kap)
        l.addLayout(v, 1)
        l.addWidget(badge)
        return w

    def _yaklasanlari_yukle(self):
        while self._yaklasan_l.count():
            it = self._yaklasan_l.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()

        rows = self.sistem.doktor_yaklasan_randevular(
            self.doktor.doktor_id, 5)
        if not rows:
            es = EmptyState(
                "📅",
                "Yaklaşan randevu yok",
                "Önümüzdeki günler için aktif/beklemede randevunuz "
                "bulunmuyor.",
            )
            es.setMinimumHeight(160)
            self._yaklasan_l.addWidget(es)
            return

        for rid, tarih, saat, ad, tel, durum in rows:
            self._yaklasan_l.addWidget(
                self._yaklasan_satiri(tarih, saat, ad, tel, durum))

    # ============================================================
    # RANDEVU LİSTESİ (filtreli tablo)
    # ============================================================
    def _randevu_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(28, 24, 28, 24)
        l.setSpacing(14)

        # Header: başlık + alt + filtreler
        head = QHBoxLayout()
        head_v = QVBoxLayout()
        head_v.setSpacing(2)
        rozet = QLabel("GÜNLÜK RANDEVU")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.5px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()
        baslik = QLabel("Günlük Randevu Listesi")
        baslik.setObjectName("cardTitle")
        baslik.setStyleSheet(
            "font-size: 18px; font-weight: 800; background: transparent;"
        )
        alt_b = QLabel(
            "Seçili tarihteki randevularınızı durum filtresiyle inceleyin."
        )
        alt_b.setObjectName("cardSubtitle")
        alt_b.setStyleSheet(
            "font-size: 12px; background: transparent;"
        )
        head_v.addLayout(rsar)
        head_v.addWidget(baslik)
        head_v.addWidget(alt_b)

        d_lbl = QLabel("Durum:")
        d_lbl.setObjectName("cardSubtitle")
        d_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 700; background: transparent;"
        )
        self.durum_f = QComboBox()
        self.durum_f.addItems(
            ["Tümü", "Aktif", "Beklemede", "Süresi Doldu", "İptal"])
        self.durum_f.setFixedWidth(160)
        self.durum_f.setFixedHeight(40)
        self.durum_f.currentIndexChanged.connect(self._yukle)

        t_lbl = QLabel("Tarih:")
        t_lbl.setObjectName("cardSubtitle")
        t_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 700; background: transparent;"
        )
        self.tarih = QDateEdit()
        self.tarih.setCalendarPopup(True)
        self.tarih.setDate(QDate.currentDate())
        self.tarih.setDisplayFormat("dd.MM.yyyy")
        self.tarih.setFixedWidth(160)
        self.tarih.setFixedHeight(40)
        self.tarih.dateChanged.connect(self._yukle)

        head.addLayout(head_v)
        head.addStretch()
        head.addWidget(d_lbl)
        head.addWidget(self.durum_f)
        head.addSpacing(12)
        head.addWidget(t_lbl)
        head.addWidget(self.tarih)
        l.addLayout(head)

        # Tablo
        self.tablo = QTableWidget(0, 5)
        self.tablo.setHorizontalHeaderLabels(
            ["SAAT", "HASTA", "TC NO", "TELEFON", "DURUM"]
        )
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.setShowGrid(False)
        self.tablo.setAlternatingRowColors(True)
        # Per-column resize
        dh = self.tablo.horizontalHeader()
        dh.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)      # SAAT
        dh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)    # HASTA
        dh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)      # TC NO
        dh.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)      # TELEFON
        dh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)      # DURUM
        self.tablo.setColumnWidth(0, 90)
        self.tablo.setColumnWidth(2, 140)
        self.tablo.setColumnWidth(3, 150)
        self.tablo.setColumnWidth(4, 170)
        self.tablo.setMinimumHeight(380)

        # Empty state
        self.tablo_empty = EmptyState(
            "📅",
            "Bu tarihte randevunuz yok",
            "Seçili tarih için kayıtlı randevu bulunmuyor. "
            "Farklı bir tarih seçmeyi deneyin.",
        )
        self.tablo_empty.setMinimumHeight(300)

        l.addWidget(self.tablo)
        l.addWidget(self.tablo_empty)

        golge_efekti(card, blur=28, dy=6, alpha=28)
        return card

    # ============================================================
    # VERİ YÜKLEME
    # ============================================================
    def _yukle(self):
        tarih = self.tarih.date().toString("yyyy-MM-dd")
        randevular = self.doktor.gunluk_randevulari_gor(self.sistem, tarih)

        filtre = self.durum_f.currentText()
        self.tablo.setRowCount(0)

        beklenen = DURUM_FILTRE_MAP.get(filtre)
        filtreli = [
            r for r in randevular
            if beklenen is None or r[5] == beklenen
        ]

        if not filtreli:
            self.tablo.setVisible(False)
            self.tablo_empty.setVisible(True)
        else:
            self.tablo.setVisible(True)
            self.tablo_empty.setVisible(False)

        for r in filtreli:
            rid, saat, hasta_ad, tc, tel, durum = r
            row = self.tablo.rowCount()
            self.tablo.insertRow(row)
            self.tablo.setItem(row, 0, QTableWidgetItem(saat))
            self.tablo.setCellWidget(
                row, 1, self._hasta_hucre(hasta_ad))
            self.tablo.setItem(row, 2, QTableWidgetItem(tc_maskele(tc)))
            self.tablo.setItem(row, 3, QTableWidgetItem(tel))
            self.tablo.setCellWidget(row, 4, durum_badge_widget(durum))
            self.tablo.setRowHeight(row, 64)

        # ----- Stat kartları (seçilen güne göre) -----
        aktif_gun   = sum(1 for r in randevular if r[5] == "aktif")
        bekleme_gun = sum(1 for r in randevular if r[5] == "beklemede")
        iptal_gun   = sum(1 for r in randevular if r[5] == "iptal")
        toplam = self.sistem.db.sorgu(
            "SELECT COUNT(*) FROM randevular WHERE doktor_id=?",
            [self.doktor.doktor_id],
        )[0][0]

        self.s_bugun.setDeger(len(randevular))
        self.s_aktif.setDeger(aktif_gun)
        self.s_bekleme.setDeger(bekleme_gun)
        self.s_iptal.setDeger(iptal_gun)
        self.s_toplam.setDeger(toplam)

        # ----- Hero pill'ler (GLOBAL sayılar + bugün) -----
        bugun_str = datetime.now().strftime("%Y-%m-%d")
        bugun_toplam = self.sistem.db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE doktor_id=? AND tarih=?",
            [self.doktor.doktor_id, bugun_str],
        )[0][0]
        aktif_global = self.sistem.db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE doktor_id=? AND durum='aktif'",
            [self.doktor.doktor_id],
        )[0][0]
        bekleme_global = self.sistem.db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE doktor_id=? AND durum='beklemede'",
            [self.doktor.doktor_id],
        )[0][0]
        self._hero_pill_guncelle(
            self.hero_pill_bugun, f"{bugun_toplam} randevu bugün")
        self._hero_pill_guncelle(
            self.hero_pill_aktif, f"{aktif_global} aktif")
        self._hero_pill_guncelle(
            self.hero_pill_bekle, f"{bekleme_global} beklemede")

        # ----- Takvim refresh -----
        if hasattr(self, "takvim"):
            self._takvim_isaretle()
            self._takvim_yan_guncelle(self.tarih.date())

        # ----- Yan kartlar -----
        if hasattr(self, "_son_hasta_l"):
            self._son_hastalari_yukle()
        if hasattr(self, "_yaklasan_l"):
            self._yaklasanlari_yukle()

    # ============================================================
    # Hücre widget'ları
    # ============================================================
    def _hasta_hucre(self, ad):
        """Tablo içi: avatar + hasta adı."""
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        l = QHBoxLayout(w)
        l.setContentsMargins(10, 6, 10, 6)
        l.setSpacing(12)

        parcalar = [p for p in (ad or "").strip().split() if p]
        if len(parcalar) >= 2:
            ini = (parcalar[0][0] + parcalar[-1][0]).upper()
        elif parcalar:
            ini = parcalar[0][:2].upper()
        else:
            ini = "HA"

        avatar = QLabel(ini)
        avatar.setFixedSize(38, 38)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 12px; font-weight: 800;
            border-radius: 19px;
        """)

        nm = QLabel(ad)
        nm.setObjectName("cardTitle")
        nm.setStyleSheet(
            "font-size: 13px; font-weight: 700; background: transparent;"
        )

        l.addWidget(avatar)
        l.addWidget(nm, 1)
        return w

    # ============================================================
    # Çıkış
    # ============================================================
    def cikis_yap(self):
        from models.router import login_ekranina_don
        self.login = login_ekranina_don(self.sistem.db)
        self.login.show()
        self.close()

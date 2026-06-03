"""
AdminPanel - Yönetimsel kurumsal panel.
- Sol dikey menü (koyu turkuaz)
- Dashboard, Doktorlar, Hastalar, Randevular, Günlük Rapor sayfaları
"""
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QLineEdit, QComboBox, QDateEdit, QMessageBox, QScrollArea,
    QProgressBar, QSizePolicy,
)
from PySide6.QtCore import Qt, QDate

from ui.components import (
    Card, StatCard, durum_badge_widget,
    tablo_aksiyon_widget, tablo_bos_hucre,
)
from models.randevu_sistemi import RandevuSistemi
from utils.helpers import tarih_formatla, DURUM_FILTRE_MAP


class AdminPanel(QMainWindow):
    def __init__(self, sistem):
        super().__init__()
        # Rol guard'ı
        from models.session import Session
        Session.require_role(Session.ROLE_ADMIN)

        self.sistem = sistem
        self.side_butonlari = []
        self.setWindowTitle("Admin Paneli - Online Doktor Randevu Sistemi")
        self.resize(1300, 840)
        self._kur_ui()
        self._goster_sayfa(0)

    # ============ Ana Yapı ============
    def _kur_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        ana = QHBoxLayout(central)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        ana.addWidget(self._sol_menu())

        sag = QWidget()
        sag.setObjectName("adminSag")
        sag.setStyleSheet("QWidget#adminSag { background: #F5F9F9; }")
        sl = QVBoxLayout(sag)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)

        sl.addWidget(self._baslik_bar())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._sayfa_dashboard())
        self.stack.addWidget(self._sayfa_doktorlar())
        self.stack.addWidget(self._sayfa_hastalar())
        self.stack.addWidget(self._sayfa_randevular())
        self.stack.addWidget(self._sayfa_rapor())
        sl.addWidget(self.stack, 1)

        ana.addWidget(sag, 1)

    def _sol_menu(self):
        side = QFrame()
        side.setFixedWidth(246)
        side.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #005F73, stop:1 #003B47);
            }
        """)
        l = QVBoxLayout(side)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)

        # Logo alanı
        logo_f = QFrame()
        logo_f.setFixedHeight(90)
        logo_f.setStyleSheet("background: rgba(0,0,0,0.18);")
        lf = QVBoxLayout(logo_f)
        lf.setContentsMargins(22, 14, 22, 14)
        lf.setSpacing(2)
        l1 = QLabel("⚕  Yönetim Paneli")
        l1.setStyleSheet(
            "color: white; font-size: 18px; font-weight: 800; background: transparent;"
        )
        l2 = QLabel("Hastane Kontrol Merkezi")
        l2.setStyleSheet(
            "color: #B2DDD8; font-size: 11px; background: transparent;"
        )
        lf.addWidget(l1)
        lf.addWidget(l2)
        l.addWidget(logo_f)

        menu = [
            ("📊", "Dashboard"),
            ("👨‍⚕️", "Doktorlar"),
            ("🧑", "Hastalar"),
            ("📅", "Randevular"),
            ("📈", "Günlük Rapor"),
        ]
        for i, (ikon, isim) in enumerate(menu):
            btn = QPushButton(f"   {ikon}    {isim}")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(52)
            btn.setStyleSheet(self._side_style(False))
            btn.clicked.connect(lambda _, idx=i: self._goster_sayfa(idx))
            l.addWidget(btn)
            self.side_butonlari.append(btn)

        l.addStretch()

        # Alt bilgi + çıkış
        alt = QFrame()
        alt.setStyleSheet("background: rgba(0,0,0,0.18);")
        al = QVBoxLayout(alt)
        al.setContentsMargins(18, 12, 18, 12)
        al.setSpacing(6)
        auser = QLabel("👤  Yönetici")
        auser.setStyleSheet(
            "color: white; font-size: 12px; font-weight: 600; background: transparent;"
        )
        acik = QPushButton("⎋  Çıkış Yap")
        acik.setCursor(Qt.CursorShape.PointingHandCursor)
        acik.setStyleSheet("""
            QPushButton {
                background: rgba(239,68,68,0.15); color: #FFC4C8;
                padding: 8px 12px; border-radius: 6px;
                text-align: left; font-weight: 600; border: none;
            }
            QPushButton:hover { background: rgba(239,68,68,0.35); color: white; }
        """)
        acik.clicked.connect(self.cikis_yap)
        al.addWidget(auser)
        al.addWidget(acik)
        l.addWidget(alt)

        return side

    def _side_style(self, aktif):
        if aktif:
            return """
                QPushButton {
                    background: rgba(10,147,150,0.35); color: white;
                    text-align: left; padding: 14px 18px; border: none;
                    border-left: 3px solid #94D2BD;
                    font-size: 14px; font-weight: 700;
                }
            """
        return """
            QPushButton {
                background: transparent; color: #DDEEEE;
                text-align: left; padding: 14px 18px; border: none;
                border-left: 3px solid transparent;
                font-size: 14px; font-weight: 500;
            }
            QPushButton:hover {
                background: rgba(10,147,150,0.2); color: white;
            }
        """

    def _baslik_bar(self):
        bar = QFrame()
        bar.setFixedHeight(64)
        bar.setStyleSheet(
            "background: white; border-bottom: 1px solid #E1E8ED;"
        )
        l = QHBoxLayout(bar)
        l.setContentsMargins(32, 0, 32, 0)
        self.sayfa_baslik = QLabel("Dashboard")
        self.sayfa_baslik.setStyleSheet(
            "font-size: 20px; font-weight: 800; color: #005F73;"
        )
        tarih = QLabel(f"📅  {datetime.now().strftime('%d.%m.%Y')}")
        tarih.setStyleSheet(
            "color: #64748B; font-size: 13px; font-weight: 600;"
        )
        l.addWidget(self.sayfa_baslik)
        l.addStretch()
        l.addWidget(tarih)
        return bar

    def _goster_sayfa(self, idx):
        for i, b in enumerate(self.side_butonlari):
            b.setStyleSheet(self._side_style(i == idx))
        basliklar = [
            "Dashboard", "Doktor Yönetimi", "Hasta Kayıtları",
            "Randevu Yönetimi", "Günlük Rapor",
        ]
        self.sayfa_baslik.setText(basliklar[idx])
        self.stack.setCurrentIndex(idx)

        if idx == 0:   self._dashboard_yukle()
        elif idx == 1: self._doktorlar_yukle()
        elif idx == 2: self._hastalar_yukle()
        elif idx == 3: self._randevular_yukle()
        elif idx == 4: self._rapor_yukle()

    # ============ Dashboard ============
    def _sayfa_dashboard(self):
        """Yönetim dashboard'u: stat kartlar + analiz kartları + 7-gün
        aktivite grafiği + bugünkü randevular tablosu.
        Tüm içerik ScrollArea içinde — yeni bölümlerle uzadı."""
        outer = QWidget()
        outer.setStyleSheet("background: #F5F9F9;")
        ol = QVBoxLayout(outer)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: #F5F9F9; }")

        content = QWidget()
        content.setStyleSheet("background: #F5F9F9;")
        l = QVBoxLayout(content)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        # Row 1 — stat cards
        l.addLayout(self._dash_stat_satiri())
        # Row 2 — analytics cards (3 kolon)
        l.addLayout(self._dash_analiz_satiri())
        # Row 3 — 7-gün aktivite grafiği
        l.addWidget(self._dash_chart_karti())
        # Row 4 — bugünün randevuları
        l.addWidget(self._dash_bugun_karti())

        scroll.setWidget(content)
        ol.addWidget(scroll)
        return outer

    # ---- Row 1: Stat cards ----
    def _dash_stat_satiri(self):
        row = QHBoxLayout()
        row.setSpacing(16)
        self.s_hasta        = StatCard("Toplam Hasta",      "0", "#0A9396")
        self.s_doktor       = StatCard("Toplam Doktor",     "0", "#005F73")
        self.s_aktif        = StatCard("Aktif Randevular",  "0", "#10B981")
        self.s_iptal_orani  = StatCard("İptal Oranı",      "0%", "#EF4444")
        for s in (self.s_hasta, self.s_doktor,
                  self.s_aktif, self.s_iptal_orani):
            row.addWidget(s)
        return row

    # ---- Row 2: 3 analiz kartı ----
    def _dash_analiz_satiri(self):
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(self._dash_top_doktorlar_karti(), 1)
        row.addWidget(self._dash_top_branslar_karti(), 1)
        row.addWidget(self._dash_son_hastalar_karti(), 1)
        return row

    def _dash_rozet(self, metin):
        """Analiz kartı başlık rozeti."""
        lbl = QLabel(metin)
        lbl.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.5px;
        """)
        lbl.setSizePolicy(QSizePolicy.Policy.Maximum,
                          QSizePolicy.Policy.Fixed)
        return lbl

    def _dash_baslik(self, metin):
        lbl = QLabel(metin)
        lbl.setStyleSheet(
            "color: #0B1F2A; font-size: 15px; font-weight: 800;"
            " background: transparent;"
        )
        return lbl

    @staticmethod
    def _initials(ad):
        parcalar = [p for p in (ad or "").replace("Dr.", "").strip().split() if p]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        return parcalar[0][:2].upper() if parcalar else "?"

    # En Çok Randevu Alan Doktorlar kartı ---------------------
    def _dash_top_doktorlar_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(22, 20, 22, 20)
        l.setSpacing(10)
        rsar = QHBoxLayout()
        rsar.addWidget(self._dash_rozet("EN ÇOK TALEP"))
        rsar.addStretch()
        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(self._dash_baslik("En Çok Randevu Alan Doktorlar"))
        l.addSpacing(4)

        self.top_doktor_l = QVBoxLayout()
        self.top_doktor_l.setSpacing(6)
        l.addLayout(self.top_doktor_l)
        l.addStretch()
        return card

    def _top_doktor_satiri(self, rank, ad, uz, n):
        w = QFrame()
        w.setStyleSheet("""
            QFrame {
                background: #FAFCFC;
                border: 1px solid #EEF3F4;
                border-radius: 10px;
            }
        """)
        l = QHBoxLayout(w)
        l.setContentsMargins(10, 7, 10, 7)
        l.setSpacing(10)

        rank_lbl = QLabel(f"#{rank}")
        rank_lbl.setFixedWidth(24)
        rank_lbl.setStyleSheet(
            "color: #0A9396; font-size: 12px; font-weight: 800;"
            " background: transparent;"
        )

        avatar = QLabel(self._initials(ad))
        avatar.setFixedSize(30, 30)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A9396, stop:1 #005F73);
            color: white; font-size: 11px; font-weight: 800;
            border-radius: 15px;
        """)

        v = QVBoxLayout()
        v.setSpacing(1)
        ad_lbl = QLabel(ad)
        ad_lbl.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 800;"
            " background: transparent;"
        )
        uz_lbl = QLabel(uz)
        uz_lbl.setStyleSheet(
            "color: #64748B; font-size: 10px; background: transparent;"
        )
        v.addWidget(ad_lbl)
        v.addWidget(uz_lbl)

        cnt = QLabel(f"{n}")
        cnt.setStyleSheet("""
            color: #005F73; background: #E8F5F4;
            padding: 4px 11px; border-radius: 10px;
            font-size: 11px; font-weight: 800;
        """)
        cnt.setSizePolicy(QSizePolicy.Policy.Maximum,
                          QSizePolicy.Policy.Fixed)

        l.addWidget(rank_lbl)
        l.addWidget(avatar)
        l.addLayout(v, 1)
        l.addWidget(cnt)
        return w

    # En Yoğun Branşlar kartı ---------------------------------
    def _dash_top_branslar_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(22, 20, 22, 20)
        l.setSpacing(10)
        rsar = QHBoxLayout()
        rsar.addWidget(self._dash_rozet("YOĞUNLUK"))
        rsar.addStretch()
        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(self._dash_baslik("En Yoğun Branşlar"))
        l.addSpacing(4)

        self.top_brans_l = QVBoxLayout()
        self.top_brans_l.setSpacing(10)
        l.addLayout(self.top_brans_l)
        l.addStretch()
        return card

    def _brans_bar_satiri(self, uz, n, max_n):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(0)
        name = QLabel(uz)
        name.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        cnt = QLabel(str(n))
        cnt.setStyleSheet(
            "color: #005F73; font-size: 11px; font-weight: 800;"
            " background: transparent;"
        )
        top.addWidget(name)
        top.addStretch()
        top.addWidget(cnt)

        pb = QProgressBar()
        pb.setFixedHeight(8)
        pb.setMinimum(0)
        pb.setMaximum(max_n if max_n > 0 else 1)
        pb.setValue(n)
        pb.setTextVisible(False)
        pb.setStyleSheet("""
            QProgressBar {
                background: #F1F5F9;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0A9396, stop:1 #10B981);
                border-radius: 4px;
            }
        """)

        l.addLayout(top)
        l.addWidget(pb)
        return w

    # Son Eklenen Hastalar kartı ------------------------------
    def _dash_son_hastalar_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(22, 20, 22, 20)
        l.setSpacing(10)
        rsar = QHBoxLayout()
        rsar.addWidget(self._dash_rozet("YENİ KAYIT"))
        rsar.addStretch()
        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(self._dash_baslik("Son Eklenen Hastalar"))
        l.addSpacing(4)

        self.son_hasta_l = QVBoxLayout()
        self.son_hasta_l.setSpacing(6)
        l.addLayout(self.son_hasta_l)
        l.addStretch()
        return card

    def _son_hasta_satiri(self, hid, ad, tc, tel):
        from utils.helpers import tc_maskele
        w = QFrame()
        w.setStyleSheet("""
            QFrame {
                background: #FAFCFC;
                border: 1px solid #EEF3F4;
                border-radius: 10px;
            }
        """)
        l = QHBoxLayout(w)
        l.setContentsMargins(10, 7, 10, 7)
        l.setSpacing(10)

        avatar = QLabel(self._initials(ad))
        avatar.setFixedSize(30, 30)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: #E8F5F4;
            color: #005F73; font-size: 11px; font-weight: 800;
            border-radius: 15px;
        """)

        v = QVBoxLayout()
        v.setSpacing(1)
        ad_lbl = QLabel(ad)
        ad_lbl.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 800;"
            " background: transparent;"
        )
        alt_lbl = QLabel(f"{tel}  ·  {tc_maskele(tc)}")
        alt_lbl.setStyleSheet(
            "color: #64748B; font-size: 10px; background: transparent;"
        )
        v.addWidget(ad_lbl)
        v.addWidget(alt_lbl)

        id_badge = QLabel(f"#{hid:05d}")
        id_badge.setStyleSheet("""
            color: #475569; background: #F1F5F9;
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800;
        """)
        id_badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                               QSizePolicy.Policy.Fixed)

        l.addWidget(avatar)
        l.addLayout(v, 1)
        l.addWidget(id_badge)
        return w

    # 7-Gün Chart kartı ---------------------------------------
    def _dash_chart_karti(self):
        card = Card()
        l = QVBoxLayout(card)
        l.setContentsMargins(28, 22, 28, 22)
        l.setSpacing(12)

        rsar = QHBoxLayout()
        rsar.addWidget(self._dash_rozet("AKTİVİTE"))
        rsar.addStretch()
        l.addLayout(rsar)
        l.addSpacing(2)
        l.addWidget(self._dash_baslik("Son 7 Gün Randevu Hareketi"))

        self.chart_alt = QLabel("En yoğun gün verisi yükleniyor…")
        self.chart_alt.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        l.addWidget(self.chart_alt)
        l.addSpacing(6)

        # Chart host — 7 kolon buraya eklenir
        self.chart_host = QWidget()
        self.chart_host.setStyleSheet("background: transparent;")
        self.chart_host.setMinimumHeight(210)
        self.chart_row = QHBoxLayout(self.chart_host)
        self.chart_row.setContentsMargins(0, 10, 0, 0)
        self.chart_row.setSpacing(6)
        l.addWidget(self.chart_host)
        return card

    def _chart_sutunu(self, tarih_str, n, max_n):
        sutun = QWidget()
        sutun.setStyleSheet("background: transparent;")
        sl = QVBoxLayout(sutun)
        sl.setContentsMargins(2, 0, 2, 0)
        sl.setSpacing(4)

        # Üst: stretch → sayı → bar → tarih etiketi
        sl.addStretch()

        cnt = QLabel(str(n))
        cnt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cnt.setStyleSheet(
            "color: #0B1F2A; font-size: 13px; font-weight: 800;"
            " background: transparent;"
        )
        sl.addWidget(cnt)

        # Bar yüksekliği (min 12, max 140)
        if max_n > 0:
            h = int(12 + (n / max_n) * 130)
        else:
            h = 12
        bar = QFrame()
        bar.setFixedHeight(h)
        if n == 0:
            bar.setStyleSheet("""
                background: #E1E8ED;
                border-radius: 6px;
            """)
        else:
            bar.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0A9396, stop:1 #005F73);
                border-radius: 6px;
            """)
        sl.addWidget(bar)

        # Alt etiket
        try:
            dt = datetime.strptime(tarih_str, "%Y-%m-%d")
            gunler = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
            gun_metin = f"{gunler[dt.weekday()]}\n{dt.strftime('%d.%m')}"
        except ValueError:
            gun_metin = tarih_str
        dt_lbl = QLabel(gun_metin)
        dt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dt_lbl.setStyleSheet(
            "color: #64748B; font-size: 10px; font-weight: 700;"
            " background: transparent;"
        )
        sl.addWidget(dt_lbl)
        return sutun

    # Bugünkü Randevular tablosu ------------------------------
    def _dash_bugun_karti(self):
        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 22, 28, 22)
        cl.setSpacing(10)

        head = QHBoxLayout()
        hv = QVBoxLayout()
        hv.setSpacing(2)
        rsar = QHBoxLayout()
        rsar.addWidget(self._dash_rozet("BUGÜN"))
        rsar.addStretch()
        hv.addLayout(rsar)
        hv.addWidget(self._dash_baslik("Bugünün Randevuları"))
        head.addLayout(hv)
        head.addStretch()

        self.bugun_sayi_pill = QLabel("0 randevu")
        self.bugun_sayi_pill.setStyleSheet("""
            color: #005F73; background: #E8F5F4;
            padding: 6px 14px; border-radius: 12px;
            font-size: 12px; font-weight: 800;
        """)
        head.addWidget(self.bugun_sayi_pill)
        cl.addLayout(head)
        cl.addSpacing(4)

        self.dash_tablo = QTableWidget(0, 5)
        self.dash_tablo.setHorizontalHeaderLabels(
            ["SAAT", "DOKTOR", "BRANŞ", "HASTA", "DURUM"]
        )
        self.dash_tablo.verticalHeader().setVisible(False)
        self.dash_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.dash_tablo.setShowGrid(False)
        self.dash_tablo.setAlternatingRowColors(True)
        # Per-column: SAAT ve DURUM sabit; diğerleri esnek
        dh = self.dash_tablo.horizontalHeader()
        dh.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)        # SAAT
        dh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)      # DOKTOR
        dh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)        # BRANŞ
        dh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)      # HASTA
        dh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)        # DURUM
        self.dash_tablo.setColumnWidth(0, 90)
        self.dash_tablo.setColumnWidth(2, 170)
        self.dash_tablo.setColumnWidth(4, 170)
        self.dash_tablo.setMinimumHeight(320)
        cl.addWidget(self.dash_tablo)
        return card

    # ---- Yükleme ----
    def _dashboard_yukle(self):
        sistem = self.sistem
        ist = sistem.istatistikler()
        oran = sistem.iptal_orani()

        # Row 1 — stat cards
        self.s_hasta.setDeger(ist["toplam_hasta"])
        self.s_doktor.setDeger(ist["toplam_doktor"])
        self.s_aktif.setDeger(ist["aktif_randevu"])
        self.s_iptal_orani.setDeger(f"{oran * 100:.1f}%")

        # Row 2 — top doktorlar
        self._temizle_layout(self.top_doktor_l)
        for i, (ad, uz, n) in enumerate(
                sistem.en_cok_randevu_alan_doktorlar(5)):
            self.top_doktor_l.addWidget(
                self._top_doktor_satiri(i + 1, ad, uz, n))

        # Row 2 — top branslar
        self._temizle_layout(self.top_brans_l)
        brans_rows = sistem.en_yogun_branslar(6)
        max_n = max((r[1] for r in brans_rows), default=0)
        for uz, n in brans_rows:
            self.top_brans_l.addWidget(
                self._brans_bar_satiri(uz, n, max_n))

        # Row 2 — son hastalar
        self._temizle_layout(self.son_hasta_l)
        for (hid, ad, tc, tel) in sistem.son_eklenen_hastalar(5):
            self.son_hasta_l.addWidget(
                self._son_hasta_satiri(hid, ad, tc, tel))

        # Row 3 — 7-gün grafik
        self._temizle_layout(self.chart_row)
        hareket = sistem.son_7_gun_randevu_hareketi()
        chart_max = max((n for _, n in hareket), default=0)
        for tarih_str, n in hareket:
            self.chart_row.addWidget(
                self._chart_sutunu(tarih_str, n, chart_max))

        # Chart subtitle: en yoğun gün
        en_yog = sistem.en_yogun_gun()
        if en_yog:
            from utils.helpers import tarih_formatla
            t, n = en_yog
            self.chart_alt.setText(
                f"⚡  En Yoğun Gün: {tarih_formatla(t)}  •  "
                f"{n} randevu    ·    Bugün: {ist['bugun_randevu']} "
                f"randevu"
            )
        else:
            self.chart_alt.setText(
                f"Bugün: {ist['bugun_randevu']} randevu  "
                f"•  Henüz yeterli veri yok."
            )

        # Row 4 — bugünkü randevular
        bugun = datetime.now().strftime("%Y-%m-%d")
        self.bugun_sayi_pill.setText(f"{ist['bugun_randevu']} randevu")
        randevular = sistem.gunluk_rapor(bugun)
        self.dash_tablo.setRowCount(0)
        for r in randevular:
            tarih_s, saat, dad, dbr, had, durum = r
            row = self.dash_tablo.rowCount()
            self.dash_tablo.insertRow(row)
            self.dash_tablo.setItem(row, 0, QTableWidgetItem(saat))
            self.dash_tablo.setItem(row, 1, QTableWidgetItem(dad))
            self.dash_tablo.setItem(row, 2, QTableWidgetItem(dbr))
            self.dash_tablo.setItem(row, 3, QTableWidgetItem(had))
            self.dash_tablo.setCellWidget(row, 4, durum_badge_widget(durum))
            self.dash_tablo.setRowHeight(row, 54)

    # ---- Yardımcı: bir layout'un tüm child widget'larını temizler ----
    @staticmethod
    def _temizle_layout(lay):
        while lay.count():
            it = lay.takeAt(0)
            if it and it.widget():
                it.widget().deleteLater()

    # ============ Doktorlar ============
    def _sayfa_doktorlar(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        form = Card()
        fl = QVBoxLayout(form)
        fl.setContentsMargins(28, 22, 28, 22)
        fb = QLabel("Yeni Doktor Ekle")
        fb.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #005F73;"
        )
        fl.addWidget(fb)
        fl.addSpacing(10)

        row = QHBoxLayout()
        self.yd_ad = QLineEdit()
        self.yd_ad.setPlaceholderText("Doktor Adı (örn: Dr. Ahmet Yıldız)")
        self.yd_brans = QComboBox()
        for b in RandevuSistemi.BRANSLAR:
            self.yd_brans.addItem(b)
        ekle_btn = QPushButton("+ Ekle")
        ekle_btn.setFixedWidth(130)
        ekle_btn.clicked.connect(self._doktor_ekle)
        row.addWidget(self.yd_ad, 2)
        row.addWidget(self.yd_brans, 1)
        row.addWidget(ekle_btn)
        fl.addLayout(row)
        l.addWidget(form)

        liste = Card()
        ll = QVBoxLayout(liste)
        ll.setContentsMargins(28, 22, 28, 22)
        lb = QLabel("Doktor Listesi")
        lb.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #005F73;"
        )
        ll.addWidget(lb)
        ll.addSpacing(10)

        self.dok_tablo = QTableWidget(0, 4)
        self.dok_tablo.setHorizontalHeaderLabels(
            ["ID", "Doktor Adı", "Uzmanlık Alanı", "İşlem"]
        )
        self.dok_tablo.verticalHeader().setVisible(False)
        self.dok_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.dok_tablo.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.dok_tablo.setMinimumHeight(380)
        ll.addWidget(self.dok_tablo)
        l.addWidget(liste)

        return w

    def _doktor_ekle(self):
        ad = self.yd_ad.text().strip()
        brans = self.yd_brans.currentText()
        try:
            self.sistem.doktor_ekle(ad, brans)
            QMessageBox.information(self, "Başarılı",
                                    f"{ad} ({brans}) sisteme eklendi.")
            self.yd_ad.clear()
            self._doktorlar_yukle()
        except ValueError as e:
            QMessageBox.warning(self, "Uyarı", str(e))

    def _doktorlar_yukle(self):
        self.dok_tablo.setRowCount(0)
        for d in self.sistem.tum_doktorlar():
            row = self.dok_tablo.rowCount()
            self.dok_tablo.insertRow(row)
            self.dok_tablo.setItem(row, 0, QTableWidgetItem(str(d.doktor_id)))
            self.dok_tablo.setItem(row, 1, QTableWidgetItem(d.ad))
            self.dok_tablo.setItem(row, 2, QTableWidgetItem(d.uzmanlik))
            sil = QPushButton("🗑  Sil")
            sil.setCursor(Qt.CursorShape.PointingHandCursor)
            sil.setStyleSheet("""
                QPushButton {
                    background: #EF4444; color: white;
                    padding: 6px 14px; border-radius: 6px;
                    font-weight: 600; min-height: 14px;
                }
                QPushButton:hover { background: #DC2626; }
            """)
            sil.clicked.connect(
                lambda _, did=d.doktor_id, dad=d.ad: self._doktor_sil(did, dad)
            )
            self.dok_tablo.setCellWidget(row, 3, sil)
            self.dok_tablo.setRowHeight(row, 46)

    def _doktor_sil(self, did, dad):
        cevap = QMessageBox.question(
            self, "Onay",
            f"{dad} silinecek. Bu doktora ait tüm randevular da silinecektir.\n"
            "Devam etmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sistem.doktor_sil(did)
            self._doktorlar_yukle()

    # ============ Hastalar ============
    def _sayfa_hastalar(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 22, 28, 22)
        ust = QHBoxLayout()
        t = QLabel("Hasta Kayıtları")
        t.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #005F73;"
        )
        ara_lbl = QLabel("Ara:")
        ara_lbl.setStyleSheet(
            "color: #475569; font-size: 12px; font-weight: 600;"
        )
        self.hasta_ara = QLineEdit()
        self.hasta_ara.setPlaceholderText("Ad veya TC ile ara…")
        self.hasta_ara.setFixedWidth(260)
        self.hasta_ara.textChanged.connect(self._hastalar_yukle)
        ust.addWidget(t)
        ust.addStretch()
        ust.addWidget(ara_lbl)
        ust.addWidget(self.hasta_ara)
        cl.addLayout(ust)
        cl.addSpacing(10)

        self.has_tablo = QTableWidget(0, 4)
        self.has_tablo.setHorizontalHeaderLabels(
            ["ID", "Ad Soyad", "TC Kimlik No", "Telefon"]
        )
        self.has_tablo.verticalHeader().setVisible(False)
        self.has_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.has_tablo.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.has_tablo.setMinimumHeight(520)
        cl.addWidget(self.has_tablo)
        l.addWidget(card)
        return w

    def _hastalar_yukle(self):
        q = (self.hasta_ara.text() or "").lower().strip()
        self.has_tablo.setRowCount(0)
        for h in self.sistem.tum_hastalar():
            if q and q not in h[1].lower() and q not in h[2]:
                continue
            row = self.has_tablo.rowCount()
            self.has_tablo.insertRow(row)
            self.has_tablo.setItem(row, 0, QTableWidgetItem(str(h[0])))
            self.has_tablo.setItem(row, 1, QTableWidgetItem(h[1]))
            self.has_tablo.setItem(row, 2, QTableWidgetItem(h[2]))
            self.has_tablo.setItem(row, 3, QTableWidgetItem(h[3]))
            self.has_tablo.setRowHeight(row, 42)

    # ============ Randevular ============
    def _sayfa_randevular(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 22, 28, 22)

        ust = QHBoxLayout()
        t = QLabel("Tüm Randevular")
        t.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #005F73;"
        )
        d_lbl = QLabel("Durum:")
        d_lbl.setStyleSheet(
            "color: #475569; font-size: 12px; font-weight: 600;"
        )
        self.rand_durum = QComboBox()
        self.rand_durum.addItems(
            ["Tümü", "Aktif", "Beklemede", "Süresi Doldu", "İptal"])
        self.rand_durum.setFixedWidth(160)
        self.rand_durum.currentIndexChanged.connect(self._randevular_yukle)
        ust.addWidget(t)
        ust.addStretch()
        ust.addWidget(d_lbl)
        ust.addWidget(self.rand_durum)
        cl.addLayout(ust)
        cl.addSpacing(10)

        self.rand_tablo = QTableWidget(0, 8)
        self.rand_tablo.setHorizontalHeaderLabels(
            ["ID", "Tarih", "Saat", "Doktor", "Branş", "Hasta",
             "Durum", "İşlem"]
        )
        self.rand_tablo.verticalHeader().setVisible(False)
        self.rand_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.rand_tablo.setShowGrid(False)
        self.rand_tablo.setAlternatingRowColors(True)
        # Per-column resize — İşlem kolonu sabit 200px, esneyenler Doktor/Hasta
        rh = self.rand_tablo.horizontalHeader()
        rh.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)      # ID
        rh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)      # Tarih
        rh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)      # Saat
        rh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)    # Doktor
        rh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)      # Branş
        rh.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)    # Hasta
        rh.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)      # Durum
        rh.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)      # İşlem
        self.rand_tablo.setColumnWidth(0, 60)   # ID
        self.rand_tablo.setColumnWidth(1, 110)  # Tarih
        self.rand_tablo.setColumnWidth(2, 80)   # Saat
        self.rand_tablo.setColumnWidth(4, 160)  # Branş
        self.rand_tablo.setColumnWidth(6, 160)  # Durum
        self.rand_tablo.setColumnWidth(7, 200)  # İşlem (Düzenle + İptal)
        self.rand_tablo.setMinimumHeight(520)
        cl.addWidget(self.rand_tablo)
        l.addWidget(card)
        return w

    def _randevular_yukle(self):
        filtre = self.rand_durum.currentText()
        beklenen = DURUM_FILTRE_MAP.get(filtre)
        self.rand_tablo.setRowCount(0)
        for r in self.sistem.tum_randevular():
            rid, tarih, saat, dad, dbr, had, htc, durum = r
            if beklenen is not None and durum != beklenen:
                continue
            row = self.rand_tablo.rowCount()
            self.rand_tablo.insertRow(row)
            self.rand_tablo.setItem(row, 0, QTableWidgetItem(str(rid)))
            self.rand_tablo.setItem(row, 1, QTableWidgetItem(tarih_formatla(tarih)))
            self.rand_tablo.setItem(row, 2, QTableWidgetItem(saat))
            self.rand_tablo.setItem(row, 3, QTableWidgetItem(dad))
            self.rand_tablo.setItem(row, 4, QTableWidgetItem(dbr))
            self.rand_tablo.setItem(row, 5, QTableWidgetItem(had))
            self.rand_tablo.setCellWidget(row, 6, durum_badge_widget(durum))
            # Aksiyon kolonu — Düzenle + İptal (aktif/beklemede için)
            self.rand_tablo.setCellWidget(
                row, 7,
                self._randevu_islem_widget(
                    rid, tarih, saat, dad, dbr, had, durum))
            self.rand_tablo.setRowHeight(row, 58)

    # ============ Rapor ============
    def _sayfa_rapor(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 26, 32, 32)
        l.setSpacing(20)

        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 22, 28, 22)

        ust = QHBoxLayout()
        t = QLabel("Günlük Randevu Raporu")
        t.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #005F73;"
        )
        tl = QLabel("Tarih:")
        tl.setStyleSheet(
            "color: #475569; font-size: 12px; font-weight: 600;"
        )
        self.rap_tarih = QDateEdit()
        self.rap_tarih.setCalendarPopup(True)
        self.rap_tarih.setDate(QDate.currentDate())
        self.rap_tarih.setDisplayFormat("dd.MM.yyyy")
        self.rap_tarih.setFixedWidth(160)
        self.rap_tarih.dateChanged.connect(self._rapor_yukle)
        ust.addWidget(t)
        ust.addStretch()
        ust.addWidget(tl)
        ust.addWidget(self.rap_tarih)
        cl.addLayout(ust)
        cl.addSpacing(10)

        self.rap_ozet = QLabel("")
        self.rap_ozet.setStyleSheet(
            "color: #005F73; font-size: 13px; font-weight: 600;"
        )
        cl.addWidget(self.rap_ozet)
        cl.addSpacing(8)

        self.rap_tablo = QTableWidget(0, 5)
        self.rap_tablo.setHorizontalHeaderLabels(
            ["SAAT", "DOKTOR", "BRANŞ", "HASTA", "DURUM"]
        )
        self.rap_tablo.verticalHeader().setVisible(False)
        self.rap_tablo.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.rap_tablo.setShowGrid(False)
        self.rap_tablo.setAlternatingRowColors(True)
        rph = self.rap_tablo.horizontalHeader()
        rph.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)     # SAAT
        rph.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)   # DOKTOR
        rph.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)     # BRANŞ
        rph.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)   # HASTA
        rph.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)     # DURUM
        self.rap_tablo.setColumnWidth(0, 90)
        self.rap_tablo.setColumnWidth(2, 170)
        self.rap_tablo.setColumnWidth(4, 170)
        self.rap_tablo.setMinimumHeight(470)
        cl.addWidget(self.rap_tablo)

        l.addWidget(card)
        return w

    def _rapor_yukle(self):
        tarih = self.rap_tarih.date().toString("yyyy-MM-dd")
        randevular = self.sistem.gunluk_rapor(tarih)
        aktif   = sum(1 for r in randevular if r[5] == "aktif")
        beklem  = sum(1 for r in randevular if r[5] == "beklemede")
        gecti   = sum(1 for r in randevular if r[5] == "gecti")
        iptal   = sum(1 for r in randevular if r[5] == "iptal")
        self.rap_ozet.setText(
            f"📊  Toplam: {len(randevular)}    •    "
            f"Aktif: {aktif}    •    Beklemede: {beklem}    •    "
            f"Süresi Dolan: {gecti}    •    İptal: {iptal}"
        )
        self.rap_tablo.setRowCount(0)
        for r in randevular:
            tarih_s, saat, dad, dbr, had, durum = r
            row = self.rap_tablo.rowCount()
            self.rap_tablo.insertRow(row)
            self.rap_tablo.setItem(row, 0, QTableWidgetItem(saat))
            self.rap_tablo.setItem(row, 1, QTableWidgetItem(dad))
            self.rap_tablo.setItem(row, 2, QTableWidgetItem(dbr))
            self.rap_tablo.setItem(row, 3, QTableWidgetItem(had))
            self.rap_tablo.setCellWidget(row, 4, durum_badge_widget(durum))
            self.rap_tablo.setRowHeight(row, 54)

    # ============ Randevu yönetimi (admin işlemleri) ============
    def _randevu_islem_widget(self, rid, tarih, saat, dad, dbr, had, durum):
        """Aktif/beklemede: Düzenle + İptal butonları; diğerlerinde '—'.
        Ortak tablo_aksiyon_widget helper'ı kullanır — boyut + hizalama
        tek noktadan yönetilir."""
        if durum in ("aktif", "beklemede"):
            return tablo_aksiyon_widget([
                ("Düzenle", "secondary",
                 lambda r=rid, t=tarih, s=saat, d=dad, u=dbr, h=had:
                 self._randevu_duzenle(r, t, s, d, u, h)),
                ("İptal", "danger",
                 lambda r=rid: self._randevu_iptal_admin(r)),
            ])
        return tablo_bos_hucre("—")

    def _randevu_duzenle(self, rid, tarih, saat, dad, dbr, had):
        """Taşıma modal'ı açar, başarılıysa tabloyu + dashboard'u yeniler."""
        from ui.components import RandevuTasiDialog
        dlg = RandevuTasiDialog(
            self.sistem, rid, tarih, saat, dad, dbr, had, parent=self)
        dlg.tasindi.connect(self._randevu_sonrasi_yenile)
        dlg.exec()

    def _randevu_iptal_admin(self, rid):
        """Onay alarak iptal; sonrasında tablo + dashboard refresh."""
        cevap = QMessageBox.question(
            self, "Randevu İptali",
            f"#{rid} numaralı randevuyu iptal etmek istediğinizden "
            "emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sistem.randevu_iptal(rid)
            self._randevu_sonrasi_yenile()

    def _randevu_sonrasi_yenile(self):
        """Reschedule/iptal sonrası ilgili listeleri tazeler."""
        self._randevular_yukle()
        # Dashboard'daki bugün tablosu + stat'lar da etkilenebilir
        try:
            self._dashboard_yukle()
        except Exception:
            pass

    def cikis_yap(self):
        # Session temizle + login ekranına dön
        from models.router import login_ekranina_don
        self.login = login_ekranina_don(self.sistem.db)
        self.login.show()
        self.close()

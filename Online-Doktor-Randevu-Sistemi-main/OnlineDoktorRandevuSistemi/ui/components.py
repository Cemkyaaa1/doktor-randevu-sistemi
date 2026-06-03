"""
Tekrar kullanılabilir UI bileşenleri:
- Card, StatCard, StatMini, DoktorKarti, EmptyState
- RandevuDialog (modal randevu oluşturma)
- Toast (yan bildirim)
- golge_efekti / flash_error (animasyon yardımcıları)
"""
from PySide6.QtWidgets import (
    QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget,
    QSizePolicy, QDialog, QDateEdit, QGridLayout, QMessageBox,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QScrollArea,
)
from PySide6.QtCore import (
    Qt, Signal, QDate, QTimer, QPropertyAnimation, QPoint,
    QSequentialAnimationGroup, QEasingCurve, QRect,
)
from PySide6.QtGui import (
    QColor, QPixmap, QPainter, QPainterPath, QLinearGradient,
    QPen, QFont,
)
from datetime import datetime
import os


# ============================================================
# Proje kökü — assets/doktorlar/*.* göreli path'lerini çözmek için
# ============================================================
_PROJE_KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _tr_normalize(s):
    """'Ayşe.Kaya' → 'ayse.kaya'. Türkçe karakter + case normalize."""
    if not s:
        return ""
    tr_map = str.maketrans({
        "Ç": "c", "ç": "c", "Ğ": "g", "ğ": "g",
        "I": "i", "İ": "i", "ı": "i",
        "Ö": "o", "ö": "o", "Ş": "s", "ş": "s",
        "Ü": "u", "ü": "u",
    })
    return s.translate(tr_map).lower()


def _foto_absolute(rel_path):
    """Doktor fotoğrafı için akıllı path çözümleyici.

    1) Exact path dener (proje kökü ile birleştirerek)
    2) Yoksa klasörü tarayıp TR-normalize edilmiş base name eşleşmesi arar.
       Bu sayede:
         DB: assets/doktorlar/ayse.kaya.png
         Disk: assets/doktorlar/Ayse.kaya.jpg  →  eşleşir
         DB: assets/doktorlar/erdem.yucesan.png
         Disk: assets/doktorlar/erdem.yücesan.jpg → eşleşir
    3) Bulamazsa None (UI fallback'e düşer).
    """
    if not rel_path:
        return None

    # 1) Exact path
    candidate = (
        rel_path if os.path.isabs(rel_path)
        else os.path.join(_PROJE_KOK, rel_path)
    )
    if os.path.exists(candidate):
        return candidate

    # 2) Klasörü tara, fuzzy match
    klasor = os.path.dirname(candidate)
    aranan_base = _tr_normalize(
        os.path.splitext(os.path.basename(candidate))[0]
    )
    if not aranan_base or not os.path.isdir(klasor):
        return None

    try:
        dosyalar = os.listdir(klasor)
    except OSError:
        return None

    for fname in dosyalar:
        fbase = os.path.splitext(fname)[0]
        if _tr_normalize(fbase) == aranan_base:
            return os.path.join(klasor, fname)

    return None


# ============================================================
# DoktorAvatar — foto varsa yuvarlak pixmap, yoksa gradient initials
# ============================================================
class DoktorAvatar(QLabel):
    """
    Her yerde tutarlı doktor avatar widget'ı.

    - foto_path mevcut + yüklenebiliyorsa: QPainter ile dairesel clip
      üzerinde KeepAspectRatioByExpanding + SmoothTransformation ile
      hasarsız ölçeklenmiş pixmap çizilir.
    - Aksi halde (dosya yok / yüklenemiyor): aynı dairesel alana
      turkuaz→petrol gradient + ortalı beyaz initials fallback.
    - show_status=True ise sağ-alt köşede beyaz borderli yeşil nokta
      (aktif doktor göstergesi).

    Tüm boyutlarda (size) aynı render mantığı çalışır.
    """

    def __init__(self, initials, foto_path=None, size=56,
                 show_status=False, parent=None):
        super().__init__(parent)
        self._initials = (initials or "DR")[:3]
        self._foto_path = foto_path
        self._size = size
        self._show_status = show_status
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background: transparent; border: none;")
        self._render()

    def _render(self):
        target = QPixmap(self._size, self._size)
        target.fill(Qt.GlobalColor.transparent)

        painter = QPainter(target)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform, True)

        # Dairesel clip path — hem foto hem initials fallback için
        path = QPainterPath()
        path.addEllipse(0, 0, self._size, self._size)
        painter.setClipPath(path)

        abs_path = _foto_absolute(self._foto_path)
        foto_yuklendi = False
        if abs_path and os.path.exists(abs_path):
            pm = QPixmap(abs_path)
            if not pm.isNull():
                scaled = pm.scaled(
                    self._size, self._size,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                # Scaled pixmap merkezden kırpılmış şekilde çizilir
                ox = (self._size - scaled.width()) // 2
                oy = (self._size - scaled.height()) // 2
                painter.drawPixmap(ox, oy, scaled)
                foto_yuklendi = True

        if not foto_yuklendi:
            # Fallback: gradient + initials
            gradient = QLinearGradient(0, 0, self._size, self._size)
            gradient.setColorAt(0, QColor("#0A9396"))
            gradient.setColorAt(1, QColor("#005F73"))
            painter.fillRect(0, 0, self._size, self._size, gradient)

            painter.setPen(QColor("white"))
            font = QFont()
            font.setPixelSize(max(11, int(self._size * 0.34)))
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(
                QRect(0, 0, self._size, self._size),
                int(Qt.AlignmentFlag.AlignCenter),
                self._initials,
            )

        # Status dot — clip kapatıp köşeden taşmaya izin ver
        if self._show_status:
            painter.setClipping(False)
            dot_size = max(10, self._size // 6)
            margin = max(1, self._size // 28)
            x = self._size - dot_size - margin
            y = self._size - dot_size - margin
            painter.setPen(QPen(QColor("white"), 2))
            painter.setBrush(QColor("#10B981"))
            painter.drawEllipse(x, y, dot_size, dot_size)

        painter.end()
        self.setPixmap(target)
        self.setText("")





# ============================================================
# Temel kart
# ============================================================
class Card(QFrame):
    """Beyaz zeminli, yumuşak kenarlı kart kutusu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setFrameShape(QFrame.Shape.NoFrame)


# ============================================================
# Dashboard: büyük sayısal istatistik kartı (admin/doktor paneli için)
# ============================================================
class StatCard(QFrame):
    """Dashboard için renkli sayısal istatistik kartı."""

    def __init__(self, baslik, deger, renk="#0A9396", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setMinimumHeight(120)
        self.setMaximumHeight(130)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(4)

        baslik_lbl = QLabel(baslik)
        baslik_lbl.setStyleSheet(
            "color: #64748B; font-size: 12px; font-weight: 600;"
            " letter-spacing: 0.3px; background: transparent;"
        )

        self.deger_lbl = QLabel(str(deger))
        self.deger_lbl.setStyleSheet(
            f"color: {renk}; font-size: 30px; font-weight: 800;"
            " background: transparent;"
        )

        lay.addWidget(baslik_lbl)
        lay.addStretch()
        lay.addWidget(self.deger_lbl)

    def setDeger(self, deger):
        self.deger_lbl.setText(str(deger))


# ============================================================
# Hasta paneli mini istatistik kartı (ikon kapsüllü)
# ============================================================
class StatMini(QFrame):
    """Yatay mini stat kartı: sol ikon kapsülü + sağda sayı + etiket."""

    def __init__(self, ikon, deger, baslik, renk="#0A9396", parent=None):
        super().__init__(parent)
        self.renk = renk
        self.setObjectName("statMini")
        self.setMinimumHeight(104)
        self._kur(ikon, deger, baslik)

    def _kur(self, ikon, deger, baslik):
        # BG/border app-level QSS (QFrame#statMini) tarafından yönetilir.
        l = QHBoxLayout(self)
        l.setContentsMargins(20, 18, 20, 18)
        l.setSpacing(16)

        ik_kap = QFrame()
        ik_kap.setObjectName("statIkonKap")
        ik_kap.setFixedSize(50, 50)
        # Bu renk soft zemin tipin rengine bağlı — inline kalmalı
        ik_kap.setStyleSheet(f"""
            QFrame#statIkonKap {{
                background: {self._renk_soft()};
                border: none;
                border-radius: 14px;
            }}
        """)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ik = QLabel(ikon)
        ik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ik.setStyleSheet(
            f"color: {self.renk}; font-size: 22px; background: transparent;"
        )
        ikl.addWidget(ik)

        v = QVBoxLayout()
        v.setSpacing(2)
        self.deger_lbl = QLabel(str(deger))
        # Renk → app QSS'ten (QLabel#statDeger); burada sadece boyut/font
        self.deger_lbl.setObjectName("statDeger")
        self.deger_lbl.setStyleSheet(
            "font-size: 22px; font-weight: 800; background: transparent;"
        )
        b_lbl = QLabel(baslik)
        b_lbl.setObjectName("cardSubtitle")
        b_lbl.setStyleSheet(
            "font-size: 12px; font-weight: 600;"
            " background: transparent; letter-spacing: 0.2px;"
        )
        v.addWidget(self.deger_lbl)
        v.addWidget(b_lbl)

        l.addWidget(ik_kap)
        l.addLayout(v, 1)

    def _renk_soft(self):
        paleti = {
            "#0A9396": "#E8F5F4",
            "#6366F1": "#EEF0FE",
            "#F59E0B": "#FEF3C7",
            "#10B981": "#D1FAE5",
            "#EF4444": "#FEE2E2",
            "#005F73": "#D9EAEE",
        }
        return paleti.get(self.renk, "#F1F5F9")

    def setDeger(self, val):
        self.deger_lbl.setText(str(val))


# ============================================================
# Doktor kartı — premium
# ============================================================
class DoktorKarti(QFrame):
    """Gradient avatar + uzmanlık badge + favori yıldızı + durum + deneyim
    + CTA. favori_mi başlangıç durumunu belirler; kullanıcı butona basınca
    favori_degisti(doktor, yeni_durum) sinyali emit edilir."""

    secildi        = Signal(object)        # Doktor objesi
    favori_degisti = Signal(object, bool)  # (Doktor, yeni_durum)

    def __init__(self, doktor, deneyim="10+ yıl",
                 favori_mi=False, parent=None):
        super().__init__(parent)
        self.doktor = doktor
        self.deneyim = deneyim
        self._favori_mi = bool(favori_mi)
        self.setObjectName("doktorKart")
        self.setMinimumHeight(260)
        self.setMinimumWidth(260)
        self._kur_ui()

    def _initials(self):
        ad = self.doktor.ad.replace("Dr.", "").strip()
        parcalar = [p for p in ad.split() if p]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        if parcalar:
            return parcalar[0][:2].upper()
        return "DR"

    def _kur_ui(self):
        # BG/border app-level QSS (QFrame#doktorKart) tarafından yönetilir.
        l = QVBoxLayout(self)
        l.setContentsMargins(22, 22, 22, 20)
        l.setSpacing(12)

        ust = QHBoxLayout()
        ust.setSpacing(12)

        # Tema-tutarlı doktor avatarı (foto varsa pixmap, yoksa gradient+initials)
        avatar = DoktorAvatar(
            self._initials(),
            foto_path=getattr(self.doktor, "foto", None),
            size=56,
            show_status=True,  # aktif doktor göstergesi (yeşil nokta)
        )

        bilgi = QVBoxLayout()
        bilgi.setSpacing(6)

        ad_lbl = QLabel(self.doktor.ad)
        # Renk → app QSS (default QLabel color token'dan); sadece font
        ad_lbl.setStyleSheet(
            "font-size: 15px; font-weight: 800; background: transparent;"
        )
        ad_lbl.setWordWrap(True)

        uz_row = QHBoxLayout()
        uz_row.setContentsMargins(0, 0, 0, 0)
        uz_row.setSpacing(0)
        uz_lbl = QLabel(self.doktor.uzmanlik)
        # Tema-duyarlı badge stili app QSS'ten gelir
        uz_lbl.setObjectName("specialtyBadge")
        uz_lbl.setSizePolicy(QSizePolicy.Policy.Maximum,
                             QSizePolicy.Policy.Fixed)
        uz_row.addWidget(uz_lbl)
        uz_row.addStretch()

        bilgi.addWidget(ad_lbl)
        bilgi.addLayout(uz_row)

        # Favori yıldız butonu (sağ üst köşe)
        self.fav_btn = QPushButton()
        self.fav_btn.setFixedSize(36, 36)
        self.fav_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fav_btn.clicked.connect(self._fav_click)
        self._fav_render()

        # Favori butonu üst satıra dikey olarak tepeye yasla
        fav_kap = QVBoxLayout()
        fav_kap.setContentsMargins(0, 0, 0, 0)
        fav_kap.addWidget(self.fav_btn)
        fav_kap.addStretch()

        ust.addWidget(avatar)
        ust.addLayout(bilgi, 1)
        ust.addLayout(fav_kap)

        durum = QHBoxLayout()
        durum.setSpacing(5)
        d_nokta = QLabel("●")
        d_nokta.setStyleSheet(
            "color: #10B981; font-size: 11px; background: transparent;"
        )
        d_text = QLabel("Randevuya Açık")
        d_text.setStyleSheet(
            "color: #059669; font-size: 11px; font-weight: 700;"
            " background: transparent;"
        )
        durum.addWidget(d_nokta)
        durum.addWidget(d_text)
        durum.addStretch()
        den = QLabel(f"⏱  {self.deneyim}")
        den.setObjectName("cardSubtitle")
        # Renk app QSS'ten (QLabel#cardSubtitle) — tema-duyarlı muted
        den.setStyleSheet(
            "font-size: 11px; font-weight: 600; background: transparent;"
        )
        durum.addWidget(den)

        aciklama = QLabel(
            f"{self.doktor.uzmanlik} alanında uzman kadromuzdan "
            f"kapsamlı muayene hizmeti alın."
        )
        aciklama.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        aciklama.setWordWrap(True)

        btn = QPushButton("Randevu Al  →")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(40)
        btn.clicked.connect(lambda: self.secildi.emit(self.doktor))

        l.addLayout(ust)
        l.addLayout(durum)
        l.addWidget(aciklama)
        l.addStretch()
        l.addWidget(btn)

    # --- Favori butonu davranışı ---
    def _fav_click(self):
        self._favori_mi = not self._favori_mi
        self._fav_render()
        self.favori_degisti.emit(self.doktor, self._favori_mi)

    def _fav_render(self):
        from ui.styles import COLORS  # aktif tema palette'i (canlı)
        if self._favori_mi:
            # Aktif (★) — altın sarısı, her iki temada da aynı (seçili göstergesi)
            self.fav_btn.setText("★")
            self.fav_btn.setToolTip("Favorilerden çıkar")
            self.fav_btn.setStyleSheet("""
                QPushButton {
                    background: #FEF3C7;
                    color: #D97706;
                    border: 1.5px solid #F59E0B;
                    border-radius: 18px;
                    font-size: 18px;
                    font-weight: 800;
                    padding: 0;
                }
                QPushButton:hover  { background: #FDE68A; }
                QPushButton:pressed{ background: #FBBF24; }
            """)
        else:
            # İnaktif (☆) — tema-duyarlı: karttaki surface + border tokenlerini kullan
            self.fav_btn.setText("☆")
            self.fav_btn.setToolTip("Favorilere ekle")
            self.fav_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {COLORS['surface_alt']};
                    color: {COLORS['text_light']};
                    border: 1.5px solid {COLORS['border']};
                    border-radius: 18px;
                    font-size: 19px;
                    font-weight: 800;
                    padding: 0;
                }}
                QPushButton:hover {{
                    background: #FEF3C7;
                    color: #D97706;
                    border: 1.5px solid #F59E0B;
                }}
            """)

    def favori_ayarla(self, yeni_durum):
        """Dışarıdan durumu set eder (sinyal emit etmeden)."""
        self._favori_mi = bool(yeni_durum)
        self._fav_render()


# ============================================================
# Empty state
# ============================================================
class EmptyState(QFrame):
    """İkon + başlık + alt metinli kesikli-kenar placeholder kartı."""

    def __init__(self, ikon, baslik, aciklama, parent=None):
        super().__init__(parent)
        self.setObjectName("emptyState")
        # BG/border app-level QSS (QFrame#emptyState) tarafından yönetilir.
        l = QVBoxLayout(self)
        l.setContentsMargins(30, 48, 30, 48)
        l.setSpacing(10)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ik_kap = QFrame()
        ik_kap.setFixedSize(64, 64)
        ik_kap.setStyleSheet("""
            background: #E8F5F4;
            border: none;
            border-radius: 18px;
        """)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ikon_lbl = QLabel(ikon)
        ikon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ikon_lbl.setStyleSheet(
            "color: #0A9396; font-size: 28px; background: transparent;"
        )
        ikl.addWidget(ikon_lbl)

        ik_sar = QHBoxLayout()
        ik_sar.addStretch()
        ik_sar.addWidget(ik_kap)
        ik_sar.addStretch()

        b_lbl = QLabel(baslik)
        b_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Renk → app QSS (default QLabel color)
        b_lbl.setStyleSheet(
            "font-size: 16px; font-weight: 800; background: transparent;"
        )

        a_lbl = QLabel(aciklama)
        a_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        a_lbl.setStyleSheet(
            "color: #64748B; font-size: 13px; background: transparent;"
        )
        a_lbl.setWordWrap(True)

        l.addLayout(ik_sar)
        l.addSpacing(4)
        l.addWidget(b_lbl)
        l.addWidget(a_lbl)


# ============================================================
# RandevuDialog — doktor profil modalı + randevu oluşturma
# ============================================================
# Tarih giriş alanı: dialog'un geri kalanı light tema'yı hardcode ettiği için
# QDateEdit'in de global QSS yerine sabit light görünüme oturması gerekir.
_RANDEVU_TARIH_QSS = """
QDateEdit {
    background: #FFFFFF;
    color: #0B1F2A;
    border: 1.5px solid #E1E8ED;
    border-radius: 10px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 600;
    selection-background-color: #0A9396;
    selection-color: white;
}
QDateEdit:focus { border: 1.5px solid #0A9396; }
QDateEdit::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border: none;
}
QDateEdit::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #0A9396;
    margin-right: 10px;
}
QCalendarWidget QWidget { background: #FFFFFF; color: #0B1F2A; }
QCalendarWidget QAbstractItemView:enabled {
    background: #FFFFFF;
    color: #0B1F2A;
    selection-background-color: #0A9396;
    selection-color: white;
}
QCalendarWidget QToolButton {
    background: transparent;
    color: #0B1F2A;
    font-weight: 600;
}
QCalendarWidget QToolButton:hover { background: #E8F5F4; }
QCalendarWidget QSpinBox { background: #FFFFFF; color: #0B1F2A; }
"""


class RandevuDialog(QDialog):
    """
    Doktor kartına tıklanınca açılan premium profil modalı.
    İki sütun: sol (doktor profili: biyografi + eğitim + çalışma saatleri
    + klinik + değerlendirme) / sağ (tarih + saat grid + özet).
    Alt footer: hasta referansı + Vazgeç + Randevuyu Onayla.
    Başarıda randevu_olusturuldu sinyali emit eder.
    """

    randevu_olusturuldu = Signal(object)  # (tarih, saat) tuple'ı

    # Placeholder değerler için deterministik havuzlar
    OKULLAR = [
        "Hacettepe Üniversitesi Tıp Fakültesi",
        "İstanbul Üniversitesi Cerrahpaşa Tıp Fakültesi",
        "Ankara Üniversitesi Tıp Fakültesi",
        "Ege Üniversitesi Tıp Fakültesi",
        "Marmara Üniversitesi Tıp Fakültesi",
        "Dokuz Eylül Üniversitesi Tıp Fakültesi",
        "Gazi Üniversitesi Tıp Fakültesi",
    ]
    # Spesifik doktor-okul eşleşmeleri (kullanici_adi → üniversite)
    OKUL_OVERRIDE = {
        "denca.diktas":   "Acıbadem Üniversitesi Tıp Fakültesi",
        "beytullah.ozen": "Hakkari Üniversitesi Tıp Fakültesi",
    }
    KLINIKLER = [
        "Merkez Poliklinik  •  3. Kat  •  Oda 302",
        "A Blok  •  2. Kat  •  Oda 215",
        "Merkez Poliklinik  •  4. Kat  •  Oda 408",
        "B Blok  •  1. Kat  •  Oda 118",
        "Yeni Bina  •  3. Kat  •  Oda 305",
    ]
    PUANLAR = ["4.9 ⭐", "4.8 ⭐", "4.7 ⭐", "4.9 ⭐", "4.8 ⭐"]
    YORUMLAR = [128, 214, 92, 307, 165, 248]

    def __init__(self, sistem, hasta, doktor, parent=None):
        super().__init__(parent)
        self.sistem = sistem
        self.hasta = hasta
        self.doktor = doktor
        self.secili_saat = None
        self.saat_butonlari = []

        self.setWindowTitle(f"Doktor Profili — {doktor.ad}")
        self.setModal(True)
        # Daha yatay + ferah düzen — sağ kolon (randevu) sıkışmasın
        self.setMinimumSize(1100, 680)
        self.resize(1240, 760)
        self.setStyleSheet("QDialog { background: #FFFFFF; }")
        self._kur()
        self._saatleri_yukle()

    # ---------- Yardımcı / placeholder ----------
    def _initials(self):
        ad = self.doktor.ad.replace("Dr.", "").strip()
        parcalar = [p for p in ad.split() if p]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        return parcalar[0][:2].upper() if parcalar else "DR"

    def _did(self):
        return self.doktor.doktor_id or 0

    def _deneyim(self):
        yillar = [8, 10, 12, 14, 15, 18, 20, 9, 11, 13, 16, 22]
        return f"{yillar[self._did() % len(yillar)]}+ yıl"

    def _egitim(self):
        # Spesifik doktorlar için sabit eşleşme varsa onu döndür
        kul = getattr(self.doktor, "kullanici_adi", None)
        if kul and kul in self.OKUL_OVERRIDE:
            return self.OKUL_OVERRIDE[kul]
        return self.OKULLAR[self._did() % len(self.OKULLAR)]

    def _klinik(self):
        return self.KLINIKLER[self._did() % len(self.KLINIKLER)]

    def _puan(self):
        pu = self.PUANLAR[self._did() % len(self.PUANLAR)]
        yo = self.YORUMLAR[self._did() % len(self.YORUMLAR)]
        return f"{pu}  ({yo} değerlendirme)"

    def _calisma_saat(self):
        saatler = (self.doktor.saat_listesi()
                   if hasattr(self.doktor, "saat_listesi") else [])
        if saatler:
            return f"Hafta içi  •  {saatler[0]} — {saatler[-1]}"
        return "Hafta içi  •  09:00 — 16:30"

    def _bio(self):
        return (
            f"{self.doktor.uzmanlik} alanında uzmanlaşmış, çok sayıda "
            f"bilimsel kongreye katılmış ve yayınları bulunan deneyimli "
            f"bir hekim. Hasta odaklı yaklaşımı, güncel tanı yöntemleri "
            f"ve modern tedavi protokolleriyle kapsamlı sağlık hizmeti "
            f"sunmaktadır."
        )

    # ---------- UI kurulum ----------
    def _kur(self):
        # TIME_SLOT stillerini geç import et (circular önler)
        from ui.styles import (
            TIME_SLOT_FREE, TIME_SLOT_SELECTED, TIME_SLOT_TAKEN,
        )
        self._TIME_SLOT_FREE = TIME_SLOT_FREE
        self._TIME_SLOT_SELECTED = TIME_SLOT_SELECTED
        self._TIME_SLOT_TAKEN = TIME_SLOT_TAKEN

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._header())
        root.addWidget(self._body(), 1)
        root.addWidget(self._footer())

    # Header (gradient) ---------------------------------------
    def _header(self):
        header = QFrame()
        header.setObjectName("dlgHeader")
        header.setFixedHeight(172)
        header.setStyleSheet("""
            QFrame#dlgHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.55 #088185, stop:1 #005F73);
            }
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(30, 26, 22, 26)
        hl.setSpacing(20)

        # Büyük doktor avatarı (100px) — foto varsa pixmap, yoksa fallback
        avatar = DoktorAvatar(
            self._initials(),
            foto_path=getattr(self.doktor, "foto", None),
            size=100,
            show_status=True,
        )
        # Modal header'da subtle yarı-saydam çerçeve (gradient üstünde hafif halo)
        # QLabel wrap + graphics drop shadow alternatifi yerine
        # ek bir container kullanmayalım — render zaten temiz.

        bilgi = QVBoxLayout()
        bilgi.setSpacing(6)

        rozet = QLabel("DOKTOR PROFİLİ")
        rozet.setStyleSheet("""
            color: white;
            background: rgba(255,255,255,0.22);
            padding: 4px 10px;
            border-radius: 10px;
            font-size: 10px;
            font-weight: 800;
            letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()

        ad = QLabel(self.doktor.ad)
        ad.setStyleSheet(
            "color: white; font-size: 23px; font-weight: 800;"
            " background: transparent;"
        )

        # Alt satır: uzmanlık badge + deneyim + puan
        meta = QHBoxLayout()
        meta.setSpacing(8)
        uz_badge = QLabel(self.doktor.uzmanlik)
        uz_badge.setStyleSheet("""
            color: white; background: rgba(255,255,255,0.26);
            padding: 3px 10px; border-radius: 10px;
            font-size: 11px; font-weight: 800;
        """)
        uz_badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                               QSizePolicy.Policy.Fixed)
        dev_badge = QLabel(f"⏱  {self._deneyim()} deneyim")
        dev_badge.setStyleSheet("""
            color: white; background: rgba(255,255,255,0.16);
            padding: 3px 10px; border-radius: 10px;
            font-size: 11px; font-weight: 700;
        """)
        dev_badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                                QSizePolicy.Policy.Fixed)
        meta.addWidget(uz_badge)
        meta.addWidget(dev_badge)
        meta.addStretch()

        bilgi.addLayout(rsar)
        bilgi.addSpacing(2)
        bilgi.addWidget(ad)
        bilgi.addLayout(meta)

        # Sağ üst: kapat
        kapat = QPushButton("×")
        kapat.setCursor(Qt.CursorShape.PointingHandCursor)
        kapat.setFixedSize(32, 32)
        kapat.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.16);
                color: white;
                border: none;
                border-radius: 16px;
                font-size: 18px;
                font-weight: 800;
                padding: 0;
            }
            QPushButton:hover { background: rgba(255,255,255,0.32); }
        """)
        kapat.clicked.connect(self.reject)

        kapat_sar = QVBoxLayout()
        kapat_sar.addWidget(kapat)
        kapat_sar.addStretch()

        hl.addWidget(avatar)
        hl.addLayout(bilgi, 1)
        hl.addLayout(kapat_sar)
        return header

    # Body (iki sütun + scroll) -------------------------------
    def _body(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: #F5F9F9; }")

        content = QWidget()
        content.setObjectName("dlgBody")
        content.setStyleSheet("QWidget#dlgBody { background: #F5F9F9; }")
        cl = QHBoxLayout(content)
        cl.setContentsMargins(28, 24, 28, 24)
        cl.setSpacing(24)

        # Sol 35% (profil bilgileri) + sağ 65% (randevu akışı)
        cl.addWidget(self._sol_sutun(), 35)
        cl.addWidget(self._sag_sutun(), 65)

        scroll.setWidget(content)
        return scroll

    # SOL SÜTUN — Profil ---------------------------------------
    def _sol_sutun(self):
        frame = QWidget()
        frame.setStyleSheet("background: transparent;")
        l = QVBoxLayout(frame)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        # About card
        about = QFrame()
        about.setObjectName("softCard")
        al = QVBoxLayout(about)
        al.setContentsMargins(20, 18, 20, 18)
        al.setSpacing(8)

        rozet = QLabel("HAKKINDA")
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
        al.addLayout(rsar)
        al.addSpacing(2)

        bio = QLabel(self._bio())
        bio.setStyleSheet(
            "color: #475569; font-size: 12px; background: transparent;"
        )
        bio.setWordWrap(True)
        al.addWidget(bio)
        l.addWidget(about)

        # Info blokları
        l.addWidget(self._info_block("🎓", "EĞİTİM", self._egitim()))
        l.addWidget(self._info_block("🕐", "ÇALIŞMA SAATLERİ",
                                     self._calisma_saat()))
        l.addWidget(self._info_block("🏥", "KLİNİK", self._klinik()))
        l.addWidget(self._info_block("⭐", "DEĞERLENDİRME", self._puan()))
        l.addStretch()
        return frame

    def _info_block(self, ikon, etiket, deger):
        f = QFrame()
        f.setObjectName("softCard")
        f.setStyleSheet("""
            QFrame#softCard {
                background: #FFFFFF;
                border: 1px solid #EEF3F4;
                border-radius: 14px;
            }
        """)
        l = QHBoxLayout(f)
        l.setContentsMargins(16, 12, 16, 12)
        l.setSpacing(12)

        ik_kap = QFrame()
        ik_kap.setFixedSize(38, 38)
        ik_kap.setStyleSheet("""
            background: #E8F5F4;
            border: none;
            border-radius: 11px;
        """)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ik = QLabel(ikon)
        ik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ik.setStyleSheet(
            "color: #0A9396; font-size: 16px; background: transparent;"
        )
        ikl.addWidget(ik)

        v = QVBoxLayout()
        v.setSpacing(2)
        et = QLabel(etiket)
        et.setStyleSheet(
            "color: #94A3B8; font-size: 10px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.5px;"
        )
        de = QLabel(deger)
        de.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        de.setWordWrap(True)
        v.addWidget(et)
        v.addWidget(de)

        l.addWidget(ik_kap)
        l.addLayout(v, 1)
        return f

    # SAĞ SÜTUN — Randevu -------------------------------------
    def _sag_sutun(self):
        frame = QWidget()
        frame.setStyleSheet("background: transparent;")
        l = QVBoxLayout(frame)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        rozet = QLabel("RANDEVU OLUŞTUR")
        rozet.setStyleSheet("""
            color: #005F73; background: rgba(10,147,150,0.14);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()
        l.addLayout(rsar)

        # Tarih
        tarih_row = QHBoxLayout()
        t_lbl = QLabel("📅  TARİH")
        t_lbl.setStyleSheet(
            "color: #005F73; font-size: 11px; font-weight: 800;"
            " letter-spacing: 0.5px; background: transparent;"
        )
        self.tarih = QDateEdit()
        self.tarih.setCalendarPopup(True)
        self.tarih.setDate(QDate.currentDate())
        self.tarih.setMinimumDate(QDate.currentDate())
        self.tarih.setDisplayFormat("dd.MM.yyyy")
        self.tarih.setFixedHeight(42)
        self.tarih.setStyleSheet(_RANDEVU_TARIH_QSS)
        self.tarih.dateChanged.connect(self._saatleri_yukle)
        tarih_row.addWidget(t_lbl)
        tarih_row.addSpacing(10)
        tarih_row.addWidget(self.tarih, 1)
        l.addLayout(tarih_row)

        # Saatler
        saat_lbl = QLabel("🕐  UYGUN SAATLER")
        saat_lbl.setStyleSheet(
            "color: #005F73; font-size: 11px; font-weight: 800;"
            " letter-spacing: 0.5px; background: transparent;"
        )

        self.saat_host = QFrame()
        self.saat_host.setObjectName("saatHost")
        self.saat_host.setStyleSheet("""
            QFrame#saatHost {
                background: white;
                border: 1px solid #EEF3F4;
                border-radius: 14px;
            }
        """)
        shl = QVBoxLayout(self.saat_host)
        shl.setContentsMargins(16, 16, 16, 16)
        self.saat_grid = QGridLayout()
        self.saat_grid.setSpacing(10)
        # 6 kolon uniform — butonlar eşit boyutta dizilir, sıkışmaz
        for _c in range(6):
            self.saat_grid.setColumnStretch(_c, 1)
        shl.addLayout(self.saat_grid)

        l.addWidget(saat_lbl)
        l.addWidget(self.saat_host)

        # Özet
        self.ozet_lbl = QLabel("ℹ  Lütfen tarih ve uygun bir saat seçin.")
        self.ozet_lbl.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )
        self.ozet_lbl.setWordWrap(True)
        l.addWidget(self.ozet_lbl)

        l.addStretch()
        return frame

    # Footer (buton bar) --------------------------------------
    def _footer(self):
        f = QFrame()
        f.setObjectName("dlgFooter")
        f.setFixedHeight(86)
        f.setStyleSheet("""
            QFrame#dlgFooter {
                background: #FAFCFC;
                border-top: 1px solid #EEF3F4;
            }
        """)
        fl = QHBoxLayout(f)
        fl.setContentsMargins(26, 20, 26, 20)
        fl.setSpacing(12)

        # Sol: hasta referansı
        hasta_kap = QFrame()
        hasta_kap.setStyleSheet("""
            background: #E8F5F4;
            border: none;
            border-radius: 10px;
        """)
        hl = QHBoxLayout(hasta_kap)
        hl.setContentsMargins(12, 6, 14, 6)
        hl.setSpacing(8)
        h_ik = QLabel("👤")
        h_ik.setStyleSheet(
            "color: #0A9396; font-size: 14px; background: transparent;"
        )
        h_lbl = QLabel(f"Hasta: {self.hasta.ad}")
        h_lbl.setStyleSheet(
            "color: #005F73; font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        hl.addWidget(h_ik)
        hl.addWidget(h_lbl)
        fl.addWidget(hasta_kap)
        fl.addStretch()

        self.iptal_btn = QPushButton("Vazgeç")
        self.iptal_btn.setObjectName("secondary")
        self.iptal_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.iptal_btn.setFixedHeight(46)
        self.iptal_btn.setMinimumWidth(130)
        self.iptal_btn.clicked.connect(self.reject)

        self.onay_btn = QPushButton("Randevuyu Onayla  →")
        self.onay_btn.setObjectName("primaryLg")
        self.onay_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.onay_btn.setFixedHeight(46)
        self.onay_btn.setMinimumWidth(220)
        self.onay_btn.setEnabled(False)
        self.onay_btn.clicked.connect(self._olustur)

        fl.addWidget(self.iptal_btn)
        fl.addSpacing(6)
        fl.addWidget(self.onay_btn)
        return f

    # ---------- Veri & davranış ----------
    def _saatleri_yukle(self):
        while self.saat_grid.count():
            it = self.saat_grid.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()
        self.saat_butonlari = []
        self.secili_saat = None
        self.onay_btn.setEnabled(False)
        self.ozet_lbl.setText("ℹ  Lütfen tarih ve uygun bir saat seçin.")

        tarih = self.tarih.date().toString("yyyy-MM-dd")
        uygunluklar = self.sistem.uygun_saatler(
            self.doktor.doktor_id, tarih)

        cols = 6  # 6 kolon — geniş pencerede 3 satır, uniform grid
        for i, (saat, uygun) in enumerate(uygunluklar):
            btn = QPushButton(saat)
            btn.setFixedHeight(44)
            btn.setMinimumWidth(88)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if uygun:
                btn.setStyleSheet(self._TIME_SLOT_FREE)
                btn.clicked.connect(
                    lambda _, s=saat, b=btn: self._saat_sec(s, b)
                )
            else:
                btn.setStyleSheet(self._TIME_SLOT_TAKEN)
                btn.setEnabled(False)
            self.saat_grid.addWidget(btn, i // cols, i % cols)
            self.saat_butonlari.append((btn, saat, uygun))

        if not uygunluklar:
            bos = QLabel("Bu tarih için uygun saat bulunamadı.")
            bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bos.setStyleSheet(
                "color: #64748B; font-size: 12px; padding: 20px;"
            )
            self.saat_grid.addWidget(bos, 0, 0, 1, cols)

    def _saat_sec(self, saat, secilen):
        self.secili_saat = saat
        for b, s, u in self.saat_butonlari:
            if u:
                b.setStyleSheet(self._TIME_SLOT_FREE)
        secilen.setStyleSheet(self._TIME_SLOT_SELECTED)
        tarih_fmt = self.tarih.date().toString("dd MMMM yyyy")
        self.ozet_lbl.setText(
            f"✓  {tarih_fmt}  •  {saat}  —  {self.doktor.ad}"
        )
        self.onay_btn.setEnabled(True)

    def _olustur(self):
        if not self.secili_saat:
            return
        # Loading göster, işi bir sonraki tick'e ertele
        if not hasattr(self, "_dlg_loading"):
            self._dlg_loading = LoadingOverlay(self)
        self._dlg_loading.goster("Randevu oluşturuluyor...")
        self.onay_btn.setEnabled(False)
        self.iptal_btn.setEnabled(False)
        QTimer.singleShot(300, self._olustur_devam)

    def _olustur_devam(self):
        tarih = self.tarih.date().toString("yyyy-MM-dd")
        try:
            self.sistem.randevu_olustur(
                self.hasta.hasta_id,
                self.doktor.doktor_id,
                tarih,
                self.secili_saat,
            )
            self._dlg_loading.success("✓ Randevu oluşturuldu", sure=700)
            # Overlay kapandıktan sonra dialog'u kapat
            QTimer.singleShot(820, self._olustur_tamamla)
        except ValueError as e:
            self._dlg_loading.kapat()
            self.onay_btn.setEnabled(True)
            self.iptal_btn.setEnabled(True)
            QMessageBox.warning(self, "Uyarı", str(e))

    def _olustur_tamamla(self):
        tarih = self.tarih.date().toString("yyyy-MM-dd")
        self.randevu_olusturuldu.emit((tarih, self.secili_saat))
        self.accept()


# ============================================================
# RandevuTasiDialog — Admin: mevcut randevuyu yeni tarih/saate taşır
# ============================================================
class RandevuTasiDialog(QDialog):
    """
    Admin paneli için reschedule modal'ı.
    Gradient header (doktor + hasta + mevcut tarih/saat) +
    yeni tarih picker + saat grid + özet + taşı/vazgeç butonları.
    Başarılı taşımadan sonra 'tasindi' sinyali emit eder.
    """

    tasindi = Signal()

    def __init__(self, sistem, rid, tarih, saat,
                 doktor_ad, doktor_uz, hasta_ad, parent=None):
        super().__init__(parent)
        self.sistem = sistem
        self.rid = rid
        self.mevcut_tarih = tarih
        self.mevcut_saat = saat
        self.doktor_ad = doktor_ad
        self.doktor_uz = doktor_uz
        self.hasta_ad = hasta_ad

        # Doktor ID'yi randevudan çek
        row = self.sistem.db.getir_tek(
            "randevular", "randevu_id=?", [rid])
        self.doktor_id = row[3] if row else None

        self.secili_saat = None
        self.saat_butonlari = []

        self.setWindowTitle(f"Randevuyu Düzenle — #{rid}")
        self.setModal(True)
        self.setMinimumSize(580, 520)
        self._kur()
        self._saatleri_yukle()

    def _kur(self):
        from ui.styles import (
            TIME_SLOT_FREE, TIME_SLOT_SELECTED, TIME_SLOT_TAKEN,
        )
        self._TIME_SLOT_FREE = TIME_SLOT_FREE
        self._TIME_SLOT_SELECTED = TIME_SLOT_SELECTED
        self._TIME_SLOT_TAKEN = TIME_SLOT_TAKEN

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Header ----
        header = QFrame()
        header.setObjectName("tasiHeader")
        header.setFixedHeight(130)
        header.setStyleSheet("""
            QFrame#tasiHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.6 #088185, stop:1 #005F73);
            }
        """)
        hl = QVBoxLayout(header)
        hl.setContentsMargins(28, 22, 28, 22)
        hl.setSpacing(6)

        rozet = QLabel("🔄  RANDEVUYU DÜZENLE")
        rozet.setStyleSheet("""
            color: white; background: rgba(255,255,255,0.22);
            padding: 4px 10px; border-radius: 10px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.5px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()

        baslik = QLabel(f"{self.doktor_ad}  —  {self.hasta_ad}")
        baslik.setStyleSheet(
            "color: white; font-size: 18px; font-weight: 800;"
            " background: transparent;"
        )
        try:
            mevcut_fmt = "{:s} {:s}".format(
                self.mevcut_tarih, self.mevcut_saat)
        except Exception:
            mevcut_fmt = f"{self.mevcut_tarih} {self.mevcut_saat}"
        alt = QLabel(
            f"{self.doktor_uz}  •  Mevcut tarih: {mevcut_fmt}"
        )
        alt.setStyleSheet(
            "color: rgba(255,255,255,0.88); font-size: 12px;"
            " background: transparent;"
        )

        hl.addLayout(rsar)
        hl.addSpacing(4)
        hl.addWidget(baslik)
        hl.addWidget(alt)
        root.addWidget(header)

        # ---- Content ----
        content = QFrame()
        content.setObjectName("tasiContent")
        content.setStyleSheet(
            "QFrame#tasiContent { background: #F5F9F9; }"
        )
        cl = QVBoxLayout(content)
        cl.setContentsMargins(28, 22, 28, 22)
        cl.setSpacing(16)

        # Date
        trow = QHBoxLayout()
        tlbl = QLabel("📅  YENİ TARİH")
        tlbl.setStyleSheet(
            "color: #005F73; font-size: 11px; font-weight: 800;"
            " letter-spacing: 0.5px; background: transparent;"
        )
        self.tarih = QDateEdit()
        self.tarih.setCalendarPopup(True)
        try:
            y, m, d = self.mevcut_tarih.split("-")
            qd = QDate(int(y), int(m), int(d))
            if qd >= QDate.currentDate():
                self.tarih.setDate(qd)
            else:
                self.tarih.setDate(QDate.currentDate())
        except (ValueError, AttributeError):
            self.tarih.setDate(QDate.currentDate())
        self.tarih.setMinimumDate(QDate.currentDate())
        self.tarih.setDisplayFormat("dd.MM.yyyy")
        self.tarih.setFixedHeight(42)
        self.tarih.setMinimumWidth(220)
        self.tarih.setStyleSheet(_RANDEVU_TARIH_QSS)
        self.tarih.dateChanged.connect(self._saatleri_yukle)
        trow.addWidget(tlbl)
        trow.addSpacing(10)
        trow.addWidget(self.tarih, 1)

        # Slot label
        slbl = QLabel("🕐  YENİ SAAT")
        slbl.setStyleSheet(
            "color: #005F73; font-size: 11px; font-weight: 800;"
            " letter-spacing: 0.5px; background: transparent;"
        )

        # Slot host
        self.saat_host = QFrame()
        self.saat_host.setObjectName("tasiSaatHost")
        self.saat_host.setStyleSheet("""
            QFrame#tasiSaatHost {
                background: white;
                border: 1px solid #EEF3F4;
                border-radius: 14px;
            }
        """)
        shl = QVBoxLayout(self.saat_host)
        shl.setContentsMargins(14, 14, 14, 14)
        self.saat_grid = QGridLayout()
        self.saat_grid.setSpacing(8)
        shl.addLayout(self.saat_grid)

        # Özet
        self.ozet_lbl = QLabel("ℹ  Yeni bir saat seçin.")
        self.ozet_lbl.setStyleSheet(
            "color: #64748B; font-size: 12px; background: transparent;"
        )

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.iptal_btn = QPushButton("Vazgeç")
        self.iptal_btn.setObjectName("secondary")
        self.iptal_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.iptal_btn.setFixedHeight(44)
        self.iptal_btn.setMinimumWidth(120)
        self.iptal_btn.clicked.connect(self.reject)

        self.onay_btn = QPushButton("Taşı  →")
        self.onay_btn.setObjectName("primaryLg")
        self.onay_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.onay_btn.setFixedHeight(44)
        self.onay_btn.setMinimumWidth(180)
        self.onay_btn.setEnabled(False)
        self.onay_btn.clicked.connect(self._tasi)

        btn_row.addWidget(self.iptal_btn)
        btn_row.addSpacing(10)
        btn_row.addWidget(self.onay_btn)

        cl.addLayout(trow)
        cl.addWidget(slbl)
        cl.addWidget(self.saat_host)
        cl.addWidget(self.ozet_lbl)
        cl.addStretch()
        cl.addLayout(btn_row)
        root.addWidget(content, 1)

    def _saatleri_yukle(self):
        while self.saat_grid.count():
            it = self.saat_grid.takeAt(0)
            if it is not None:
                w = it.widget()
                if w is not None:
                    w.deleteLater()
        self.saat_butonlari = []
        self.secili_saat = None
        self.onay_btn.setEnabled(False)
        self.ozet_lbl.setText("ℹ  Yeni bir saat seçin.")

        if not self.doktor_id:
            return

        tarih = self.tarih.date().toString("yyyy-MM-dd")
        uygunluklar = self.sistem.uygun_saatler_duzenleme(
            self.doktor_id, tarih, self.rid)

        cols = 7
        for i, (saat, uygun) in enumerate(uygunluklar):
            btn = QPushButton(saat)
            btn.setFixedHeight(40)
            btn.setMinimumWidth(52)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if uygun:
                btn.setStyleSheet(self._TIME_SLOT_FREE)
                btn.clicked.connect(
                    lambda _, s=saat, b=btn: self._saat_sec(s, b))
            else:
                btn.setStyleSheet(self._TIME_SLOT_TAKEN)
                btn.setEnabled(False)
            self.saat_grid.addWidget(btn, i // cols, i % cols)
            self.saat_butonlari.append((btn, saat, uygun))

        if not uygunluklar:
            bos = QLabel("Bu tarih için uygun saat yok.")
            bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bos.setStyleSheet("color: #64748B; padding: 18px;")
            self.saat_grid.addWidget(bos, 0, 0, 1, cols)

    def _saat_sec(self, saat, secilen):
        self.secili_saat = saat
        for b, s, u in self.saat_butonlari:
            if u:
                b.setStyleSheet(self._TIME_SLOT_FREE)
        secilen.setStyleSheet(self._TIME_SLOT_SELECTED)
        tarih_fmt = self.tarih.date().toString("dd.MM.yyyy")
        self.ozet_lbl.setText(
            f"✓  Yeni: {tarih_fmt}  •  {saat}"
        )
        self.onay_btn.setEnabled(True)

    def _tasi(self):
        if not self.secili_saat:
            return
        tarih = self.tarih.date().toString("yyyy-MM-dd")
        try:
            self.sistem.randevu_tasi(
                self.rid, tarih, self.secili_saat)
            self.tasindi.emit()
            self.accept()
        except ValueError as e:
            QMessageBox.warning(self, "Uyarı", str(e))


# ============================================================
# HastaProfilDialog — hasta profil modalı (premium QDialog)
# ============================================================
class HastaProfilDialog(QDialog):
    """
    Hasta "Profili Görüntüle" modalı.
    - Header (gradient): avatar + ad + #id + aktif badge + kapat
    - Body (scroll): 4 stat mini + Kişisel + Hesap + Sağlık Özeti kartları
    - Footer: info + Düzenle/Şifre (disabled placeholder) + Kapat CTA
    Veriler sistem.db'den gerçek sorgularla çekilir.
    """

    def __init__(self, sistem, hasta, parent=None):
        super().__init__(parent)
        self.sistem = sistem
        self.hasta = hasta
        self.setWindowTitle(f"Hasta Profili — {hasta.ad}")
        self.setModal(True)
        self.setMinimumSize(780, 640)
        self.resize(840, 720)

        self._veriyi_yukle()
        self._kur()

    # ----------- Veri -----------
    def _veriyi_yukle(self):
        hid = self.hasta.hasta_id
        db = self.sistem.db

        self.toplam = db.sorgu(
            "SELECT COUNT(*) FROM randevular WHERE hasta_id=?", [hid])[0][0]
        self.aktif = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='aktif'", [hid])[0][0]
        self.iptal = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='iptal'", [hid])[0][0]
        self.gecti = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='gecti'", [hid])[0][0]

        simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.yaklasan = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum IN ('aktif','beklemede') "
            "AND (tarih || ' ' || saat) >= ?",
            [hid, simdi])[0][0]

        # Son randevu
        son = db.sorgu(
            "SELECT tarih FROM randevular WHERE hasta_id=? "
            "ORDER BY randevu_id DESC LIMIT 1", [hid])
        self.son_tarih = son[0][0] if son else None

        # En sık doktor
        en_sik_d = db.sorgu(
            "SELECT d.ad, d.uzmanlik, COUNT(*) AS n "
            "FROM randevular r "
            "JOIN doktorlar d ON r.doktor_id = d.doktor_id "
            "WHERE r.hasta_id=? "
            "GROUP BY d.doktor_id "
            "ORDER BY n DESC LIMIT 1", [hid])
        self.en_sik_doktor = en_sik_d[0] if en_sik_d else None

        # Favori branş (en çok randevu alınan uzmanlık)
        en_sik_b = db.sorgu(
            "SELECT d.uzmanlik, COUNT(*) AS n "
            "FROM randevular r "
            "JOIN doktorlar d ON r.doktor_id = d.doktor_id "
            "WHERE r.hasta_id=? "
            "GROUP BY d.uzmanlik "
            "ORDER BY n DESC LIMIT 1", [hid])
        self.favori_brans = en_sik_b[0] if en_sik_b else None

        # Yaklaşan en yakın randevu detayı
        sonraki = db.sorgu(
            "SELECT r.tarih, r.saat, d.ad, d.uzmanlik "
            "FROM randevular r "
            "JOIN doktorlar d ON r.doktor_id = d.doktor_id "
            "WHERE r.hasta_id=? AND r.durum IN ('aktif','beklemede') "
            "AND (r.tarih || ' ' || r.saat) >= ? "
            "ORDER BY r.tarih ASC, r.saat ASC LIMIT 1",
            [hid, simdi])
        self.sonraki_randevu = sonraki[0] if sonraki else None

    # ----------- UI kurulum -----------
    def _kur(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._header())
        root.addWidget(self._body(), 1)
        root.addWidget(self._footer())

    def _initials(self):
        parcalar = [
            p for p in (self.hasta.ad or "").strip().split() if p
        ]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        return parcalar[0][:2].upper() if parcalar else "HA"

    # ----------- Header -----------
    def _header(self):
        h = QFrame()
        h.setObjectName("profHeader")
        h.setFixedHeight(180)
        h.setStyleSheet("""
            QFrame#profHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.6 #088185, stop:1 #005F73);
            }
        """)
        l = QHBoxLayout(h)
        l.setContentsMargins(36, 28, 28, 28)
        l.setSpacing(22)

        # Avatar
        avatar = QLabel(self._initials())
        avatar.setFixedSize(92, 92)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("""
            background: rgba(255,255,255,0.22);
            color: white;
            font-size: 30px;
            font-weight: 800;
            border-radius: 46px;
        """)
        av_col = QVBoxLayout()
        av_col.setContentsMargins(0, 0, 0, 0)
        av_col.addWidget(avatar, alignment=Qt.AlignmentFlag.AlignTop)
        av_col.addStretch()

        # Bilgi sütunu
        bilgi = QVBoxLayout()
        bilgi.setSpacing(6)

        rozet = QLabel("👤  HASTA PROFİLİ")
        rozet.setStyleSheet("""
            color: white; background: rgba(255,255,255,0.22);
            padding: 5px 12px; border-radius: 12px;
            font-size: 10px; font-weight: 800; letter-spacing: 0.6px;
        """)
        rozet.setSizePolicy(QSizePolicy.Policy.Maximum,
                            QSizePolicy.Policy.Fixed)
        rsar = QHBoxLayout()
        rsar.addWidget(rozet)
        rsar.addStretch()

        ad_lbl = QLabel(self.hasta.ad)
        ad_lbl.setStyleSheet(
            "color: white; font-size: 28px; font-weight: 800;"
            " background: transparent;"
        )

        b_row = QHBoxLayout()
        b_row.setSpacing(8)
        no_badge = QLabel(f"#{self.hasta.hasta_id:05d}")
        no_badge.setStyleSheet("""
            color: white; background: rgba(255,255,255,0.28);
            padding: 4px 12px; border-radius: 10px;
            font-size: 12px; font-weight: 800;
        """)
        no_badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                               QSizePolicy.Policy.Fixed)
        aktif_badge = QLabel("● AKTİF KULLANICI")
        aktif_badge.setStyleSheet("""
            color: #065F46; background: #D1FAE5;
            padding: 4px 12px; border-radius: 10px;
            font-size: 11px; font-weight: 800; letter-spacing: 0.3px;
        """)
        aktif_badge.setSizePolicy(QSizePolicy.Policy.Maximum,
                                  QSizePolicy.Policy.Fixed)
        b_row.addWidget(no_badge)
        b_row.addWidget(aktif_badge)
        b_row.addStretch()

        alt = QLabel(
            "Sağlık Grubu üyesi  •  Hesabınız aktif ve güvende"
        )
        alt.setStyleSheet(
            "color: rgba(255,255,255,0.85); font-size: 12px;"
            " background: transparent;"
        )

        bilgi.addLayout(rsar)
        bilgi.addSpacing(2)
        bilgi.addWidget(ad_lbl)
        bilgi.addLayout(b_row)
        bilgi.addSpacing(2)
        bilgi.addWidget(alt)
        bilgi.addStretch()

        # Kapat ×
        kapat = QPushButton("×")
        kapat.setCursor(Qt.CursorShape.PointingHandCursor)
        kapat.setFixedSize(36, 36)
        kapat.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.16);
                color: white; border: none; border-radius: 18px;
                font-size: 20px; font-weight: 800; padding: 0;
            }
            QPushButton:hover { background: rgba(255,255,255,0.32); }
        """)
        kapat.clicked.connect(self.reject)
        kapat_col = QVBoxLayout()
        kapat_col.addWidget(kapat)
        kapat_col.addStretch()

        l.addLayout(av_col)
        l.addLayout(bilgi, 1)
        l.addLayout(kapat_col)
        return h

    # ----------- Body (scroll) -----------
    def _body(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: #F5F9F9; }")

        content = QWidget()
        content.setObjectName("profBody")
        content.setStyleSheet(
            "QWidget#profBody { background: #F5F9F9; }"
        )
        cl = QVBoxLayout(content)
        cl.setContentsMargins(30, 24, 30, 24)
        cl.setSpacing(18)

        # 4 mini stat kartı
        cl.addLayout(self._stat_satiri())

        # Kişisel + Hesap (2 kolon)
        ust = QHBoxLayout()
        ust.setSpacing(16)
        ust.addWidget(self._kisisel_bilgiler_karti(), 1)
        ust.addWidget(self._hesap_bilgileri_karti(), 1)
        cl.addLayout(ust)

        # Sağlık özeti (full-width)
        cl.addWidget(self._saglik_ozeti_karti())

        cl.addStretch()

        scroll.setWidget(content)
        return scroll

    # ----------- Stat mini kartları -----------
    def _stat_satiri(self):
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(self._stat_mini("📊", self.toplam,
                                      "Toplam Randevu", "#0A9396"))
        row.addWidget(self._stat_mini("✓", self.aktif,
                                      "Aktif Randevu", "#10B981"))
        row.addWidget(self._stat_mini("✕", self.iptal,
                                      "İptal Edilen", "#EF4444"))
        row.addWidget(self._stat_mini("⏰", self.yaklasan,
                                      "Yaklaşan", "#F59E0B"))
        return row

    def _stat_mini(self, ikon, sayi, baslik, renk):
        f = QFrame()
        f.setObjectName("softCard")
        f.setMinimumHeight(94)
        l = QHBoxLayout(f)
        l.setContentsMargins(16, 12, 16, 12)
        l.setSpacing(12)

        ik_kap = QFrame()
        ik_kap.setFixedSize(44, 44)
        ik_kap.setStyleSheet(f"""
            QFrame {{
                background: {self._renk_soft(renk)};
                border: none; border-radius: 12px;
            }}
        """)
        ikl = QVBoxLayout(ik_kap)
        ikl.setContentsMargins(0, 0, 0, 0)
        ikon_lbl = QLabel(ikon)
        ikon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ikon_lbl.setStyleSheet(
            f"color: {renk}; font-size: 18px; font-weight: 800;"
            " background: transparent;"
        )
        ikl.addWidget(ikon_lbl)

        v = QVBoxLayout()
        v.setSpacing(1)
        s_lbl = QLabel(str(sayi))
        s_lbl.setObjectName("statDeger")
        s_lbl.setStyleSheet(
            "font-size: 22px; font-weight: 800; background: transparent;"
        )
        b_lbl = QLabel(baslik)
        b_lbl.setObjectName("cardSubtitle")
        b_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; background: transparent;"
        )
        v.addWidget(s_lbl)
        v.addWidget(b_lbl)

        l.addWidget(ik_kap)
        l.addLayout(v, 1)
        return f

    @staticmethod
    def _renk_soft(renk):
        paleti = {
            "#0A9396": "#E8F5F4",
            "#10B981": "#D1FAE5",
            "#EF4444": "#FEE2E2",
            "#F59E0B": "#FEF3C7",
            "#6366F1": "#EEF0FE",
        }
        return paleti.get(renk, "#F1F5F9")

    # ----------- Info kartları (ortak factory) -----------
    def _info_kart(self, rozet_metin, baslik, satirlar):
        card = QFrame()
        card.setObjectName("softCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(24, 20, 24, 20)
        l.setSpacing(12)

        rozet = QLabel(rozet_metin)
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
        l.addLayout(rsar)

        b_lbl = QLabel(baslik)
        b_lbl.setObjectName("cardTitle")
        b_lbl.setStyleSheet(
            "font-size: 15px; font-weight: 800; background: transparent;"
        )
        l.addWidget(b_lbl)
        l.addSpacing(2)

        for ikon, etiket, deger in satirlar:
            l.addLayout(self._bilgi_satiri(ikon, etiket, deger))

        l.addStretch()
        return card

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
        de = QLabel(str(deger))
        de.setObjectName("labelValue")
        de.setStyleSheet(
            "font-size: 12px; font-weight: 700;"
            " background: transparent;"
        )
        de.setWordWrap(True)
        v.addWidget(et)
        v.addWidget(de)

        r.addWidget(ik_kap)
        r.addLayout(v, 1)
        return r

    # ----------- Kartlar -----------
    def _kisisel_bilgiler_karti(self):
        from utils.helpers import tc_maskele
        satirlar = [
            ("👤", "AD SOYAD",   self.hasta.ad),
            ("🆔", "TC KİMLİK",  tc_maskele(self.hasta.tc)),
            ("📞", "TELEFON",    self.hasta.telefon or "—"),
            ("📧", "E-POSTA",    "Belirtilmemiş"),
            ("📅", "KAYIT TARİHİ", "Yeni üye"),
        ]
        return self._info_kart(
            "KİŞİSEL BİLGİLER",
            "İletişim ve Kimlik",
            satirlar,
        )

    def _hesap_bilgileri_karti(self):
        son_giris = datetime.now().strftime("%d.%m.%Y %H:%M")
        satirlar = [
            ("👤", "KULLANICI TİPİ", "Hasta"),
            ("🔢", "HASTA NO",       f"#{self.hasta.hasta_id:05d}"),
            ("⏱",  "SON GİRİŞ",      son_giris),
            ("📊", "TOPLAM RANDEVU", str(self.toplam)),
            ("🟢", "HESAP DURUMU",   "Aktif"),
        ]
        return self._info_kart(
            "HESAP BİLGİLERİ",
            "Hesap ve Aktivite",
            satirlar,
        )

    def _saglik_ozeti_karti(self):
        from utils.helpers import tarih_formatla
        satirlar = []

        # Son randevu
        if self.son_tarih:
            satirlar.append(
                ("📅", "SON RANDEVU",
                 tarih_formatla(self.son_tarih))
            )
        else:
            satirlar.append(
                ("📅", "SON RANDEVU", "Henüz randevu yok")
            )

        # Favori branş
        if self.favori_brans:
            uz, n = self.favori_brans
            satirlar.append(
                ("🎯", "FAVORİ BRANŞ", f"{uz}  ({n} randevu)")
            )
        else:
            satirlar.append(
                ("🎯", "FAVORİ BRANŞ", "Henüz yok")
            )

        # En sık doktor
        if self.en_sik_doktor:
            ad, uz, n = self.en_sik_doktor
            satirlar.append(
                ("👨‍⚕️", "EN SIK DOKTOR",
                 f"{ad}  •  {uz}  ({n} randevu)")
            )
        else:
            satirlar.append(
                ("👨‍⚕️", "EN SIK DOKTOR", "Henüz yok")
            )

        # Yaklaşan randevu
        if self.sonraki_randevu:
            t, s, dad, uz = self.sonraki_randevu
            satirlar.append(
                ("⏰", "YAKLAŞAN RANDEVU",
                 f"{tarih_formatla(t)} {s}  —  {dad} ({uz})")
            )
        else:
            satirlar.append(
                ("⏰", "YAKLAŞAN RANDEVU", "Yok")
            )

        return self._info_kart(
            "SAĞLIK ÖZETİ",
            "Randevu Geçmişi ve Aktivite",
            satirlar,
        )

    # ----------- Footer -----------
    def _footer(self):
        f = QFrame()
        f.setObjectName("profFooter")
        f.setFixedHeight(80)
        f.setStyleSheet("""
            QFrame#profFooter {
                background: #FAFCFC;
                border-top: 1px solid #EEF3F4;
            }
        """)
        l = QHBoxLayout(f)
        l.setContentsMargins(28, 18, 28, 18)
        l.setSpacing(10)

        info = QLabel("🔒  Hesabınız güvenli ve aktif durumda")
        info.setObjectName("cardSubtitle")
        info.setStyleSheet(
            "font-size: 12px; font-weight: 600; background: transparent;"
        )
        l.addWidget(info)
        l.addStretch()

        duzenle = QPushButton("Bilgileri Düzenle")
        duzenle.setObjectName("secondary")
        duzenle.setCursor(Qt.CursorShape.PointingHandCursor)
        duzenle.setFixedHeight(42)
        duzenle.setEnabled(False)
        duzenle.setToolTip("Bu özellik yakında gelecek")

        sifre = QPushButton("Şifre Değiştir")
        sifre.setObjectName("secondary")
        sifre.setCursor(Qt.CursorShape.PointingHandCursor)
        sifre.setFixedHeight(42)
        sifre.setEnabled(False)
        sifre.setToolTip("Bu özellik yakında gelecek")

        kapat = QPushButton("Kapat")
        kapat.setObjectName("primaryLg")
        kapat.setCursor(Qt.CursorShape.PointingHandCursor)
        kapat.setFixedHeight(42)
        kapat.setMinimumWidth(130)
        kapat.clicked.connect(self.accept)

        l.addWidget(duzenle)
        l.addWidget(sifre)
        l.addSpacing(6)
        l.addWidget(kapat)
        return f


# ============================================================
# Toast — geçici bildirim (fade-in/out)
# ============================================================
class Toast(QFrame):
    """
    Ekranın alt-sağında beliren, fade ile gelip giden bildirim.
    Parent widget'ın üzerine bindirilir; kullanım:
        self.toast = Toast(self)
        self.toast.goster("Randevu oluşturuldu", "success")
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._kur()
        self.hide()

    def _kur(self):
        l = QHBoxLayout(self)
        l.setContentsMargins(18, 14, 22, 14)
        l.setSpacing(12)

        self.ikon_lbl = QLabel()
        self.ikon_lbl.setFixedSize(30, 30)
        self.ikon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.metin_lbl = QLabel()
        self.metin_lbl.setStyleSheet(
            "color: white; font-size: 13px; font-weight: 700;"
            " background: transparent;"
        )

        l.addWidget(self.ikon_lbl)
        l.addWidget(self.metin_lbl)

        self.effect = QGraphicsOpacityEffect(self)
        self.effect.setOpacity(0.0)
        self.setGraphicsEffect(self.effect)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

    def goster(self, metin, tip="success", sure=2800):
        paleti = {
            "success": ("#10B981", "✓"),
            "error":   ("#EF4444", "!"),
            "info":    ("#0A9396", "ℹ"),
        }
        renk, ikon = paleti.get(tip, paleti["info"])
        self.setStyleSheet(f"""
            QFrame#toast {{
                background: {renk};
                border: none;
                border-radius: 14px;
            }}
        """)
        self.ikon_lbl.setText(ikon)
        self.ikon_lbl.setStyleSheet("""
            color: white;
            background: rgba(255,255,255,0.22);
            border-radius: 15px;
            font-size: 15px;
            font-weight: 800;
        """)
        self.metin_lbl.setText(metin)
        self.adjustSize()

        # Konumlandır: parent'ın alt-sağ köşesi
        p = self.parentWidget()
        if p:
            x = p.width() - self.width() - 28
            y = p.height() - self.height() - 28
            self.move(max(12, x), max(12, y))

        self.raise_()
        self.show()
        self._fade_in()
        self._timer.start(sure)

    def _fade_in(self):
        self.anim = QPropertyAnimation(self.effect, b"opacity", self)
        self.anim.setDuration(220)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

    def _fade_out(self):
        self.anim = QPropertyAnimation(self.effect, b"opacity", self)
        self.anim.setDuration(320)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.finished.connect(self.hide)
        self.anim.start()


# ============================================================
# Spinner — braille unicode ile dönen QLabel
# ============================================================
class Spinner(QLabel):
    """80ms aralıklarla braille dot karakterleri arasında geçen,
    hafif ve platform-bağımsız dönen spinner."""

    DOTS = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._i = 0
        self.setText(self.DOTS[0])
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self):
        if not self._timer.isActive():
            self._timer.start(80)

    def stop(self):
        self._timer.stop()

    def _tick(self):
        self._i = (self._i + 1) % len(self.DOTS)
        self.setText(self.DOTS[self._i])


# ============================================================
# LoadingOverlay — parent'a bindirilen yarı-saydam yükleme katmanı
# ============================================================
class LoadingOverlay(QWidget):
    """
    Parent'ın üzerine tam ekran yarı-saydam katman, ortada küçük
    beyaz (tema'ya göre) kart + spinner + mesaj.
    Kullanım:
        self.loading = LoadingOverlay(parent_widget)
        self.loading.goster("Giriş yapılıyor...")
        QTimer.singleShot(250, self._asil_is)
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Overlay bg her iki temada da koyu yarı-saydam
        self.setStyleSheet("background: rgba(7, 18, 24, 0.55);")

        # Merkezdeki kart
        self.card = QFrame(self)
        self.card.setObjectName("loadingCard")
        cl = QHBoxLayout(self.card)
        cl.setContentsMargins(26, 20, 30, 20)
        cl.setSpacing(14)

        self.spinner = Spinner()
        self.spinner.setObjectName("loadingSpin")
        self.spinner.setStyleSheet(
            "color: #0A9396; font-size: 28px; background: transparent;"
            " font-weight: 800;"
        )
        self.spinner.setFixedWidth(36)

        self.msg_lbl = QLabel("Yükleniyor...")
        self.msg_lbl.setObjectName("loadingMsg")
        self.msg_lbl.setStyleSheet(
            "font-size: 13px; font-weight: 700; background: transparent;"
        )

        cl.addWidget(self.spinner)
        cl.addWidget(self.msg_lbl)

        # Fade efekti
        self.effect = QGraphicsOpacityEffect(self)
        self.effect.setOpacity(0.0)
        self.setGraphicsEffect(self.effect)

        self.hide()

    def _resize_parent(self):
        p = self.parentWidget()
        if p:
            self.resize(p.size())
        self._center_card()

    def _center_card(self):
        self.card.adjustSize()
        cx = max(0, (self.width() - self.card.width()) // 2)
        cy = max(0, (self.height() - self.card.height()) // 2)
        self.card.move(cx, cy)

    def goster(self, mesaj: str = "Yükleniyor..."):
        """Overlay'i görünür yap + spinner başlat + fade-in."""
        self.msg_lbl.setText(mesaj)
        # Spinner'i varsayılan stile döndür (success'ten dönüş için)
        self.spinner.setText(self.spinner.DOTS[0])
        self.spinner.setStyleSheet(
            "color: #0A9396; font-size: 28px; background: transparent;"
            " font-weight: 800;"
        )
        self.spinner.start()
        self._resize_parent()
        self.raise_()
        self.show()
        self._fade_in()

    def success(self, mesaj: str = "Başarılı", sure: int = 700):
        """Spinner'i ✓ ikonuyla değiştirip 'sure' ms tutar, sonra kapatır."""
        self.spinner.stop()
        self.spinner.setText("✓")
        self.spinner.setStyleSheet(
            "color: #10B981; font-size: 32px; background: transparent;"
            " font-weight: 800;"
        )
        self.msg_lbl.setText(mesaj)
        self._center_card()
        QTimer.singleShot(sure, self.kapat)

    def kapat(self):
        """Fade-out + spinner durdur + hide."""
        self.spinner.stop()
        self._fade_out()

    def _fade_in(self):
        self.anim = QPropertyAnimation(self.effect, b"opacity", self)
        self.anim.setDuration(180)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

    def _fade_out(self):
        self.anim = QPropertyAnimation(self.effect, b"opacity", self)
        self.anim.setDuration(220)
        self.anim.setStartValue(self.effect.opacity())
        self.anim.setEndValue(0.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.finished.connect(self.hide)
        self.anim.start()


# ============================================================
# ThemeToggle — light/dark geçiş butonu
# ============================================================
class ThemeToggle(QPushButton):
    """
    ThemeManager.toggle() çağıran dairesel buton.
    Light temada 🌙 (koyuya geç), Dark temada ☀ (açığa geç) gösterir.
    ThemeManager.on_change'e kendini kaydeder; tema dışarıdan değiştirilirse
    de ikon otomatik güncellenir.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("themeToggle")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(40)
        self.setMinimumWidth(52)
        self.clicked.connect(self._toggle)

        # ThemeManager'dan callback al — import circular değil (styles,
        # components'a bağlı değil)
        from ui.styles import ThemeManager
        self._theme_mgr = ThemeManager
        ThemeManager.on_change(self._render)
        self._render(ThemeManager.current())

    def _toggle(self):
        self._theme_mgr.toggle()

    def _render(self, theme):
        if theme == "dark":
            self.setText("☀")
            self.setToolTip("Açık temaya geç")
        else:
            self.setText("🌙")
            self.setToolTip("Koyu temaya geç")


# ============================================================
# Yardımcı: drop shadow efekti
# ============================================================
def golge_efekti(widget, blur=32, dx=0, dy=6, alpha=36,
                 renk=(15, 35, 45)):
    """
    Widget'a yumuşak drop shadow uygular ve efekt nesnesini döner.
    Kartların layout'unda en az 14-18px boşluk bırakılmalı ki gölge kırpılmasın.
    """
    e = QGraphicsDropShadowEffect(widget)
    e.setBlurRadius(blur)
    e.setXOffset(dx)
    e.setYOffset(dy)
    e.setColor(QColor(renk[0], renk[1], renk[2], alpha))
    widget.setGraphicsEffect(e)
    return e


# ============================================================
# Tablo aksiyon widget — aksiyonlar = [(metin, obj_name, callback), ...]
# ============================================================
def tablo_aksiyon_widget(aksiyonlar, buton_yuksekligi=32):
    """
    Tablolarda setCellWidget için tutarlı aksiyon hücresi oluşturur.
    Buton boyutları net, dikey ortalı, kart dışına taşmayacak layout.

    aksiyonlar: list of tuples (metin, object_name, callback)
      - metin:     buton yazısı (örn. "Düzenle")
      - object_name: "secondary" | "danger" | "ghost" | ""
      - callback:  click handler (fn) — None ise disable
    """
    w = QWidget()
    w.setStyleSheet("background: transparent;")
    l = QHBoxLayout(w)
    l.setContentsMargins(6, 4, 6, 4)
    l.setSpacing(6)
    l.setAlignment(Qt.AlignmentFlag.AlignCenter)

    for metin, obj_name, callback in aksiyonlar:
        btn = QPushButton(metin)
        if obj_name:
            btn.setObjectName(obj_name)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(buton_yuksekligi)
        btn.setMinimumWidth(76)
        # Kompakt padding (inline override — app QSS'in büyük padding'ini
        # hücrede küçültmek için)
        btn.setStyleSheet(btn.styleSheet() + """
            QPushButton { padding: 6px 14px; font-size: 12px; }
        """)
        if callback is None:
            btn.setEnabled(False)
        else:
            btn.clicked.connect(callback)
        l.addWidget(btn)
    return w


def tablo_bos_hucre(metin="—"):
    """Tablo hücresine konacak ortalı, soluk dash/metin widget'ı."""
    lbl = QLabel(metin)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(
        "color: #94A3B8; font-size: 13px; background: transparent;"
    )
    w = QWidget()
    w.setStyleSheet("background: transparent;")
    wl = QHBoxLayout(w)
    wl.setContentsMargins(6, 4, 6, 4)
    wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    wl.addWidget(lbl)
    return w


# ============================================================
# Yardımcı: randevu durum pill badge (hücre widget'ı)
# ============================================================
_BADGE_METIN = {
    "aktif":     "● Aktif",
    "beklemede": "● Beklemede",
    "gecti":     "● Süresi Doldu",
    "iptal":     "● İptal",
}

# Paletteki anahtar kökleri (COLORS dict'inden okunur)
_BADGE_KEY = {
    "aktif":     "aktif",
    "beklemede": "beklemede",
    "gecti":     "gecti",
    "iptal":     "iptal",
}


def durum_badge_widget(durum):
    """
    Tablolarda setCellWidget ile kullanılan ortak pill badge.
    Renkler ui.styles.COLORS'tan okunur (aktif tema palette'i); böylece
    tema değişince yeni oluşturulan badge'ler otomatik uyumlu olur.
    QLabel inline stylesheet — app QSS padding'inin QLabel sizeHint'e
    güvensiz yansıması problemi böylece bypass edilir.
    """
    from ui.styles import COLORS  # aktif tema palette'i (canlı güncellenir)

    key = _BADGE_KEY.get(durum, "iptal")
    metin = _BADGE_METIN.get(durum, _BADGE_METIN["iptal"])
    fg = COLORS.get(f"badge_{key}_fg", "#DC2626")
    bg = COLORS.get(f"badge_{key}_bg", "#FEE2E2")

    lbl = QLabel(metin)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    # setFixedSize → layout hücresinin dikeyini dolduramaz, net pill boyu
    lbl.setFixedSize(126, 26)
    lbl.setStyleSheet(f"""
        color: {fg};
        background: {bg};
        border-radius: 13px;
        font-size: 11px;
        font-weight: 800;
        padding: 0 10px;
    """)

    wrap = QWidget()
    wrap.setStyleSheet("background: transparent;")
    wl = QHBoxLayout(wrap)
    wl.setContentsMargins(6, 4, 6, 4)
    wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    wl.addWidget(lbl)
    return wrap


# ============================================================
# Yardımcı: hata feedback (flash border + shake)
# ============================================================
def flash_error(widget, sure=700, shake=True, genlik=8):
    """
    Yanlış giriş feedback'i:
      - widget'a kırmızı border + açık kırmızı bg override stili bindirir
      - shake=True ise kısaca sağ-sol sallar
      - sure ms sonra orijinal stile döner
    """
    orig_style = widget.styleSheet()
    widget.setStyleSheet(orig_style + """
        QLineEdit {
            border: 1.5px solid #EF4444;
            background: #FEF2F2;
        }
    """)

    if shake:
        start = widget.pos()
        group = QSequentialAnimationGroup(widget)
        offsets = [genlik, -genlik, genlik - 2, -(genlik - 2), 0]
        step = 55
        for off in offsets:
            a = QPropertyAnimation(widget, b"pos")
            a.setDuration(step)
            a.setStartValue(widget.pos())
            a.setEndValue(QPoint(start.x() + off, start.y()))
            group.addAnimation(a)
        group.start()

    QTimer.singleShot(sure, lambda: widget.setStyleSheet(orig_style))

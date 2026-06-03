"""
Sağlık Asistanı — rule-based kural tabanlı chat danışmanı.

Gerçek DB verilerini okuyarak cevap verir (hasta randevuları, doktorlar,
branşlar, favoriler). Dış API/bağımlılık yok; tamamen lokal.

3 katmanlı güvenlik:
  1) Slash komut ve doğal dil çift tanıma
  2) Tanınmayan girdi → yardım önerisi (crash yok)
  3) _cevap_uret_safe try/except wrapper → her durumda kullanıcıya string döner
"""
from datetime import datetime

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QLineEdit, QScrollArea, QWidget, QSizePolicy,
)
from PySide6.QtCore import Qt, QTimer

from utils.helpers import tarih_formatla


# ============================================================
# BotCevap — metin + opsiyonel embed widget'lar
# ============================================================
class BotCevap:
    """
    Bot cevabı için zarf. İki tipte cevap destekler:
    - Düz metin (doktorlar=None): tek balon
    - Rich cevap: metin balonu + altında embed doktor kartları

    _bot_mesaji() str veya BotCevap kabul eder — backward compat.
    """

    def __init__(self, metin, doktorlar=None):
        self.metin = metin
        self.doktorlar = list(doktorlar) if doktorlar else []


# ============================================================
# Intent tanıma (pure function)
# ============================================================
def _intent_tani(mesaj):
    """
    Mesaj → (intent_ad, *args) tuple.
    Tanınmayan her şey ('', None, zibidi girdi dahil) → ('bilinmez',).
    """
    if not isinstance(mesaj, str):
        return ("bilinmez",)
    m = mesaj.strip().lower()
    if not m:
        return ("bos",)

    # Slash komut formu: /<cmd> [argümanlar]
    if m.startswith("/"):
        parts = m[1:].split(maxsplit=1)
        cmd = parts[0] if parts else ""
        rest = parts[1] if len(parts) > 1 else ""
        if cmd in ("yardim", "yardım", "help", "?"):
            return ("yardim",)
        if cmd in ("yaklasan", "yaklaşan", "next"):
            return ("yaklasan",)
        if cmd in ("aktif", "randevularim", "randevularım"):
            return ("aktif",)
        if cmd in ("toplam", "tum", "tüm"):
            return ("toplam",)
        if cmd in ("iptal",):
            return ("iptal",)
        if cmd in ("favori", "favoriler", "favorilerim"):
            return ("favoriler",)
        if cmd in ("brans", "branş", "branslar", "branşlar"):
            return ("branslar",)
        if cmd in ("doktor", "doktorlar", "hekim"):
            return ("doktor_ara", rest)
        if cmd in ("erken", "musait", "müsait", "uygun"):
            return ("en_erken", rest)
        if cmd in ("profil", "hesap"):
            return ("profil",)
        if cmd in ("istatistik", "stat", "özet"):
            return ("istatistik",)
        if cmd in ("selam", "merhaba", "hi"):
            return ("selam",)
        return ("bilinmez",)

    # Doğal dil anahtar kelime eşleme
    def has_any(words):
        return any(w in m for w in words)

    if has_any(["selam", "merhaba", "hey", "günaydın", "iyi akşamlar"]):
        return ("selam",)
    if has_any(["teşekkür", "sağ ol", "sağol", "thanks", "tşk"]):
        return ("tesekkur",)
    if has_any(["hoşçakal", "görüşürüz", "bye", "güle güle"]):
        return ("veda",)
    if has_any(["yardım", "komut", "neler yap", "help"]):
        return ("yardim",)
    if has_any(["yaklaş", "sıradaki", "sonraki randevu", "yarın"]):
        return ("yaklasan",)
    if has_any(["kaç randevum", "toplam randevu", "toplam"]):
        return ("toplam",)
    if has_any(["aktif randevu", "randevularım", "randevularim"]):
        return ("aktif",)
    if has_any(["iptal"]):
        return ("iptal",)
    if has_any(["favori"]):
        return ("favoriler",)
    if has_any(["branş", "uzmanlık", "bölüm", "alan"]):
        return ("branslar",)
    if has_any(["en erken", "en yakın", "müsait", "en uygun"]):
        return ("en_erken", _bul_brans(m) or "")
    if has_any(["doktor", "hekim"]):
        return ("doktor_ara", _bul_doktor_sorgusu(m))
    if has_any(["profil", "bilgilerim"]):
        return ("profil",)
    if has_any(["istatistik", "özet"]):
        return ("istatistik",)

    return ("bilinmez",)


def _bul_brans(mesaj_low):
    """Mesaj içinde geçen branş adını tespit et (BRANSLAR listesinden)."""
    try:
        from models.randevu_sistemi import RandevuSistemi
        for b in RandevuSistemi.BRANSLAR:
            if b.lower() in mesaj_low:
                return b
        # Kısmi: tek kelimelik büyük parçalar
        for b in RandevuSistemi.BRANSLAR:
            for parca in b.lower().split():
                if len(parca) > 4 and parca in mesaj_low:
                    return b
    except Exception:
        pass
    return None


def _bul_doktor_sorgusu(mesaj_low):
    """'doktor X' kalıbından X kısmını çıkar."""
    anahtar = ["doktor", "hekim"]
    for a in anahtar:
        if a in mesaj_low:
            idx = mesaj_low.find(a)
            rest = mesaj_low[idx + len(a):].strip()
            # "doktor adı arıyorum" gibi süslemeleri kırp
            for stopword in [" arıyorum", " bul", " bak", " göster"]:
                if stopword in rest:
                    rest = rest.split(stopword)[0].strip()
            return rest
    return ""


# ============================================================
# Cevap üretme (DB okumaları dahil)
# ============================================================
def _cevap_uret(intent, hasta, sistem):
    """Intent + hasta context'i → cevap string."""
    name = intent[0]
    arg = intent[1] if len(intent) > 1 else ""

    ilk_ad = hasta.ad.split()[0] if hasta.ad.split() else hasta.ad
    db = sistem.db
    hid = hasta.hasta_id

    if name == "bos":
        return "Bir şey yazmamışsın 🙂 'yardım' yazarak neler yapabileceğimi görebilirsin."

    if name == "selam":
        return (
            f"Merhaba {ilk_ad}! 👋\n"
            f"Sağlık Asistanınım, randevu ve doktor konularında yardım edebilirim. "
            f"'yardım' yazarak komut listesini görebilirsin."
        )

    if name == "tesekkur":
        return "Rica ederim! 😊 Başka bir konuda yardım edebilir miyim?"

    if name == "veda":
        return "Görüşmek üzere! Sağlıklı günler dilerim. 🌿"

    if name == "yardim":
        return (
            "📋 Yapabileceklerim:\n\n"
            "• yaklaşan randevu — Bir sonraki randevun\n"
            "• aktif randevularım — Tüm aktif randevuların\n"
            "• toplam — Toplam randevu sayın\n"
            "• iptal — İptal edilmişler\n"
            "• favorilerim — Favori doktorların\n"
            "• branşlar — Uzmanlık listesi\n"
            "• en erken <branş> — Örnek: en erken Kardiyoloji\n"
            "• doktor <ad> — Örnek: doktor ayşe\n"
            "• istatistik — Hesap özetin\n"
            "• profil — Kişisel bilgilerin\n\n"
            "💡 Slash ile de yazabilirsin: /yaklasan, /favoriler, /doktor ayşe"
        )

    if name == "yaklasan":
        simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
        rows = db.sorgu(
            "SELECT r.tarih, r.saat, d.ad, d.uzmanlik "
            "FROM randevular r "
            "JOIN doktorlar d ON r.doktor_id = d.doktor_id "
            "WHERE r.hasta_id = ? AND r.durum IN ('aktif','beklemede') "
            "AND (r.tarih || ' ' || r.saat) >= ? "
            "ORDER BY r.tarih, r.saat LIMIT 3",
            [hid, simdi],
        )
        if not rows:
            return (
                "Yaklaşan aktif randevun yok. ✨\n"
                "Doktor kartlarından yeni randevu oluşturabilirsin."
            )
        cevap = f"📅 Yaklaşan {len(rows)} randevu:\n\n"
        for t, s, dad, uz in rows:
            cevap += f"• {tarih_formatla(t)}  {s}  —  {dad} ({uz})\n"
        return cevap.strip()

    if name == "toplam":
        n = db.sorgu(
            "SELECT COUNT(*) FROM randevular WHERE hasta_id=?", [hid]
        )[0][0]
        if n == 0:
            return "Hiç randevun yok. İlk randevunu oluşturmaya ne dersin? 🩺"
        return (
            f"📊 Toplam {n} randevun bulunuyor "
            f"(aktif + beklemede + gecti + iptal dahil)."
        )

    if name == "aktif":
        rows = db.sorgu(
            "SELECT r.tarih, r.saat, d.ad, d.uzmanlik "
            "FROM randevular r "
            "JOIN doktorlar d ON r.doktor_id = d.doktor_id "
            "WHERE r.hasta_id = ? AND r.durum = 'aktif' "
            "ORDER BY r.tarih, r.saat LIMIT 5",
            [hid],
        )
        if not rows:
            return "Aktif randevun yok. 🌱 Hadi bir tane oluşturalım!"
        cevap = f"✓ {len(rows)} aktif randevun:\n\n"
        for t, s, dad, uz in rows:
            cevap += f"• {tarih_formatla(t)}  {s}  —  {dad} ({uz})\n"
        return cevap.strip()

    if name == "iptal":
        n = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='iptal'",
            [hid],
        )[0][0]
        if n == 0:
            return "İyi haber — hiç iptal edilmiş randevun yok. 🎉"
        return f"❌ Toplam {n} randevu iptal edilmiş durumda."

    if name == "favoriler":
        favs = sistem.hasta_favorileri(hid)
        if not favs:
            return (
                "Henüz favori doktor eklemedin. ⭐\n"
                "Doktor kartlarındaki yıldız ikonuna basarak ekleyebilirsin."
            )
        gosterilecek = favs[:4]
        metin = f"⭐ {len(favs)} favori doktorun var — işte ilk {len(gosterilecek)}:"
        return BotCevap(metin, doktorlar=gosterilecek)

    if name == "branslar":
        try:
            from models.randevu_sistemi import RandevuSistemi
            branslar = RandevuSistemi.BRANSLAR
        except Exception:
            return "Branş listesine erişemedim."
        cevap = f"🏥 Mevcut {len(branslar)} uzmanlık alanı:\n\n"
        for b in branslar:
            cevap += f"• {b}\n"
        return cevap.strip()

    if name == "en_erken":
        brans = (arg or "").strip()
        if not brans:
            return (
                "Hangi branş için en erken randevu aramamı istersin?\n"
                "Örnek: 'en erken Kardiyoloji'"
            )
        # Esnek eşleşme: tam veya kısmi
        try:
            doktorlar = sistem.bransa_gore_doktorlar(brans)
        except Exception:
            doktorlar = []
        if not doktorlar:
            # Kısmi eşleşme dene
            try:
                from models.randevu_sistemi import RandevuSistemi
                esles = None
                for b in RandevuSistemi.BRANSLAR:
                    if brans.lower() in b.lower():
                        esles = b
                        break
                if esles:
                    doktorlar = sistem.bransa_gore_doktorlar(esles)
                    brans = esles
            except Exception:
                pass
        if not doktorlar:
            return (
                f"'{brans}' branşında doktor bulamadım. 😕\n"
                "'branşlar' yazarak mevcut listeyi görebilirsin."
            )
        en_erken_map = sistem.en_erken_randevu_hepsi(doktorlar)
        best = None
        best_doktor = None
        for d in doktorlar:
            e = en_erken_map.get(d.doktor_id)
            if e and (best is None or e < best):
                best = e
                best_doktor = d
        if best is None or best_doktor is None:
            return (
                f"'{brans}' branşında önümüzdeki 14 gün içinde "
                f"uygun slot bulamadım."
            )
        t, s = best
        return BotCevap(
            metin=(
                f"🎯 '{brans}' için en erken slot:\n"
                f"📅 {tarih_formatla(t)}  •  🕐 {s}\n\n"
                f"Bu doktordan randevu almak ister misin?"
            ),
            doktorlar=[best_doktor],
        )

    if name == "doktor_ara":
        q = (arg or "").strip()
        if not q or len(q) < 2:
            return (
                "Hangi doktoru arıyorsun? En az 2 harf yaz.\n"
                "Örnek: 'doktor ayşe' veya 'doktor cem' 💡"
            )
        from ui.components import _tr_normalize
        q_norm = _tr_normalize(q)
        all_d = sistem.tum_doktorlar()
        matches = [
            d for d in all_d
            if q_norm in _tr_normalize(d.ad)
            or q_norm in _tr_normalize(d.uzmanlik)
        ]
        if not matches:
            return (
                f"'{q}' ile eşleşen doktor bulamadım. 🔍\n"
                f"'branşlar' yazarak uzmanlık alanlarına bakabilirsin."
            )
        gosterilecek = matches[:3]
        if len(matches) == 1:
            metin = f"🔍 '{q}' ile 1 doktor buldum:"
        else:
            metin = (
                f"🔍 '{q}' için {len(matches)} eşleşme. "
                f"İlk {len(gosterilecek)} şöyle:"
            )
        if len(matches) > len(gosterilecek):
            metin += f"\n(+{len(matches) - len(gosterilecek)} sonuç daha)"
        return BotCevap(metin, doktorlar=gosterilecek)

    if name == "profil":
        from utils.helpers import tc_maskele
        return (
            f"👤 Profil özeti:\n\n"
            f"• Ad Soyad: {hasta.ad}\n"
            f"• Hasta No: #{hasta.hasta_id:05d}\n"
            f"• TC: {tc_maskele(hasta.tc)}\n"
            f"• Telefon: {hasta.telefon}\n\n"
            f"Detaylı görünüm için üstteki 'Profili Görüntüle' butonunu "
            f"kullanabilirsin."
        )

    if name == "istatistik":
        toplam = db.sorgu(
            "SELECT COUNT(*) FROM randevular WHERE hasta_id=?", [hid]
        )[0][0]
        aktif = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='aktif'", [hid],
        )[0][0]
        iptal = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='iptal'", [hid],
        )[0][0]
        gecti = db.sorgu(
            "SELECT COUNT(*) FROM randevular "
            "WHERE hasta_id=? AND durum='gecti'", [hid],
        )[0][0]
        favori = len(sistem.hasta_favorileri(hid))
        return (
            f"📈 Hesap özetin:\n\n"
            f"• Toplam randevu: {toplam}\n"
            f"• Aktif: {aktif}\n"
            f"• Süresi doldu: {gecti}\n"
            f"• İptal edilen: {iptal}\n"
            f"• Favori doktor: {favori}"
        )

    # Tanınmayan
    return (
        "🤔 Bu komutu anlayamadım. Şunları deneyebilirsin:\n\n"
        "• yaklaşan randevu\n"
        "• aktif randevularım\n"
        "• favorilerim\n"
        "• en erken Kardiyoloji\n"
        "• doktor ayşe\n"
        "• yardım"
    )


def _cevap_uret_safe(intent, hasta, sistem):
    """
    Tüm cevap üretimi try/except ile sarılı. Cevap str veya BotCevap
    olabilir; boş/hatalı durumda nazik fallback string.
    """
    try:
        cevap = _cevap_uret(intent, hasta, sistem)
        if isinstance(cevap, BotCevap):
            if not cevap.metin:
                return "Üzgünüm, şu an cevap üretemedim."
            return cevap
        if isinstance(cevap, str) and cevap:
            return cevap
        return "Üzgünüm, şu an cevap üretemedim. Biraz sonra tekrar dene."
    except Exception:
        return (
            "⚠️ Bir sorunla karşılaştım ama endişelenme — sistem güvende. "
            "Komutunu tekrar dener misin?"
        )


# ============================================================
# Chat Dialog
# ============================================================
class AsistanDialog(QDialog):
    """
    Sağlık Asistanı modal chat arayüzü.
    - Gradient header (avatar + çevrimiçi durumu)
    - Scroll'lu mesaj listesi (bot sol, kullanıcı sağ balonları)
    - Quick-reply chip bar'ı
    - Alt input + Gönder butonu (Enter destekli)
    """

    QUICK_REPLIES = [
        ("Yaklaşan",          "yaklaşan randevu"),
        ("Randevularım",      "aktif randevularım"),
        ("Favorilerim",       "favorilerim"),
        ("Branşlar",          "branşlar"),
        ("En Erken Kardiyoloji", "en erken Kardiyoloji"),
        ("İstatistik",        "istatistik"),
        ("Yardım",            "yardım"),
    ]

    def __init__(self, sistem, hasta, parent=None):
        super().__init__(parent)
        self.sistem = sistem
        self.hasta = hasta
        self.setWindowTitle("Sağlık Asistanı")
        self.setModal(True)
        self.setMinimumSize(580, 640)
        self.resize(640, 720)
        self._kur()
        # Karşılama mesajı
        self._bot_mesaji(
            f"Merhaba {self._ilk_ad()}! ✨\n"
            f"Ben Asya — yapay zeka destekli sağlık asistanınım. "
            f"Randevu, doktor arama, istatistik konularında yardım "
            f"edebilirim. Gerçek veritabanına bağlıyım, sana özel cevap "
            f"veririm.\n\n"
            f"💡 Örnek: 'doktor cem' veya 'en erken Kardiyoloji' yaz, "
            f"doğrudan kartı göstereyim."
        )

    def _ilk_ad(self):
        parcalar = self.hasta.ad.split() if self.hasta.ad else []
        return parcalar[0] if parcalar else self.hasta.ad

    # ---- UI ----
    def _kur(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._header())
        root.addWidget(self._chat_alan(), 1)
        root.addWidget(self._chip_bar())
        root.addWidget(self._input_bar())

    def _header(self):
        h = QFrame()
        h.setObjectName("asistanHeader")
        h.setFixedHeight(96)
        h.setStyleSheet("""
            QFrame#asistanHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A9396, stop:0.5 #088185, stop:1 #005F73);
            }
        """)
        l = QHBoxLayout(h)
        l.setContentsMargins(24, 16, 16, 16)
        l.setSpacing(14)

        # AI bot avatar — sparkle halo
        av = QLabel("✨")
        av.setFixedSize(58, 58)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 rgba(255,255,255,0.35), stop:1 rgba(255,255,255,0.18));
            color: white; font-size: 26px;
            border-radius: 29px;
            border: 2px solid rgba(255,255,255,0.28);
        """)

        # Başlık — AI branding
        v = QVBoxLayout()
        v.setSpacing(3)
        t_row = QHBoxLayout()
        t_row.setSpacing(6)
        t = QLabel("Asya")
        t.setStyleSheet(
            "color: white; font-size: 19px; font-weight: 800;"
            " background: transparent; letter-spacing: 0.3px;"
        )
        rozet = QLabel("AI")
        rozet.setStyleSheet("""
            color: white;
            background: rgba(255,255,255,0.26);
            padding: 2px 8px; border-radius: 8px;
            font-size: 9px; font-weight: 800; letter-spacing: 0.5px;
        """)
        rozet.setSizePolicy(
            QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        t_row.addWidget(t)
        t_row.addWidget(rozet)
        t_row.addStretch()

        s = QLabel("● Çevrimiçi  •  Yapay zeka destekli sağlık asistanı")
        s.setStyleSheet(
            "color: rgba(255,255,255,0.88); font-size: 11px;"
            " background: transparent;"
        )
        v.addLayout(t_row)
        v.addWidget(s)

        # Kapat ×
        kapat = QPushButton("×")
        kapat.setCursor(Qt.CursorShape.PointingHandCursor)
        kapat.setFixedSize(32, 32)
        kapat.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.18);
                color: white; border: none; border-radius: 16px;
                font-size: 20px; font-weight: 800; padding: 0;
            }
            QPushButton:hover { background: rgba(255,255,255,0.32); }
        """)
        kapat.clicked.connect(self.reject)

        l.addWidget(av)
        l.addLayout(v, 1)
        l.addWidget(kapat, alignment=Qt.AlignmentFlag.AlignTop)
        return h

    def _chat_alan(self):
        self.mesaj_scroll = QScrollArea()
        self.mesaj_scroll.setWidgetResizable(True)
        self.mesaj_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.mesaj_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.mesaj_scroll.setStyleSheet("QScrollArea { background: #F5F9F9; }")

        content = QWidget()
        content.setObjectName("asistanContent")
        content.setStyleSheet(
            "QWidget#asistanContent { background: #F5F9F9; }"
        )
        self.mesaj_l = QVBoxLayout(content)
        self.mesaj_l.setContentsMargins(18, 16, 18, 16)
        self.mesaj_l.setSpacing(10)
        self.mesaj_l.addStretch()  # mesajlar stretch üzerine insertWidget ile eklenecek

        self.mesaj_scroll.setWidget(content)
        return self.mesaj_scroll

    def _chip_bar(self):
        bar = QFrame()
        bar.setObjectName("chipBar")
        bar.setStyleSheet("""
            QFrame#chipBar {
                background: white;
                border-top: 1px solid #EEF3F4;
            }
        """)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedHeight(52)
        scroll.setStyleSheet("QScrollArea { background: white; }")

        chip_host = QWidget()
        chip_host.setStyleSheet("background: white;")
        hl = QHBoxLayout(chip_host)
        hl.setContentsMargins(14, 8, 14, 8)
        hl.setSpacing(8)

        for etiket, komut in self.QUICK_REPLIES:
            chip = QPushButton(etiket)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setFixedHeight(32)
            chip.setStyleSheet("""
                QPushButton {
                    background: #E8F5F4;
                    color: #005F73;
                    border: 1px solid #CDE4E1;
                    border-radius: 16px;
                    padding: 4px 14px;
                    font-size: 11px;
                    font-weight: 700;
                }
                QPushButton:hover {
                    background: #CDE4E1;
                    border-color: #0A9396;
                }
            """)
            chip.clicked.connect(
                lambda _, k=komut: self._gonder_komut(k))
            hl.addWidget(chip)
        hl.addStretch()

        scroll.setWidget(chip_host)
        outer = QVBoxLayout(bar)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return bar

    def _input_bar(self):
        bar = QFrame()
        bar.setObjectName("inputBar")
        bar.setStyleSheet("""
            QFrame#inputBar {
                background: white;
                border-top: 1px solid #EEF3F4;
            }
        """)
        l = QHBoxLayout(bar)
        l.setContentsMargins(14, 12, 14, 14)
        l.setSpacing(10)

        self.input = QLineEdit()
        self.input.setPlaceholderText(
            "Soru sor veya komut yaz (örn. 'yaklaşan', 'doktor ayşe')…")
        self.input.setFixedHeight(42)
        self.input.returnPressed.connect(self._gonder_input)

        send = QPushButton("Gönder  →")
        send.setObjectName("primaryLg")
        send.setCursor(Qt.CursorShape.PointingHandCursor)
        send.setFixedHeight(42)
        send.setMinimumWidth(118)
        send.clicked.connect(self._gonder_input)

        l.addWidget(self.input, 1)
        l.addWidget(send)
        return bar

    # ---- Mesaj akışı ----
    def _gonder_input(self):
        txt = self.input.text().strip()
        if not txt:
            return
        self.input.clear()
        self._gonder_komut(txt)

    def _gonder_komut(self, metin):
        self._kullanici_mesaji(metin)
        intent = _intent_tani(metin)
        cevap = _cevap_uret_safe(intent, self.hasta, self.sistem)
        # Hafif "yazıyor..." gecikmesi — gerçekçilik
        QTimer.singleShot(350, lambda c=cevap: self._bot_mesaji(c))

    def _kullanici_mesaji(self, metin):
        self.mesaj_l.insertWidget(
            self.mesaj_l.count() - 1, self._balon(metin, sag=True))
        QTimer.singleShot(40, self._alta_kaydir)

    def _bot_mesaji(self, cevap):
        """
        cevap str veya BotCevap olabilir.
        - str: sadece metin balonu
        - BotCevap: metin balonu + altında doktor embed kartları
        """
        if isinstance(cevap, BotCevap):
            metin = cevap.metin
            doktorlar = cevap.doktorlar
        else:
            metin = cevap
            doktorlar = []

        # Metin balonu
        self.mesaj_l.insertWidget(
            self.mesaj_l.count() - 1, self._balon(metin, sag=False))

        # Doktor embed kartları (varsa)
        for d in doktorlar:
            self.mesaj_l.insertWidget(
                self.mesaj_l.count() - 1,
                self._doktor_embed_kart(d))

        QTimer.singleShot(40, self._alta_kaydir)

    def _doktor_embed_kart(self, doktor):
        """Chat akışında beliren mini doktor kartı. Avatar + ad + branş +
        'Randevu Al' butonu. Buton RandevuDialog'u açar → randevu alındığında
        asistana onay mesajı döner."""
        from ui.components import DoktorAvatar

        wrap = QWidget()
        wrap.setStyleSheet("background: transparent;")
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(42, 2, 18, 2)  # sol: bot avatarı hizası
        wl.setSpacing(0)

        card = QFrame()
        card.setObjectName("asistanDoktorKart")
        card.setStyleSheet("""
            QFrame#asistanDoktorKart {
                background: white;
                border: 1px solid #EEF3F4;
                border-radius: 12px;
            }
            QFrame#asistanDoktorKart:hover {
                border: 1.5px solid #0A9396;
                background: #FAFEFD;
            }
        """)
        cl = QHBoxLayout(card)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(10)

        # Avatar (40px) — DoktorAvatar reuse
        avatar = DoktorAvatar(
            initials=self._doktor_initials(doktor.ad),
            foto_path=getattr(doktor, "foto", None),
            size=40,
            show_status=True,
        )

        # Bilgi
        v = QVBoxLayout()
        v.setSpacing(1)
        ad_lbl = QLabel(doktor.ad)
        ad_lbl.setStyleSheet(
            "color: #0B1F2A; font-size: 12px; font-weight: 800;"
            " background: transparent;"
        )
        uz_lbl = QLabel(doktor.uzmanlik)
        uz_lbl.setStyleSheet("""
            color: #005F73; background: #E8F5F4;
            padding: 2px 8px; border-radius: 8px;
            font-size: 10px; font-weight: 700;
        """)
        uz_lbl.setSizePolicy(
            QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        uz_row = QHBoxLayout()
        uz_row.setContentsMargins(0, 0, 0, 0)
        uz_row.setSpacing(0)
        uz_row.addWidget(uz_lbl)
        uz_row.addStretch()
        v.addWidget(ad_lbl)
        v.addLayout(uz_row)

        # Aksiyon butonu
        randevu_btn = QPushButton("Randevu Al  →")
        randevu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        randevu_btn.setFixedHeight(30)
        randevu_btn.setStyleSheet("""
            QPushButton {
                background: #0A9396;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 4px 12px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton:hover { background: #078082; }
            QPushButton:pressed { background: #005F73; }
        """)
        randevu_btn.clicked.connect(
            lambda _, d=doktor: self._doktor_randevu_ac(d))

        cl.addWidget(avatar)
        cl.addLayout(v, 1)
        cl.addWidget(randevu_btn)

        wl.addWidget(card)
        wl.addStretch()
        return wrap

    @staticmethod
    def _doktor_initials(ad):
        parcalar = [
            p for p in (ad or "").replace("Dr.", "").strip().split() if p
        ]
        if len(parcalar) >= 2:
            return (parcalar[0][0] + parcalar[-1][0]).upper()
        return parcalar[0][:2].upper() if parcalar else "DR"

    def _doktor_randevu_ac(self, doktor):
        """Embed karttaki 'Randevu Al' → RandevuDialog açar.
        Başarılıysa asistan chat'ine onay mesajı düşer."""
        from ui.components import RandevuDialog
        dlg = RandevuDialog(self.sistem, self.hasta, doktor, parent=self)
        dlg.randevu_olusturuldu.connect(self._randevu_onaylandi)
        dlg.exec()

    def _randevu_onaylandi(self, tarih_saat):
        """RandevuDialog sinyali yakalanınca chat'te onay balonu."""
        try:
            tarih, saat = tarih_saat
            self._bot_mesaji(
                f"✅ Randevu oluşturuldu!\n"
                f"📅 {tarih_formatla(tarih)}  •  🕐 {saat}\n\n"
                f"Randevunu 'Randevularım' bölümünden takip edebilirsin."
            )
        except Exception:
            self._bot_mesaji(
                "✅ Randevun oluşturuldu. 'Randevularım' bölümünden "
                "detaylarını görebilirsin."
            )

    def _alta_kaydir(self):
        b = self.mesaj_scroll.verticalScrollBar()
        b.setValue(b.maximum())

    def _balon(self, metin, sag=False):
        """Tek chat balonu widget'ı. sag=True → kullanıcı (teal), False → bot (beyaz)."""
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        l = QHBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(8)

        bubble = QLabel(metin)
        bubble.setWordWrap(True)
        bubble.setMaximumWidth(420)
        bubble.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        bubble.setSizePolicy(
            QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)

        if sag:
            # Kullanıcı — sağa yaslı teal balon
            bubble.setStyleSheet("""
                QLabel {
                    background: #0A9396;
                    color: white;
                    padding: 10px 14px;
                    border-radius: 14px;
                    border-top-right-radius: 4px;
                    font-size: 12px;
                    font-weight: 600;
                }
            """)
            l.addStretch()
            l.addWidget(bubble, alignment=Qt.AlignmentFlag.AlignTop)
        else:
            # Bot — avatar + sola yaslı beyaz balon
            av = QLabel("🤖")
            av.setFixedSize(30, 30)
            av.setAlignment(Qt.AlignmentFlag.AlignCenter)
            av.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #0A9396, stop:1 #005F73);
                    color: white;
                    font-size: 16px;
                    border-radius: 15px;
                }
            """)
            bubble.setStyleSheet("""
                QLabel {
                    background: white;
                    color: #0B1F2A;
                    padding: 10px 14px;
                    border-radius: 14px;
                    border-top-left-radius: 4px;
                    font-size: 12px;
                    border: 1px solid #EEF3F4;
                }
            """)
            l.addWidget(av, alignment=Qt.AlignmentFlag.AlignTop)
            l.addWidget(bubble, alignment=Qt.AlignmentFlag.AlignTop)
            l.addStretch()
        return w

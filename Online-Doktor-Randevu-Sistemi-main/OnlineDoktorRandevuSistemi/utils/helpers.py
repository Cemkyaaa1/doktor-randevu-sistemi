"""
Yardımcı (utility) fonksiyonlar.
- tarih_formatla: '2026-04-23' -> '23.04.2026'
- tc_maskele: TC numarası maskeleme
- DURUM_PALETI: modern pill badge renkleri (components.durum_badge_widget kullanır)
- DURUM_FILTRE_MAP: filtre combobox etiketleri -> DB durum değerleri
"""
from datetime import datetime


def tarih_formatla(tarih_str):
    """'2026-04-23' -> '23.04.2026' biçimine dönüştürür."""
    try:
        return datetime.strptime(tarih_str, "%Y-%m-%d").strftime("%d.%m.%Y")
    except (ValueError, TypeError):
        return tarih_str


def tc_maskele(tc):
    """TC numarasının orta kısmını gizler."""
    if tc and len(tc) == 11:
        return tc[:3] + "******" + tc[-2:]
    return tc or ""


# Modern pill badge paleti — components.durum_badge_widget bu paletten
# fg/bg okuyarak renkli durum etiketleri üretir. Dark modda ThemeManager
# ui.styles.COLORS dict'ini günceller; yeni badge'ler otomatik uyumlu olur.
DURUM_PALETI = {
    "aktif":     {"metin": "● Aktif",         "fg": "#059669", "bg": "#D1FAE5"},
    "beklemede": {"metin": "● Beklemede",     "fg": "#B45309", "bg": "#FEF3C7"},
    "gecti":     {"metin": "● Süresi Doldu",  "fg": "#64748B", "bg": "#F1F5F9"},
    "iptal":     {"metin": "● İptal",         "fg": "#DC2626", "bg": "#FEE2E2"},
}


# Filtre combobox etiketleri → DB durum değerleri
# Doktor ve admin panellerinde "Durum" combobox'ı bu mapping üzerinden
# filtreleme yapar (DURUM_FILTRE_MAP.get(combo_text) → db durum değeri).
DURUM_FILTRE_MAP = {
    "Aktif":         "aktif",
    "Beklemede":     "beklemede",
    "Süresi Doldu":  "gecti",
    "İptal":         "iptal",
}

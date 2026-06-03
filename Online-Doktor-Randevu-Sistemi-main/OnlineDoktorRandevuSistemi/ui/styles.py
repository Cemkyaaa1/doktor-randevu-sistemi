"""
Kurumsal + modern sağlık platformu tema dosyası.
İki palette (light/dark) + build_stylesheet(colors) + ThemeManager singleton.

Geriye uyumluluk: MAIN_STYLE, TIME_SLOT_FREE/SELECTED/TAKEN, COLORS
isimleri korundu. MAIN_STYLE artık LIGHT_STYLE ile aynı string'i döner.
"""

# ============================================================
# PALETLER
# ============================================================
COLORS_LIGHT = {
    "bg":              "#F5F9F9",
    "bg_alt":          "#FAFCFC",
    "surface":         "#FFFFFF",
    "surface_alt":     "#FAFCFC",
    "border":          "#E1E8ED",
    "border_soft":     "#EEF3F4",
    "text":            "#0B1F2A",
    "text_soft":       "#1E293B",
    "text_muted":      "#64748B",
    "text_light":      "#94A3B8",
    "primary":         "#0A9396",
    "primary_dark":    "#005F73",
    "primary_soft":    "#E8F5F4",
    "primary_hover":   "#078082",
    "primary_pressed": "#005F73",
    "primary_light":   "#94D2BD",
    "success":         "#10B981",
    "success_soft":    "#D1FAE5",
    "danger":          "#EF4444",
    "danger_soft":     "#FEE2E2",
    "warning":         "#F59E0B",
    "warning_soft":    "#FEF3C7",
    "scroll_handle":   "#CDE4E1",
    "scroll_hover":    "#94D2BD",
    # Tab
    "tab_bg":          "#F1F5F9",
    "tab_text":        "#64748B",
    # Table
    "table_hdr_bg":    "#F8FBFB",
    "table_hdr_text":  "#005F73",
    "table_row_hover": "#F5F9F9",
    # Selection
    "selection_bg":    "#E8F5F4",
    "selection_text":  "#005F73",
    # Navbar / topbar
    "topbar_bg":       "#FFFFFF",
    "topbar_border":   "#E1E8ED",
    "topbar_sub":      "#94A3B8",
    # Landing hero gradient (soft teal → white)
    "hero_a":          "#E8F5F4",
    "hero_b":          "#F0F8F7",
    "hero_c":          "#F5F9F9",
    # Landing doktorlar bölümü alt zemin
    "section_alt":     "#FAFCFC",
    # Durum pill badge renkleri (fg=text, bg=pill zemin)
    "badge_aktif_fg":      "#059669", "badge_aktif_bg":      "#D1FAE5",
    "badge_beklemede_fg":  "#B45309", "badge_beklemede_bg":  "#FEF3C7",
    "badge_gecti_fg":      "#64748B", "badge_gecti_bg":      "#F1F5F9",
    "badge_iptal_fg":      "#DC2626", "badge_iptal_bg":      "#FEE2E2",
}

COLORS_DARK = {
    "bg":              "#0F1C24",
    "bg_alt":          "#132028",
    "surface":         "#1A2B35",
    "surface_alt":     "#223240",
    "border":          "#2A3F4C",
    "border_soft":     "#223240",
    "text":            "#E2E8F0",
    "text_soft":       "#CBD5E1",
    "text_muted":      "#94A3B8",
    "text_light":      "#64748B",
    "primary":         "#14B8BC",
    "primary_dark":    "#0A9396",
    "primary_soft":    "#0F3A3D",
    "primary_hover":   "#2DD4D8",
    "primary_pressed": "#0A9396",
    "primary_light":   "#5EEAD4",
    "success":         "#34D399",
    "success_soft":    "#064E3B",
    "danger":          "#F87171",
    "danger_soft":     "#7F1D1D",
    "warning":         "#FBBF24",
    "warning_soft":    "#78350F",
    "scroll_handle":   "#334155",
    "scroll_hover":    "#475569",
    "tab_bg":          "#1E2B36",
    "tab_text":        "#94A3B8",
    "table_hdr_bg":    "#132028",
    "table_hdr_text":  "#5EEAD4",
    "table_row_hover": "#223240",
    "selection_bg":    "#0F3A3D",
    "selection_text":  "#5EEAD4",
    "topbar_bg":       "#132028",
    "topbar_border":   "#2A3F4C",
    "topbar_sub":      "#64748B",
    # Landing hero gradient (koyu ton geçişi)
    "hero_a":          "#1B2E39",
    "hero_b":          "#152028",
    "hero_c":          "#0F1C24",
    # Landing doktorlar bölümü alt zemin (bg_alt'tan biraz farklı)
    "section_alt":     "#132028",
    # Durum pill badge renkleri (dark — vivid fg, dark tinted bg)
    "badge_aktif_fg":      "#6EE7B7", "badge_aktif_bg":      "#064E3B",
    "badge_beklemede_fg":  "#FCD34D", "badge_beklemede_bg":  "#78350F",
    "badge_gecti_fg":      "#CBD5E1", "badge_gecti_bg":      "#334155",
    "badge_iptal_fg":      "#FCA5A5", "badge_iptal_bg":      "#7F1D1D",
}

# Geriye uyumluluk
COLORS = COLORS_LIGHT


# ============================================================
# TIME SLOT STYLES (tema farkı minimum; ileride gerekirse build'ler)
# ============================================================
def _time_slot_styles(c):
    return {
        "free": f"""
            QPushButton {{
                background-color: {c['surface']};
                color: {c['primary']};
                border: 1.5px solid {c['primary']};
                border-radius: 8px;
                padding: 8px 10px;
                font-weight: 600;
                min-width: 74px;
                min-height: 18px;
            }}
            QPushButton:hover {{ background-color: {c['primary_soft']}; }}
        """,
        "selected": f"""
            QPushButton {{
                background-color: {c['primary']};
                color: white;
                border: 1.5px solid {c['primary']};
                border-radius: 8px;
                padding: 8px 10px;
                font-weight: 700;
                min-width: 74px;
                min-height: 18px;
            }}
        """,
        "taken": f"""
            QPushButton {{
                background-color: {c['bg_alt']};
                color: {c['text_light']};
                border: 1.5px solid {c['border']};
                border-radius: 8px;
                padding: 8px 10px;
                font-weight: 500;
                min-width: 74px;
                min-height: 18px;
            }}
        """,
    }


# Modül yüklendiğinde ilk değerler light temayla set edilir.
_slot_light = _time_slot_styles(COLORS_LIGHT)
TIME_SLOT_FREE     = _slot_light["free"]
TIME_SLOT_SELECTED = _slot_light["selected"]
TIME_SLOT_TAKEN    = _slot_light["taken"]


# ============================================================
# STYLESHEET BUILDER
# ============================================================
def build_stylesheet(c):
    """Verilen palette'dan tam app-level QSS string'i üretir."""
    return f"""
/* ---------- GENEL ---------- */
QWidget {{
    color: {c['text']};
    font-family: 'Segoe UI', 'Inter', Arial, sans-serif;
    font-size: 13px;
}}
QMainWindow, QDialog {{ background-color: {c['bg']}; }}
QLabel {{ background: transparent; color: {c['text']}; }}

/* ---------- KARTLAR ---------- */
QFrame#card {{
    background-color: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 14px;
}}
QFrame#softCard {{
    background-color: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 18px;
}}
QFrame#softCard:hover {{
    border: 1.5px solid {c['primary']};
}}
QFrame#primaryCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {c['primary']}, stop:1 {c['primary_dark']});
    border: none;
    border-radius: 18px;
}}

/* ---------- BUTONLAR ---------- */
QPushButton {{
    background-color: {c['primary']};
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 22px;
    font-weight: 600;
    font-size: 13px;
    min-height: 20px;
}}
QPushButton:hover    {{ background-color: {c['primary_hover']}; }}
QPushButton:pressed  {{ background-color: {c['primary_pressed']}; }}
QPushButton:disabled {{ background-color: #B8D9D8; color: #EFF7F6; }}

QPushButton#secondary {{
    background-color: {c['surface']};
    color: {c['primary']};
    border: 1.5px solid {c['primary']};
}}
QPushButton#secondary:hover  {{ background-color: {c['primary_soft']}; }}
QPushButton#secondary:pressed{{ background-color: {c['primary_soft']}; }}

QPushButton#danger {{ background-color: {c['danger']}; color: white; }}
QPushButton#danger:hover {{ background-color: #DC2626; }}

QPushButton#ghost {{
    background: transparent;
    color: {c['primary']};
    border: none;
    font-weight: 600;
    padding: 8px 12px;
}}
QPushButton#ghost:hover {{ background-color: {c['primary_soft']}; }}

QPushButton#cta {{
    background-color: {c['primary']};
    color: white;
    border: none;
    border-radius: 28px;
    padding: 0 40px;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.3px;
    min-height: 52px;
}}
QPushButton#cta:hover   {{ background-color: {c['primary_hover']}; }}
QPushButton#cta:pressed {{ background-color: {c['primary_pressed']}; }}

QPushButton#ctaSecondary {{
    background-color: {c['surface']};
    color: {c['primary_dark']};
    border: 1.5px solid {c['primary']};
    border-radius: 28px;
    padding: 0 34px;
    font-size: 15px;
    font-weight: 700;
    min-height: 52px;
}}
QPushButton#ctaSecondary:hover  {{ background-color: {c['primary_soft']}; }}

QPushButton#navlink {{
    background: transparent;
    color: {c['text_muted']};
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
    min-height: 14px;
}}
QPushButton#navlink:hover {{
    color: {c['primary']};
    background: {c['primary_soft']};
}}

QPushButton#primaryLg {{
    background-color: {c['primary']};
    color: white;
    border: none;
    border-radius: 12px;
    padding: 14px 22px;
    font-size: 14px;
    font-weight: 700;
    min-height: 24px;
}}
QPushButton#primaryLg:hover   {{ background-color: {c['primary_hover']}; }}
QPushButton#primaryLg:pressed {{ background-color: {c['primary_pressed']}; }}

/* Tema geçiş butonu */
QPushButton#themeToggle {{
    background: {c['primary_soft']};
    color: {c['primary']};
    border: 1.5px solid {c['border']};
    border-radius: 20px;
    padding: 0 14px;
    font-size: 16px;
    font-weight: 800;
    min-height: 36px;
}}
QPushButton#themeToggle:hover {{
    background: {c['primary_soft']};
    border: 1.5px solid {c['primary']};
    color: {c['primary']};
}}

/* Badge (rozet) */
QLabel#badge {{
    background: {c['primary_soft']};
    color: {c['primary_dark']};
    padding: 5px 12px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}}

/* ---------- FORM ELEMANLARI ---------- */
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background-color: {c['surface']};
    border: 1.5px solid {c['border']};
    border-radius: 10px;
    padding: 11px 14px;
    font-size: 13px;
    color: {c['text']};
    min-height: 20px;
    selection-background-color: {c['primary']};
    selection-color: white;
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border: 1.5px solid {c['primary']};
    background-color: {c['surface_alt']};
}}
QLineEdit::placeholder {{ color: {c['text_light']}; }}
QLineEdit:disabled, QComboBox:disabled {{
    background-color: {c['bg_alt']};
    color: {c['text_light']};
}}

QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {c['text_muted']};
    margin-right: 10px;
}}
QComboBox QAbstractItemView {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    selection-background-color: {c['primary']};
    selection-color: white;
    color: {c['text']};
    padding: 4px;
    outline: 0;
}}

QDateEdit::drop-down {{ border: none; width: 26px; }}
QDateEdit::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {c['text_muted']};
    margin-right: 10px;
}}

/* ---------- TABLO ---------- */
QTableWidget, QTableView {{
    background-color: {c['surface']};
    alternate-background-color: {c['bg_alt']};
    border: 1px solid {c['border']};
    border-radius: 12px;
    gridline-color: {c['border_soft']};
    selection-background-color: {c['selection_bg']};
    selection-color: {c['selection_text']};
    color: {c['text']};
    font-size: 13px;
    outline: 0;
}}
QTableWidget::item, QTableView::item {{
    color: {c['text']};
    padding: 12px 14px;
    border: none;
}}
QTableWidget::item:selected, QTableView::item:selected {{
    background: {c['selection_bg']};
    color: {c['selection_text']};
}}
QTableWidget::item:hover, QTableView::item:hover {{
    background: {c['table_row_hover']};
}}
QTableWidget::item:focus, QTableView::item:focus {{
    background: {c['selection_bg']};
    color: {c['selection_text']};
    outline: 0;
}}

QHeaderView::section {{
    background-color: {c['table_hdr_bg']};
    color: {c['table_hdr_text']};
    padding: 14px 14px;
    border: none;
    border-bottom: 2px solid {c['primary']};
    font-weight: 800;
    font-size: 11px;
    letter-spacing: 0.4px;
}}
QHeaderView::section:first {{ border-top-left-radius: 12px; }}
QHeaderView::section:last  {{ border-top-right-radius: 12px; }}

QTableCornerButton::section {{
    background: {c['table_hdr_bg']};
    border: none;
    border-bottom: 2px solid {c['primary']};
}}

/* ---------- SEKMELER ---------- */
QTabWidget::pane {{
    border: 1px solid {c['border']};
    border-radius: 12px;
    background: {c['surface']};
    top: -1px;
}}
QTabBar::tab {{
    background: {c['tab_bg']};
    color: {c['tab_text']};
    padding: 12px 22px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    font-weight: 600;
    font-size: 12px;
    margin-right: 3px;
    min-width: 80px;
}}
QTabBar::tab:selected {{
    background: {c['surface']};
    color: {c['primary']};
    border-bottom: 3px solid {c['primary']};
}}
QTabBar::tab:hover:!selected {{ color: {c['primary']}; }}

/* ---------- TAKVİM ---------- */
QCalendarWidget {{
    background: {c['surface']};
}}
QCalendarWidget QWidget {{ alternate-background-color: {c['bg_alt']}; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{
    background: {c['bg']};
    border-bottom: 1px solid {c['border_soft']};
    min-height: 44px;
}}
QCalendarWidget QToolButton {{
    background: {c['primary']};
    color: white;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 700;
    font-size: 12px;
    margin: 6px 4px;
    min-width: 96px;
}}
QCalendarWidget QToolButton:hover   {{ background: {c['primary_hover']}; }}
QCalendarWidget QToolButton:pressed {{ background: {c['primary_pressed']}; }}
QCalendarWidget QToolButton::menu-indicator {{ image: none; }}
QCalendarWidget QSpinBox {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 6px;
    padding: 3px 6px;
    color: {c['text']};
    font-weight: 700;
}}
QCalendarWidget QMenu {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    padding: 4px;
    color: {c['text']};
}}
QCalendarWidget QHeaderView::section {{
    background: {c['table_hdr_bg']};
    color: {c['table_hdr_text']};
    border: none;
    padding: 10px 4px;
    font-weight: 800;
    font-size: 11px;
    letter-spacing: 0.4px;
}}
QCalendarWidget QAbstractItemView:enabled {{
    background: {c['surface']};
    color: {c['text']};
    selection-background-color: {c['primary']};
    selection-color: white;
    outline: 0;
    font-size: 13px;
    padding: 2px;
}}
QCalendarWidget QAbstractItemView:disabled {{ color: {c['text_light']}; }}

/* ---------- SCROLLBAR ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 12px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {c['scroll_handle']};
    border-radius: 6px;
    min-height: 40px;
}}
QScrollBar::handle:vertical:hover {{ background: {c['scroll_hover']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ border: none; background: none; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QScrollBar:horizontal {{
    background: transparent;
    height: 12px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {c['scroll_handle']};
    border-radius: 6px;
    min-width: 40px;
}}
QScrollBar::handle:horizontal:hover {{ background: {c['scroll_hover']}; }}

/* ---------- MESAJ KUTULARI ---------- */
QMessageBox {{ background-color: {c['surface']}; }}
QMessageBox QLabel {{ color: {c['text']}; font-size: 13px; }}
QMessageBox QPushButton {{ min-width: 96px; }}

/* ---------- TOOLTIP ---------- */
QToolTip {{
    background: {c['text']};
    color: {c['surface']};
    border: none;
    padding: 6px 10px;
    border-radius: 6px;
}}

/* ---------- TEMA-DUYARLI KONTEYNERLAR ---------- */
QScrollArea {{ border: none; background: {c['bg']}; }}

QWidget#hastaKok, QWidget#hastaIcerik {{ background: {c['bg']}; }}
QFrame#hastaTopBar {{
    background: {c['topbar_bg']};
    border-bottom: 1px solid {c['topbar_border']};
}}
QFrame#profKart {{
    background: {c['bg_alt']};
    border: 1px solid {c['border']};
    border-radius: 14px;
}}
QFrame#profKart:hover {{ border: 1.5px solid {c['primary']}; }}

QWidget#doktorIcerik {{ background: {c['bg']}; }}
QWidget#adminSag {{ background: {c['bg']}; }}

QWidget#landingKok, QWidget#landingIcerik {{ background: {c['surface']}; }}
QFrame#navbar {{
    background: {c['surface']};
    border-bottom: 1px solid {c['border']};
}}

/* Landing section konteynerları */
QFrame#hero {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {c['hero_a']}, stop:0.55 {c['hero_b']}, stop:1 {c['hero_c']});
    border-bottom: 1px solid {c['border_soft']};
}}
QFrame#istFrame {{ background: {c['surface']}; }}
QFrame#hizmetlerBolum {{ background: {c['surface']}; }}
QFrame#doktorlarBolum {{
    background: {c['section_alt']};
    border-top: 1px solid {c['border']};
    border-bottom: 1px solid {c['border']};
}}
QFrame#avantajlarBolum {{ background: {c['surface']}; }}

/* Landing başlık/alt metin sınıfları */
QLabel#heroTitle     {{ color: {c['text']};        font-weight: 800; }}
QLabel#heroSubtitle  {{ color: {c['text_muted']};  }}
QLabel#sectionTitle  {{ color: {c['text']};        font-weight: 800; }}
QLabel#sectionSub    {{ color: {c['text_muted']};  }}

QFrame#filterBar {{
    background: {c['bg']};
    border: 1px solid {c['border_soft']};
    border-radius: 14px;
}}

/* Stat mini kartı */
QFrame#statMini {{
    background: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 16px;
}}
QFrame#statMini:hover {{ border: 1.5px solid {c['primary']}; }}

/* Doktor kartı */
QFrame#doktorKart {{
    background: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 18px;
}}
QFrame#doktorKart:hover {{
    border: 1.5px solid {c['primary']};
    background: {c['surface_alt']};
}}

/* Empty state */
QFrame#emptyState {{
    background: {c['bg_alt']};
    border: 1.5px dashed {c['border']};
    border-radius: 16px;
}}

/* Randevu modal detay kartı */
QFrame#detayKart {{
    background: {c['primary_soft']};
    border: 1.5px solid {c['primary_light']};
    border-radius: 16px;
}}
QFrame#saatHost {{
    background: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 14px;
}}

/* Takvim yan panel */
QFrame#takvimYan, QFrame#doktorTakvimYan {{
    background: {c['bg_alt']};
    border: 1px solid {c['border_soft']};
    border-radius: 14px;
}}
QFrame#takvimRow {{
    background: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 10px;
}}

/* Tema-duyarlı etiket sınıfları (objectName bazlı) */
QLabel#brandText     {{ color: {c['primary']};       font-weight: 800; }}
QLabel#brandSub      {{ color: {c['topbar_sub']};    }}
QLabel#profileName   {{ color: {c['text']};          font-weight: 800; }}
QLabel#cardTitle     {{ color: {c['text']};          font-weight: 800; }}
QLabel#cardSubtitle  {{ color: {c['text_muted']};    }}
QLabel#labelKey      {{ color: {c['text_light']};    font-weight: 800; letter-spacing: 0.5px; }}
QLabel#labelValue    {{ color: {c['text']};          font-weight: 700; }}
QLabel#statDeger     {{ color: {c['text']};          font-weight: 800; }}

/* Uzmanlık pill'i (DoktorKarti) */
QLabel#specialtyBadge {{
    background: {c['primary_soft']};
    color: {c['primary']};
    padding: 3px 10px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 700;
}}

/* Sadece Müsaitler toggle pill butonu — tema-duyarlı */
QPushButton#musaitToggle {{
    background: {c['surface']};
    color: {c['text_muted']};
    border: 1.5px solid {c['border']};
    border-radius: 20px;
    padding: 0 18px;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 0.3px;
}}
QPushButton#musaitToggle:hover {{
    border: 1.5px solid {c['primary']};
    color: {c['primary']};
}}
QPushButton#musaitToggle:checked {{
    background: {c['badge_aktif_bg']};
    color: {c['badge_aktif_fg']};
    border: 1.5px solid {c['success']};
}}

/* Loading overlay merkez kartı */
QFrame#loadingCard {{
    background: {c['surface']};
    border: 1px solid {c['border_soft']};
    border-radius: 18px;
}}
QLabel#loadingMsg {{ color: {c['text']}; }}

/* Durum pill badge'leri — tema-duyarlı */
QLabel#badgeAktif {{
    color: {c['badge_aktif_fg']};
    background: {c['badge_aktif_bg']};
    border-radius: 11px;
    font-size: 11px;
    font-weight: 800;
    padding: 5px 14px;
}}
QLabel#badgeBeklemede {{
    color: {c['badge_beklemede_fg']};
    background: {c['badge_beklemede_bg']};
    border-radius: 11px;
    font-size: 11px;
    font-weight: 800;
    padding: 5px 14px;
}}
QLabel#badgeGecti {{
    color: {c['badge_gecti_fg']};
    background: {c['badge_gecti_bg']};
    border-radius: 11px;
    font-size: 11px;
    font-weight: 800;
    padding: 5px 14px;
}}
QLabel#badgeIptal {{
    color: {c['badge_iptal_fg']};
    background: {c['badge_iptal_bg']};
    border-radius: 11px;
    font-size: 11px;
    font-weight: 800;
    padding: 5px 14px;
}}
"""


# ============================================================
# MODÜL-LEVEL STYLE EXPORT'LARI
# ============================================================
LIGHT_STYLE = build_stylesheet(COLORS_LIGHT)
DARK_STYLE  = build_stylesheet(COLORS_DARK)

# Geriye uyumluluk (eski kod app.setStyleSheet(MAIN_STYLE) çağırıyor)
MAIN_STYLE = LIGHT_STYLE


# ============================================================
# THEME MANAGER (singleton)
# ============================================================
from typing import Any, Callable, List, Optional


class ThemeManager:
    """
    Uygulama içi tema yöneticisi.
    - init(app, theme): ilk açılışta app stylesheet'ini + slot stillerini uygular
    - apply(theme): temayı değiştirir, tüm callback'leri tetikler
    - toggle(): light ↔ dark
    - current(): aktif tema ("light" veya "dark")
    - on_change(cb): tema değişince cb(theme) çağrılır
    """
    _app: Optional[Any] = None
    _current: str = "light"
    _callbacks: List[Callable[[str], None]] = []

    @classmethod
    def init(cls, app: Any, theme: str = "light") -> None:
        cls._app = app
        cls.apply(theme, persist=False)

    @classmethod
    def apply(cls, theme: str, persist: bool = True) -> None:
        if theme not in ("light", "dark"):
            theme = "light"
        cls._current = theme
        palette = COLORS_DARK if theme == "dark" else COLORS_LIGHT
        qss = DARK_STYLE if theme == "dark" else LIGHT_STYLE
        if cls._app is not None:
            cls._app.setStyleSheet(qss)

        # TIME_SLOT_* modül değişkenlerini güncelle — yeni butonlar buradan
        # stil alacak (mevcut butonlar bir sonraki _saatleri_yukle çağrısında
        # yeniden çizilince tema değişimini yansıtır).
        global TIME_SLOT_FREE, TIME_SLOT_SELECTED, TIME_SLOT_TAKEN, COLORS
        slots = _time_slot_styles(palette)
        TIME_SLOT_FREE     = slots["free"]
        TIME_SLOT_SELECTED = slots["selected"]
        TIME_SLOT_TAKEN    = slots["taken"]
        COLORS = palette

        # Callback'leri çalıştır
        for cb in list(cls._callbacks):
            try:
                cb(theme)
            except Exception:
                pass

        # Persist
        if persist:
            try:
                from utils.config import set_config
                set_config("theme", theme)
            except Exception:
                pass

    @classmethod
    def toggle(cls) -> None:
        cls.apply("dark" if cls._current == "light" else "light")

    @classmethod
    def current(cls) -> str:
        return cls._current

    @classmethod
    def on_change(cls, callback: Callable[[str], None]) -> None:
        """Callback signature: fn(theme_name: str) -> None."""
        if callback not in cls._callbacks:
            cls._callbacks.append(callback)

    @classmethod
    def off_change(cls, callback: Callable[[str], None]) -> None:
        if callback in cls._callbacks:
            cls._callbacks.remove(callback)

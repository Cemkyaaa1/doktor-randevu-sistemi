"""
Online Doktor Randevu Sistemi - Giriş Noktası
PySide6 + SQLite + OOP ile Kurumsal Hastane Randevu Uygulaması
"""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from PySide6.QtCore import QLocale

from database.db_manager import VeritabaniYoneticisi
from models.randevu_sistemi import RandevuSistemi
from ui.landing_window import LandingWindow
from ui.styles import ThemeManager
from utils.config import get_str


def main():
    # QLocale: tarih/saat/sayı formatları Türkçe (ör. "25 Nisan 2026")
    QLocale.setDefault(
        QLocale(QLocale.Language.Turkish, QLocale.Country.Turkey)
    )

    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))

    # Temayı config'ten yükle ve uygula (get_str → str döner)
    kayitli_tema = get_str("theme", "light")
    ThemeManager.init(app, kayitli_tema)

    # Veritabanı başlatma + tablo + örnek veri
    db = VeritabaniYoneticisi()
    db.olustur_tablolari()
    db.ornek_veri_ekle()

    # Sistem açılışında geçmiş (aktif/beklemede) randevuları 'gecti'ye çevir
    RandevuSistemi(db).gecmis_randevulari_guncelle()

    # Önce tanıtım (landing) ekranı açılır; buradan login'e geçilir
    pencere = LandingWindow(db)
    pencere.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

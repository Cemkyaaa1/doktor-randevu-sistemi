"""
Panel yönlendirme — aktif Session'a göre doğru paneli açar.

Kullanım (login'de başarılı auth sonrası):
    Session.login(hasta, Session.ROLE_HASTA)
    panel = panele_yonlendir(sistem, welcome_msg="Hoş geldin, Ata!")
    panel.showMaximized()

Panel instantiation'ları doğrudan UI kodundan değil, bu router üzerinden
yapılmalı ki rol doğrulaması tek noktadan geçsin.
"""
from typing import Any, Optional

from models.session import Session


def panele_yonlendir(sistem, welcome_msg: Optional[str] = None) -> Any:
    """
    Aktif Session'a göre doğru paneli oluşturup döner.

    - ROLE_HASTA  → HastaPanel(sistem, user, welcome_msg=...)
    - ROLE_DOKTOR → DoktorPanel(sistem, user)
    - ROLE_ADMIN  → AdminPanel(sistem)

    Session aktif değilse ValueError fırlatır. Panel'in kendi __init__'i
    ayrıca Session.require_role ile double-check yapar.
    """
    if not Session.is_authenticated():
        raise ValueError("Aktif oturum yok. Önce login yapılmalı.")

    role = Session.current_role()
    user = Session.current_user()

    # Geç import — ui ↔ models circular import'unu önlemek için
    if role == Session.ROLE_HASTA:
        from ui.hasta_panel import HastaPanel
        return HastaPanel(sistem, user, welcome_msg=welcome_msg)

    if role == Session.ROLE_DOKTOR:
        from ui.doktor_panel import DoktorPanel
        return DoktorPanel(sistem, user)

    if role == Session.ROLE_ADMIN:
        from ui.admin_panel import AdminPanel
        return AdminPanel(sistem)

    raise ValueError(f"Bilinmeyen rol: {role!r}")


def login_ekranina_don(db):
    """
    Merkezi 'çıkış → login'e dön' helper'ı. Session'ı temizler ve yeni
    bir LoginWindow döner (caller show() ile açmaktan sorumlu).
    """
    Session.logout()
    from ui.login_window import LoginWindow
    return LoginWindow(db)

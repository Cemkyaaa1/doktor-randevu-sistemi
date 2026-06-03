"""
Oturum (session) yönetimi — rol bazlı yönlendirme için merkezi state.

Panel instantiation'ları rasgele yapılmasın, router üzerinden gelsin diye
her panel __init__'inde Session.require_role(...) çağrılır.
Login formu başarılı auth sonrası Session.login(user, role) set eder.
Çıkış butonu Session.logout() çağırır.
"""
from typing import Any, Optional


class Session:
    """
    Uygulama ömründe tek instance gibi davranan class-level singleton.

    - current_user: Hasta / Doktor / dict({"kullanici_adi": "admin"}) / None
    - current_role: "hasta" | "doktor" | "admin" | None
    """

    ROLE_HASTA  = "hasta"
    ROLE_DOKTOR = "doktor"
    ROLE_ADMIN  = "admin"
    VALID_ROLES = (ROLE_HASTA, ROLE_DOKTOR, ROLE_ADMIN)

    _user: Optional[Any] = None
    _role: Optional[str] = None

    # ------------------------------------------------------------
    # Mutasyon
    # ------------------------------------------------------------
    @classmethod
    def login(cls, user: Any, role: str) -> None:
        """Oturum başlat. role geçersizse ValueError."""
        if role not in cls.VALID_ROLES:
            raise ValueError(
                f"Geçersiz rol: {role!r}. "
                f"Geçerli roller: {cls.VALID_ROLES}"
            )
        cls._user = user
        cls._role = role

    @classmethod
    def logout(cls) -> None:
        cls._user = None
        cls._role = None

    # ------------------------------------------------------------
    # Sorgu
    # ------------------------------------------------------------
    @classmethod
    def current_user(cls) -> Optional[Any]:
        return cls._user

    @classmethod
    def current_role(cls) -> Optional[str]:
        return cls._role

    @classmethod
    def is_authenticated(cls) -> bool:
        return cls._role is not None

    @classmethod
    def has_role(cls, role: str) -> bool:
        return cls._role == role

    # ------------------------------------------------------------
    # Guard
    # ------------------------------------------------------------
    @classmethod
    def require_role(cls, role: str) -> None:
        """
        Aktif rol eşleşmezse PermissionError fırlat.
        Panel __init__'lerinde çağrılır; rastgele panel açılmasını önler.
        """
        if cls._role is None:
            raise PermissionError(
                "Aktif oturum yok. Önce login yapmalısınız."
            )
        if cls._role != role:
            raise PermissionError(
                f"Bu ekrana erişim için '{role}' yetkisi gerekli. "
                f"Aktif rol: '{cls._role}'."
            )

"""
Basit JSON tabanlı kullanıcı ayarı deposu.
Tema seçimi vb. oturum dışı kalıcılık için.
Dosya: proje kökünde config.json
"""
import json
import os
from typing import Any, Dict, Optional

_PROJE_KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(_PROJE_KOK, "config.json")

_VARSAYILAN: Dict[str, Any] = {
    "theme": "light",
}


def _varsayilan_kopya() -> Dict[str, Any]:
    return dict(_VARSAYILAN)


def load_config() -> Dict[str, Any]:
    """config.json'u okur; yoksa veya bozuksa varsayılan döner."""
    if not os.path.exists(CONFIG_PATH):
        return _varsayilan_kopya()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return _varsayilan_kopya()
        birlesik = _varsayilan_kopya()
        birlesik.update(data)
        return birlesik
    except (OSError, json.JSONDecodeError):
        return _varsayilan_kopya()


def save_config(data: Dict[str, Any]) -> None:
    """Tüm dict'i yazar (best-effort; hata bastırılır)."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def get_config(key: str, default: Optional[Any] = None) -> Any:
    """Tek alanı döner. Tip garantili değil — çağıran taraf cast etmeli."""
    return load_config().get(key, default)


def get_str(key: str, default: str) -> str:
    """Yalnızca string değer garanti eden helper (tema vb. için)."""
    v = load_config().get(key, default)
    return v if isinstance(v, str) else default


def set_config(key: str, value: Any) -> None:
    data = load_config()
    data[key] = value
    save_config(data)

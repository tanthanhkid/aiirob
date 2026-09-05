"""Đọc khoá API. Không in khoá ra."""
import pathlib, plistlib

_ENV = pathlib.Path.home() / ".voicelab-keys.env"
_PLIST = pathlib.Path.home() / "OFFLINE_FILES/Code/IOS/VoiceDemo/VoiceLab/Resources/DefaultKeys.plist"


def load():
    out = {}
    if _ENV.exists():
        for line in _ENV.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() and v.strip():
                out[k.strip()] = v.strip().strip('"')
    if _PLIST.exists():
        p = plistlib.loads(_PLIST.read_bytes())
        out.setdefault("OPENAI_API_KEY", p.get("openai"))
        out.setdefault("OPENROUTER_API_KEY", p.get("openrouter"))
    return {"openai": out.get("OPENAI_API_KEY"), "google": out.get("GOOGLE_API_KEY"),
            "openrouter": out.get("OPENROUTER_API_KEY")}

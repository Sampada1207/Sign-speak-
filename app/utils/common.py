from pathlib import Path
import json

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
LEXICON_PATH = Path(__file__).resolve().parents[2] / "backend" / "data" / "lexicon.json"

def load_lexicon():
    if LEXICON_PATH.exists():
        return json.loads(LEXICON_PATH.read_text(encoding="utf-8"))
    return {}

def resolve_sign_media(gloss: str, lang: str = "ASL"):
    # find media file for a gloss; prefer MP4 then GIF
    lang_dir = ASSETS_DIR / "gifs" / lang.lower()
    for ext in (".mp4", ".gif"):
        p = lang_dir / f"{gloss.upper()}{ext}"
        if p.exists():
            return str(p)
    return None

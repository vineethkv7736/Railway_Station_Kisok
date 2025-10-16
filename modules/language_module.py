# modules/language_module.py
from googletrans import Translator
translator = Translator()

def ensure_english(text, detected_lang):
    """Translate text to English if spoken language was not English."""
    if detected_lang and detected_lang.lower().startswith("en"):
        return text
    return translator.translate(text, src=detected_lang or "auto", dest="en").text

def translate_to_target(text_en, target_lang):
    """Translate English output back to the target spoken language."""
    if not target_lang or target_lang.startswith("en"):
        return text_en
    return translator.translate(text_en, src="en", dest=target_lang).text
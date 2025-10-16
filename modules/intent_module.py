import re

def normalize_station_token(token: str) -> str:
    # If user spoke a full name, upstream LLM should pick code via DB; here we keep helper for quick regex
    return token.strip().upper()

def extract_train_number(text: str):
    m = re.search(r"\b\d{4,5}\b", text)
    return m.group(0) if m else None
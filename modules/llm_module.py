import os, json, requests
from typing import Dict, Any, List

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

SYSTEM_PROMPT = """You are a railway assistant.
You NEVER answer directly. 
Always choose the right tool.

Tools:
- trains_between(from_code, to_code, date?)
- train_schedule(train_number, station_code?)
- station_trains(station_code or name)   <-- NEW
- station_info(query)
- travel_from_here(to) 
- book_train(train_number?, train_name?, to_station?, date?)
- realtime_status(train_number, date?)
- knowledge(query)

Return JSON only, e.g.:
{"tool": "station_trains", "args": {"query": "Ernakulam"}, "say": "Let me check trains for Ernakulam."}
"""

def _chat(messages: List[Dict[str,str]]) -> str:
    payload = {"model": MODEL, "messages": messages, "stream": False}
    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]

def plan(user_en: str, memory_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    # Provide memory as context so LLM can resolve pronouns
    ctx = json.dumps(memory_snapshot, ensure_ascii=False)
    msg = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"CONTEXT: {ctx}\nUSER: {user_en}\nRespond ONLY with the JSON object."}
    ]
    out = _chat(msg).strip()
    # Be defensive: find first/last braces
    start, end = out.find("{"), out.rfind("}")
    out = out[start:end+1] if start != -1 and end != -1 else "{}"
    try:
        return json.loads(out)
    except Exception:
        return {"tool": "knowledge", "args": {"query": user_en}, "say": "Let me check that."}

def draft_reply(user_lang: str, result_en: str, memory_snapshot: Dict[str, Any]) -> str:
    """Make a more natural, human-like answer in English first; we’ll translate after."""
    msg = [
        {"role": "system", "content": "Be friendly, concise, and helpful. Avoid hallucinations."},
        {"role": "user", "content": f"Context: {json.dumps(memory_snapshot)}\nUse this factual result to answer naturally:\n{result_en}"}
    ]
    return _chat(msg)
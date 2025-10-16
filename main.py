from modules.speech_module import listen_and_detect_lang, speak
from modules.language_module import ensure_english, translate_to_target
from modules.db_module import get_trains_between, get_train_status, get_station_info,find_station_by_name,get_trains_at_station,resolve_station_query,get_trains_between_any
from modules.rag_module import rag
from modules.llm_module import plan, draft_reply
from modules.realtime_module import MockLiveProvider
from modules.context_module import SessionMemory, Environment, internet_available

import datetime

memory = SessionMemory()
env = Environment(kiosk_station_code="CNGR")  # set if kiosk is installed at a fixed station
rt = MockLiveProvider()  # swap to real provider later

def _run_tool(tool: str, args: dict) -> str:
    if tool == "station_info":
        q = args.get("query")
        rows = find_station_by_name(q)
        if rows:
            return f"Station results for '{q}': " + ", ".join([f"{r[0]} ({r[1]})" for r in rows])
        return f"No station found for {q}."

    if tool == "trains_between":
        from_code = args.get("from_code")
        to_code = args.get("to_code")

        # If user said "Kochi" → resolve to ERS/ERN
        if from_code and len(from_code) > 3:
            matches = find_station_by_name(from_code)
            if matches:
                from_code = matches[0][0]

        if to_code and len(to_code) > 3:
            matches = find_station_by_name(to_code)
            if matches:
                to_code = matches[0][0]

        trains = get_trains_between(from_code, to_code)
        if trains:
            return f"Trains from {from_code} to {to_code}: " + ", ".join([f"{t[0]} {t[1]}" for t in trains[:10]])
        return f"No trains found from {from_code} to {to_code}."
    
    if tool == "station_trains":
        q = args.get("query")
        matches = find_station_by_name(q)
        if not matches:
            return {"text": f"No station found for {q}.", "speech": f"No station found for {q}."}

        # Handle multiple stations with same name (e.g. Ernakulam Jn & Town)
        if len(matches) > 1:
            options = ", ".join([f"{m[1]} ({m[0]})" for m in matches])
            return {
                "text": f"Did you mean one of these stations: {options}?",
                "speech": f"Did you mean {options}?"
            }

        station_code, station_name = matches[0]
        trains = get_trains_at_station(station_code)

        if not trains:
            return {
                "text": f"No trains found stopping at {station_name} ({station_code}).",
                "speech": f"No trains found stopping at {station_name}."
            }

        # Full text output
        train_list_text = "\n".join([f"{t[0]} {t[1]} (Arr {t[2]} Dep {t[3]})" for t in trains])

        # Short speech summary
        total = len(trains)
        sample = ", ".join([t[1] for t in trains[:3]])  # top 3 names
        speech_summary = f"About {total} trains stop at {station_name}. For example, {sample}. Do you want me to list all of them?"

        return {
            "text": f"Trains stopping at {station_name} ({station_code}):\n{train_list_text}",
            "speech": speech_summary
        }
    if tool == "travel_from_here":
        dest_query = args.get("to")
        dest_matches = resolve_station_query(dest_query)

        if not dest_matches:
            return {
                "text": f"No station found for {dest_query}.",
                "speech": f"Sorry, I couldn’t find {dest_query}."
            }

        origin = env.kiosk_station_code or memory.last_from or None
        print(f"DEBUG: Using origin={origin}")   # debug print
        results = []

        for dest_code, dest_name in dest_matches:
            print(f"DEBUG: origin={origin}, dest_code={dest_code}")
            trains = get_trains_between_any(origin, dest_code)
            print(f"DEBUG: found {len(trains)} trains")
            if trains:
                train_names = ", ".join([f"{t[0]} {t[1]}" for t in trains[:5]])
                results.append(f"From {origin} to {dest_name} ({dest_code}): {train_names}")

        if results:
            speech_summary = f"I found trains from Chengannur to {dest_matches[0][1]}. For example, {results[0].split(':')[1].split(',')[0]}."

            # Live check (only first train for demo)
            if internet_available():
                first_train_no = trains[0][0]
                live = rt.get_live_status(first_train_no)
                if live and "On time" not in live["status"]:
                    speech_summary += f" Note: Live data says train {first_train_no} is {live['status']}."
            
            return {
                "text": "\n".join(results),
                "speech": speech_summary
            }

        return {
            "text": f"No trains found from Chengannur to {dest_query}.",
            "speech": f"Sorry, I couldn’t find any trains to {dest_query}."
        }
    if tool == "book_train":
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        train_no = args.get("train_number")
        train_name = args.get("train_name")
        dest_query = args.get("to_station")
        date = args.get("date") or today

        # Case 1: User gave a train number
        if train_no:
            return {
                "text": f"Booking link for train {train_no}: https://www.irctc.co.in/eticketing/loginHome.jsf",
                "speech": f"Train {train_no} can be booked online. Redirecting to booking page."
            }

        # Case 2: User gave a train name
        if train_name:
            # TODO: fuzzy match train_name → train_number
            return {
                "text": f"Booking link for {train_name}: https://www.irctc.co.in/eticketing/loginHome.jsf",
                "speech": f"{train_name} can be booked online."
            }

        # Case 3: User gave only a destination station
        if dest_query:
            matches = resolve_station_query(dest_query)
            if not matches:
                return {"text": f"No station found for {dest_query}.",
                        "speech": f"Sorry, I couldn’t find {dest_query}."}

            origin = env.kiosk_station_code
            results = []
            for dest_code, dest_name in matches:
                trains = get_trains_between_any(origin, dest_code, date_filter=date)
                if trains:
                    names = ", ".join([f"{t[0]} {t[1]}" for t in trains[:5]])
                    results.append(f"From {origin} to {dest_name} ({dest_code}): {names}")

            if results:
                return {"text": "\n".join(results),
                        "speech": f"I found trains from Chengannur to {dest_query} on {date}. For example, {results[0].split(':')[1].split(',')[0]}. Do you want me to book one of them?"}

            return {"text": f"No trains found to {dest_query} on {date}.",
                    "speech": f"Sorry, I couldn’t find trains to {dest_query} on {date}."}
    # After DB query result
    if internet_available():
        live = rt.get_live_status(trains[0][0])  # check first train as sample
        if live and "On time" not in live["status"]:
            speech_summary += f" Note: Live data says {trains[0][0]} is {live['status']}."

def loop_once():
    # 1) listen + language ID
    # user_text, user_lang = listen_and_detect_lang(max_seconds=6)
    # user_text="i need to go to kottayam"
    user_text=input("Ask me!!")
    user_lang="en"
    print(user_lang)
    if not user_text:
        return

    memory.lang = user_lang
    # 2) translate to English for planning
    user_en = ensure_english(user_text, user_lang)
    print(user_en)
    # 3) LLM plans which tool to call
    plan_obj = plan(user_en, memory_snapshot={
        "lang": memory.lang,
        "last_from": memory.last_from, "last_to": memory.last_to,
        "last_train": memory.last_train, "last_date": memory.last_date
    })
    tool = plan_obj.get("tool", "knowledge")
    args = plan_obj.get("args", {})
    # 4) run tool
    #result_en = _run_tool(tool, args)
    # # 5) human-like drafting by LLM, then translate back to user language
    # drafted_en = draft_reply(user_lang, result_en, memory_snapshot={
    #     "tool": tool, "args": args
    # })
    # reply = translate_to_target(drafted_en, user_lang)
    # memory.last_answer = drafted_en
    # memory.last_intent = tool

    result = _run_tool(tool, args)
    user_lang="ml"
    # Now result is dict with "text" and "speech"
    if isinstance(result, dict):
        text_reply = translate_to_target(result["text"], user_lang)
        speech_reply = translate_to_target(result["speech"], user_lang)
    else:
        text_reply = speech_reply = translate_to_target(str(result), user_lang)

    print("🤖:", text_reply)
    speak(speech_reply, lang=user_lang)

if __name__ == "__main__":
    print("Multilingual Railway Assistant (LLM + DB + RT mock). Say something…")
    try:
        while True:
            loop_once()
    except KeyboardInterrupt:
        print("\nGoodbye!")
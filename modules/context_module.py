# modules/context_module.py
import time
import socket

class SessionMemory:
    def __init__(self):
        self.reset()

    def reset(self):
        self.lang = "en"
        self.last_from = None
        self.last_to = None
        self.last_train = None
        self.last_date = None
        self.last_answer = None
        self.last_intent = None
        self.updated_at = time.time()

    def touch(self):
        self.updated_at = time.time()

def internet_available(timeout=0.5):
    try:
        socket.setdefaulttimeout(timeout)
        socket.create_connection(("1.1.1.1", 80))
        return True
    except Exception:
        return False

class Environment:
    def __init__(self, kiosk_station_code="CNGR"):  # default: Chengannur
        self.kiosk_station_code = kiosk_station_code

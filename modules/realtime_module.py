from typing import Optional, Dict

class RealTimeProvider:
    """Interface you can later back with NTES/IRCTC."""
    def get_live_status(self, train_number: str, date_iso: Optional[str]=None) -> Optional[Dict]:
        raise NotImplementedError

class MockLiveProvider(RealTimeProvider):
    def get_live_status(self, train_number: str, date_iso: Optional[str]=None):
        # Demo mock: pretend every train is on time except ones ending with '9'
        status = "On time" if not train_number.endswith("9") else "Delayed 15 min"
        return {
            "train_number": train_number,
            "date": date_iso,
            "status": status,
            "last_updated": "just now"
        }

class LiveIRCTCProvider(RealTimeProvider):
    def get_live_status(self, train_number: str, date_iso: Optional[str]=None):
        # Example placeholder — you’d replace with IRCTC/NTES API
        try:
            url = f"https://indianrailapi.com/api/v2/livetrainstatus/train/{train_number}/date/{date_iso}"
            # NOTE: Replace with real API key, handle JSON properly
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                data = r.json()
                return {
                    "train_number": train_number,
                    "status": data.get("CurrentStatus", "Unknown"),
                    "last_updated": data.get("LastUpdated", "Unknown")
                }
        except Exception:
            return None
        return None
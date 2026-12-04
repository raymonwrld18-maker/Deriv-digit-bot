
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from websocket import create_connection

URL = "wss://api.derivws.com/trading/v1/options/ws/public"
SYMBOL = "1HZ100V"
SAMPLE_SIZE = 500

def last_digit(price):
    text = str(price)
    return int(text[-1])

def main():
    ws = create_connection(URL, timeout=25)
    try:
        request = {
            "ticks_history": SYMBOL,
            "count": SAMPLE_SIZE * 2,
            "end": "latest",
            "style": "ticks",
            "req_id": 1
        }
        ws.send(json.dumps(request))

        while True:
            response = json.loads(ws.recv())

            if response.get("error"):
                raise RuntimeError(response["error"].get("message", "Deriv API error"))

            if response.get("msg_type") == "history":
                break

        prices = response["history"]["prices"]

        if len(prices) < SAMPLE_SIZE * 2:
            raise RuntimeError("Not enough historical ticks received")

        training = [last_digit(p) for p in prices[:SAMPLE_SIZE]]
        testing = [last_digit(p) for p in prices[SAMPLE_SIZE:]]

        counts = [training.count(d) for d in range(10)]
        candidate = max(range(10), key=lambda d: counts[d])

        hits = testing.count(candidate)
        total = len(testing)

        digits = [
            {
                "digit": d,
                "count": counts[d],
                "frequency": round(counts[d] / len(training) * 100, 2)
            }
            for d in range(10)
        ]

        data = {
            "updated": datetime.now(timezone.utc).isoformat(),
            "symbol": SYMBOL,
            "training_ticks": len(training),
            "leader": candidate,
            "digits": digits,
            "test": {
                "candidate": candidate,
                "hits": hits,
                "total": total,
                "rate": round(hits / total * 100, 2)
            }
        }

        with open("data.json", "w") as file:
            json.dump(data, file, indent=2)

        print("Digit analysis saved successfully.")
        print("Candidate:", candidate)
        print("Forward MATCH test:", hits, "/", total)

    finally:
        ws.close()

if __name__ == "__main__":
    main()
  

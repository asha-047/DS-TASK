# client.py
"""
Client:
- Has 20 roll numbers
- Auto-submits all rolls together after TIMER seconds (TIMER default small for demo)
- Then polls processor.all_submitted() until true, then exits
"""

import time
import xmlrpc.client

PROCESSOR_URL = "http://127.0.0.1:9100/"
processor = xmlrpc.client.ServerProxy(PROCESSOR_URL, allow_none=True)

ROLL_NUMBERS = [f"Roll{str(i).zfill(2)}" for i in range(1, 21)]
TIMER = 10   # seconds for quick demo; set to 120 for 2 minutes

def main():
    print(f"[Client] Auto-submission timer = {TIMER} seconds. Waiting...", flush=True)
    time.sleep(TIMER)
    print("[Client] Timer ended. Auto-submitting all rolls together...", flush=True)

    for roll in ROLL_NUMBERS:
        try:
            # answers can be anything; main doesn't use them in this demo beyond flow
            resp = processor.submit_exam(roll, {"Q1": "A", "Q2": "B"})
            print(f"[Client] Submitted {roll} -> server responded: {resp}", flush=True)
        except Exception as e:
            print(f"[Client] Error submitting {roll}: {e}", flush=True)

    print("[Client] Waiting for processor to confirm all submissions processed...", flush=True)
    while True:
        try:
            done = processor.all_submitted()
            if done:
                print("[Client] ✅ All submissions processed by processors (main+backup).", flush=True)
                break
        except Exception as e:
            print(f"[Client] Error polling processor: {e}", flush=True)
        time.sleep(1)

if __name__ == "__main__":
    main()

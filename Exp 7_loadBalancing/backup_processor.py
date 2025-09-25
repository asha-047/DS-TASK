# backup_processor.py
"""
Backup Processor:
- Receives a bulk list of rolls from main via handle_bulk_submission(roll_list, answers)
- Processes them (simulated), then calls main.update_from_backup_bulk(roll_list) once (collective OK)
- Retries the callback a few times if the main processor is temporarily unavailable
"""

from xmlrpc.server import SimpleXMLRPCServer
import xmlrpc.client
import threading
import time

HOST = "127.0.0.1"
PORT = 9200
MAIN_URL = "http://192.168.7.223:9100/"
BUFFER_CAPACITY = 10
CALLBACK_RETRIES = 5
CALLBACK_RETRY_DELAY = 1.0  # seconds

lock = threading.Lock()
buffer = []
main_proxy = None

def _ensure_main_proxy():
    global main_proxy
    if main_proxy is None:
        try:
            main_proxy = xmlrpc.client.ServerProxy(MAIN_URL, allow_none=True)
        except Exception:
            main_proxy = None

def handle_bulk_submission(roll_list, answers):
    """
    Called by the main processor when migrating a bulk of rolls.
    We will:
      - Accept them into our local buffer (if capacity allows)
      - Process each (simulate work)
      - After processing all, call main.update_from_backup_bulk(roll_list) once
    """
    with lock:
        # check capacity
        if len(buffer) + len(roll_list) > BUFFER_CAPACITY:
            print(f"[Backup] ❌ Not enough space to accept {len(roll_list)} rolls. buffer={len(buffer)}", flush=True)
            return False

        buffer.extend(roll_list)
        print(f"[Backup] Received {len(roll_list)} rolls to process: {roll_list}", flush=True)

    # Simulate processing each roll (we simulate small delay)
    for r in roll_list:
        # simulate handling time
        time.sleep(0.05)   # very small to speed demo; increase to simulate heavier load
        print(f"[Backup] Processed {r} -> marked submitted (local).", flush=True)

    # Attempt collective callback to main processor
    _ensure_main_proxy()
    attempt = 0
    success = False
    while attempt < CALLBACK_RETRIES and not success:
        attempt += 1
        try:
            print(f"[Backup] Sending collective OK back to main (attempt {attempt}) ...", flush=True)
            resp = main_proxy.update_from_backup_bulk(list(roll_list))
            print(f"[Backup] Callback response from main: {resp}", flush=True)
            success = True
        except Exception as e:
            print(f"[Backup] Callback attempt {attempt} failed: {e}", flush=True)
            time.sleep(CALLBACK_RETRY_DELAY)

    if not success:
        # If callback permanently failed, we keep the info so an operator could retry.
        print("[Backup] ❌ Could not notify main after retries. Will keep the batch locally.", flush=True)
        # Optionally: keep list somewhere, or try again later. For demo we'll consider failure fatal.
        return False

    # On success, remove processed rolls from local buffer
    with lock:
        for r in roll_list:
            if r in buffer:
                buffer.remove(r)
    print(f"[Backup] ✅ Completed batch and main notified. Cleared {len(roll_list)} rolls from local buffer.", flush=True)
    return True

def run_server():
    server = SimpleXMLRPCServer((HOST, PORT), allow_none=True, logRequests=False)
    server.register_function(handle_bulk_submission, "handle_bulk_submission")
    print(f"[Backup] Running at {HOST}:{PORT} (buffer_capacity={BUFFER_CAPACITY})", flush=True)
    server.serve_forever()

if __name__ == "__main__":
    run_server()

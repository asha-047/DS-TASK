# processor.py
"""
Processor (MAIN)
- Threaded XML-RPC server (accepts callbacks from backup while serving clients)
- capacity = 4 (concurrent direct processed)
- buffer_capacity = 10
- when buffer >= 80% (i.e., 8) migrate the buffered rolls in one bulk to backup
- accepts submit_exam(roll, answers)
- accepts update_from_backup_bulk(roll_list) called by backup when it finishes its batch
- all_submitted() indicates whether all rolls have been marked submitted
"""

from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
import xmlrpc.client
import threading
import time
from collections import deque

HOST = "0.0.0.0"          # bind to all interfaces so callbacks work reliably
PORT = 9100
BACKUP_URL = "http://127.0.0.1:9200/"

CAPACITY = 4
BUFFER_CAPACITY = 10
ROLL_NUMBERS = [f"Roll{str(i).zfill(2)}" for i in range(1, 21)]
TOTAL_ROLLS = len(ROLL_NUMBERS)
MIGRATE_THRESHOLD = 0.8  # 80%

class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass

lock = threading.Lock()
processed = {}        # map roll -> "main" or "backup"
buffer = deque()      # buffered rolls waiting or for migration
backup_proxy = None

def _ensure_backup_proxy():
    global backup_proxy
    if backup_proxy is None:
        try:
            backup_proxy = xmlrpc.client.ServerProxy(BACKUP_URL, allow_none=True)
        except Exception:
            backup_proxy = None

def submit_exam(roll, answers):
    """
    Called by client to submit a roll.
    This function should be quick and thread-safe.
    """
    with lock:
        if roll in processed:
            print(f"[Processor] (submit_exam) {roll} already processed; ignoring.", flush=True)
            return "OK"

        # If main processing capacity not full, handle directly
        main_handled_count = sum(1 for v in processed.values() if v == "main")
        if main_handled_count < CAPACITY:
            processed[roll] = "main"
            print(f"[Processor] Directly processed {roll} (main).", flush=True)
        else:
            # Buffer if there's space
            if len(buffer) < BUFFER_CAPACITY:
                buffer.append(roll)
                print(f"[Processor] Buffered {roll} (buffer size={len(buffer)}/{BUFFER_CAPACITY}).", flush=True)
                # If threshold reached, migrate current buffer to backup
                if len(buffer) >= int(BUFFER_CAPACITY * MIGRATE_THRESHOLD):
                    # Migrate snapshot
                    to_migrate = []
                    while buffer:
                        to_migrate.append(buffer.popleft())
                    print(f"[Processor] ⚠ Buffer >=80% — migrating {len(to_migrate)} rolls to backup: {to_migrate}", flush=True)
                    # Call backup in a separate thread (don't block request handlers)
                    threading.Thread(target=_migrate_to_backup, args=(to_migrate, answers), daemon=True).start()
            else:
                # Buffer full — this shouldn't happen often; drop or reject
                print(f"[Processor] ❌ Buffer full! Rejecting {roll}.", flush=True)
    return "OK"

def _migrate_to_backup(roll_list, answers):
    """
    Send a bulk migration request to backup processor.
    The backup will process and then call back update_from_backup_bulk on this server.
    """
    _ensure_backup_proxy()
    if backup_proxy is None:
        print("[Processor] ❌ No backup proxy available. Cannot migrate.", flush=True)
        return False

    try:
        print(f"[Processor] Sending bulk to backup: {roll_list}", flush=True)
        # call backup.handle_bulk_submission(roll_list, answers)
        resp = backup_proxy.handle_bulk_submission(roll_list, answers)
        print(f"[Processor] Backup handle_bulk_submission returned: {resp}", flush=True)
        return True
    except Exception as e:
        print(f"[Processor] ❌ Error contacting backup: {e}", flush=True)
        # On failure, put them back into buffer (with lock)
        with lock:
            for r in roll_list:
                if r not in processed and r not in buffer:
                    buffer.appendleft(r)  # push back to front so they'll be retried soon
            print(f"[Processor] Re-queued migrated rolls back into buffer: {list(buffer)}", flush=True)
        return False

def update_from_backup_bulk(roll_list):
    """
    Called by backup processor once it has processed its batch.
    This is the collective OK callback: mark all rolls as processed via backup.
    """
    with lock:
        newly = []
        for r in roll_list:
            if r not in processed:
                processed[r] = "backup"
                newly.append(r)
        print(f"[Processor] ✅ Received collective OK from backup for {len(newly)} rolls: {newly}", flush=True)

        # If after marking these we can also drain buffer into main processing (if capacity allows)
        _drain_buffer_to_main()
    # Optionally return something
    return True

def _drain_buffer_to_main():
    """
    If main has spare capacity, pop from buffer and mark as main-processed.
    """
    main_handled_count = sum(1 for v in processed.values() if v == "main")
    while buffer and main_handled_count < CAPACITY:
        r = buffer.popleft()
        if r not in processed:
            processed[r] = "main"
            main_handled_count += 1
            print(f"[Processor] Drained {r} from buffer -> main processed.", flush=True)

def all_submitted():
    with lock:
        done = len(processed) == TOTAL_ROLLS
        if done:
            # print a final summary once
            main_count = sum(1 for v in processed.values() if v == "main")
            backup_count = sum(1 for v in processed.values() if v == "backup")
            print("\n[Processor] === FINAL SUMMARY ===", flush=True)
            print(f"[Processor] Total rolls = {TOTAL_ROLLS}", flush=True)
            print(f"[Processor] Processed by MAIN = {main_count}", flush=True)
            print(f"[Processor] Processed by BACKUP = {backup_count}", flush=True)
            print(f"[Processor] Processed map = {processed}", flush=True)
            print("[Processor] ======================\n", flush=True)
        return done

def run_server():
    server = ThreadedXMLRPCServer((HOST, PORT), allow_none=True, logRequests=False)
    server.register_function(submit_exam, "submit_exam")
    server.register_function(all_submitted, "all_submitted")
    server.register_function(update_from_backup_bulk, "update_from_backup_bulk")
    print(f"[Processor] Running at {HOST}:{PORT} (capacity={CAPACITY}, buffer={BUFFER_CAPACITY})", flush=True)
    server.serve_forever()

if __name__ == "__main__":
    run_server()

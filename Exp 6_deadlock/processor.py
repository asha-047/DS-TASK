# processor.py
import sys
import time
import threading
from xmlrpc.server import SimpleXMLRPCServer
import xmlrpc.client

# ---- CONFIG ----
TEACHER_URL = "http://127.0.0.1:9011/"
EXAM_DURATION_SEC = int(sys.argv[1]) if len(sys.argv) > 1 else 25  # default 5 min

# ---- STATE ----
state_lock = threading.Lock()
status = {"state": "in-progress", "updated_by": None, "updated_at": None}
submission = {"answers": None, "mode": None, "updated_by": None, "updated_at": None}
marksheet = {"released": False, "score": None, "total": None, "message": None, "released_at": None}

lock_status = threading.Lock()
lock_submission = threading.Lock()

exam_started_at = None
exam_deadline_at = None

teacher_proxy = xmlrpc.client.ServerProxy(TEACHER_URL, allow_none=True)
student_url = "http://127.0.0.1:9012/"
student_proxy = xmlrpc.client.ServerProxy(student_url, allow_none=True)

def now_ts():
    return time.strftime("%Y-%m-%d %H:%M:%S")

# ----------------- RPC functions -----------------
def set_student_url(url: str):
    global student_url, student_proxy
    with state_lock:
        student_url = url
        student_proxy = xmlrpc.client.ServerProxy(student_url, allow_none=True)
    return True

def get_time_remaining():
    if exam_deadline_at is None:
        return -1
    return max(0, int(exam_deadline_at - time.time()))

def get_status():
    with state_lock:
        return dict(status)

def get_submission():
    with state_lock:
        safe = dict(submission)
        if safe.get("answers") is not None:
            safe["answers"] = dict(safe["answers"])
        return safe

def get_marksheet():
    with state_lock:
        return dict(marksheet)

def has_marksheet_released():
    with state_lock:
        return marksheet["released"]

def can_release_marksheet():
    with state_lock:
        return (status["state"].startswith("submitted") or status["state"] == "terminated") and (submission["answers"] is not None)

def start_exam():
    global exam_started_at, exam_deadline_at
    exam_started_at = time.time()
    exam_deadline_at = exam_started_at + EXAM_DURATION_SEC
    print(f"[Processor] Exam started for {EXAM_DURATION_SEC}s. Ends at {time.ctime(exam_deadline_at)}")
    threading.Thread(target=_timer_thread, daemon=True).start()
    return True

def _timer_thread():
    while True:
        if get_time_remaining() <= 0:
            print("[Processor] Timer expired. Asking Teacher to perform AUTO SUBMISSION...")
            try:
                teacher_proxy.perform_auto_submit()
            except Exception as e:
                print(f"[Processor] Could not reach Teacher: {e}")
            break
        time.sleep(1)

# Manual submit (status → submission)
def manual_submit(answers: dict):
    print("[Processor] Manual submit invoked by Student.")
    while True:
        got_status = lock_status.acquire(timeout=2)
        if not got_status:
            continue
        got_sub = lock_submission.acquire(timeout=0.1)
        if not got_sub:
            lock_status.release()
            time.sleep(0.2)
            continue
        try:
            with state_lock:
                status["state"] = "submitted"
                status["updated_by"] = "student"
                status["updated_at"] = now_ts()
                submission["answers"] = dict(answers) if answers else {}
                submission["mode"] = "manual"
                submission["updated_by"] = "student"
                submission["updated_at"] = now_ts()
            print("[Processor] Manual submit completed (status → submission).")
            return True
        finally:
            lock_submission.release()
            lock_status.release()

# Auto submit (submission → status → notify terminated)
def auto_submit(answers: dict):
    print("[Processor] Auto submit invoked by Teacher.")
    with lock_submission:
        with state_lock:
            submission["answers"] = dict(answers) if answers else {}
            submission["mode"] = "auto"
            submission["updated_by"] = "teacher"
            submission["updated_at"] = now_ts()
        with lock_status:
            with state_lock:
                status["state"] = "terminated"
                status["updated_by"] = "teacher"
                status["updated_at"] = now_ts()
    print("[Processor] Auto submit completed. Exam TERMINATED.")

    # 🔹 notify student immediately
    try:
        student_proxy.notify_terminated()
    except Exception as e:
        print(f"[Processor] Could not notify student: {e}")
    return True

def release_marksheet(score: int, total: int, message: str):
    with state_lock:
        marksheet["released"] = True
        marksheet["score"] = int(score)
        marksheet["total"] = int(total)
        marksheet["message"] = message
        marksheet["released_at"] = now_ts()
    print(f"[Processor] Marksheet released: {score}/{total}.")
    return True

# ----------------- Server -----------------
def run_server():
    srv = SimpleXMLRPCServer(("127.0.0.1", 9010), allow_none=True, logRequests=False)
    srv.register_function(start_exam, "start_exam")
    srv.register_function(manual_submit, "manual_submit")
    srv.register_function(auto_submit, "auto_submit")
    srv.register_function(get_time_remaining, "get_time_remaining")
    srv.register_function(get_status, "get_status")
    srv.register_function(get_submission, "get_submission")
    srv.register_function(get_marksheet, "get_marksheet")
    srv.register_function(has_marksheet_released, "has_marksheet_released")
    srv.register_function(release_marksheet, "release_marksheet")
    srv.register_function(can_release_marksheet, "can_release_marksheet")
    srv.register_function(set_student_url, "set_student_url")
    print(f"[Processor] RPC running on http://127.0.0.1:9010 (duration={EXAM_DURATION_SEC}s)")
    srv.serve_forever()

if __name__ == "__main__":
    run_server()

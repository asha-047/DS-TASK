# teacher.py
import time
from xmlrpc.server import SimpleXMLRPCServer
import xmlrpc.client

PROCESSOR_URL = "http://127.0.0.1:9010/"
STUDENT_URL = "http://127.0.0.1:9012/"

processor = xmlrpc.client.ServerProxy(PROCESSOR_URL, allow_none=True)
student = xmlrpc.client.ServerProxy(STUDENT_URL, allow_none=True)

# DS Answer Key
ANSWER_KEY = {
    "Q1": "B", "Q2": "C", "Q3": "C", "Q4": "B", "Q5": "B",
    "Q6": "B", "Q7": "C", "Q8": "B", "Q9": "A", "Q10": "A"
}

def grade(answers: dict):
    score = 0
    total = len(ANSWER_KEY)
    for qid, correct in ANSWER_KEY.items():
        if answers.get(qid) == correct:
            score += 1
    return score, total

def perform_auto_submit():
    print("[Teacher] Timer expired → fetching student answers…")
    try:
        answers = student.get_current_answers()
    except Exception as e:
        print(f"[Teacher] Could not fetch answers: {e}")
        answers = {}
    try:
        processor.auto_submit(answers)
    except Exception as e:
        print(f"[Teacher] Auto submit failed: {e}")
    return True

def _release_when_ready_loop():
    while True:
        try:
            if processor.can_release_marksheet():
                sub = processor.get_submission()
                if sub.get("mode") == "auto":
                    processor.release_marksheet(0, len(ANSWER_KEY), "Exam terminated due to timeout.")
                    print("[Teacher] Exam terminated, marksheet released with score=0.")
                else:
                    answers = sub.get("answers") or {}
                    score, total = grade(answers)
                    processor.release_marksheet(score, total, "Exam submitted successfully.")
                    print(f"[Teacher] Marksheet released: {score}/{total}")
                return
        except Exception as e:
            print(f"[Teacher] Waiting… ({e})")
        time.sleep(1)

def run_server():
    srv = SimpleXMLRPCServer(("127.0.0.1", 9011), allow_none=True, logRequests=False)
    srv.register_function(perform_auto_submit, "perform_auto_submit")
    print("[Teacher] RPC running on http://127.0.0.1:9011")
    import threading
    threading.Thread(target=_release_when_ready_loop, daemon=True).start()
    srv.serve_forever()

if __name__ == "__main__":
    run_server()

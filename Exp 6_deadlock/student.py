# student.py
import time
import threading
from xmlrpc.server import SimpleXMLRPCServer
import xmlrpc.client

PROCESSOR_URL = "http://127.0.0.1:9010/"
processor = xmlrpc.client.ServerProxy(PROCESSOR_URL, allow_none=True)

answers_lock = threading.Lock()
answers = {f"Q{i}": None for i in range(1, 11)}

# ---- RPC Functions (student server) ----
def get_current_answers():
    with answers_lock:
        return dict(answers)

def notify_terminated():
    print("\n========== EXAM TERMINATED ==========")
    print("Your exam was auto-submitted due to timeout.")
    print("You cannot answer anymore.")
    print("=====================================\n")
    return True

def run_student_rpc():
    srv = SimpleXMLRPCServer(("127.0.0.1", 9012), allow_none=True, logRequests=False)
    srv.register_function(get_current_answers, "get_current_answers")
    srv.register_function(notify_terminated, "notify_terminated")
    print("[Student] RPC running on http://127.0.0.1:9012")
    srv.serve_forever()

# ---- DS Questions ----
QTEXT = {
    "Q1": "Which algorithm is used for mutual exclusion in DS? (A) Round Robin (B) Ricart–Agrawala (C) Merge Sort (D) BFS",
    "Q2": "Which is not a feature of Distributed System? (A) Transparency (B) Scalability (C) Centralization (D) Fault tolerance",
    "Q3": "In Client–Server model, which one is true? (A) Client provides services (B) Server requests services (C) Server provides services (D) None",
    "Q4": "Which protocol is used for clock synchronization? (A) HTTP (B) NTP (C) SMTP (D) FTP",
    "Q5": "Which is an example of Distributed OS? (A) Windows 10 (B) Amoeba (C) MS-DOS (D) CP/M",
    "Q6": "Deadlock occurs when there is: (A) Resource abundance (B) Circular wait (C) Preemption (D) Mutual cooperation",
    "Q7": "Which is NOT a distributed system application? (A) Google Docs (B) Facebook (C) MS Word (D) Skype",
    "Q8": "What does RPC stand for? (A) Remote Program Call (B) Remote Procedure Call (C) Real-time Procedure Call (D) Random Program Call",
    "Q9": "Which technique avoids deadlock? (A) Banker’s Algorithm (B) Round Robin (C) Paging (D) FIFO",
    "Q10": "In distributed file systems, which feature allows files to appear same across machines? (A) Transparency (B) Partitioning (C) Virtualization (D) Replication",
}

def prompt_answers():
    print("\n-- Distributed Systems MCQ Exam --")
    for qid in sorted(QTEXT.keys()):
        print(f"{qid}: {QTEXT[qid]}")
        ch = input(f" Your answer for {qid}: ").strip().upper()
        if ch not in ("A","B","C","D"):
            ch = None
        with answers_lock:
            answers[qid] = ch

def manual_submit():
    with answers_lock:
        a = dict(answers)
    print("[Student] Attempting MANUAL SUBMIT … (status → submission)")
    try:
        processor.manual_submit(a)
        print("[Student] Manual submit done.")
    except Exception as e:
        print(f"[Student] Manual submit error: {e}")

def watch_marksheet():
    while True:
        try:
            if processor.has_marksheet_released():
                m = processor.get_marksheet()
                print("\n========== EXAM ENDED ==========")
                print(f"Message  : {m.get('message')}")
                print(f"Score    : {m.get('score')}/{m.get('total')}")
                print(f"Released : {m.get('released_at')}")
                print("================================\n")
                return
        except Exception as e:
            print(f"[Student] Waiting for marksheet… ({e})")
        time.sleep(1)

def main():
    threading.Thread(target=run_student_rpc, daemon=True).start()
    try:
        processor.set_student_url("http://127.0.0.1:9012/")
    except:
        pass
    try:
        processor.start_exam()
    except:
        pass

    print("\n[Student] Exam started. Answer all 10 questions.\n")
    prompt_answers()

    while True:
        rem = processor.get_time_remaining()
        print(f"[Student] Time remaining: {rem}s")
        if rem <= 0:
            print("[Student] Time over! Awaiting auto submit / termination…")
            break
        cmd = input("Press 'S' to submit manually, or Enter to refresh: ").strip().lower()
        if cmd == "s":
            manual_submit()
            break

    watch_marksheet()

if __name__ == "__main__":
    main()

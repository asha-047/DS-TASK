# teacher.py
from xmlrpc.server import SimpleXMLRPCServer
import threading

critical_section = "Marksheet"
queue = []
current_holder = "Teacher"

lock = threading.Lock()

def request_cs(student_id, timestamp):
    global current_holder, queue
    with lock:
        print(f"[Teacher] Received REQUEST from {student_id} (ts={timestamp})")
        queue.append((timestamp, student_id))
        # Sort requests by timestamp
        queue.sort(key=lambda x: x[0])

        # If Teacher still holds CS, give it to the first in queue
        if current_holder == "Teacher":
            next_holder = queue[0][1]
            current_holder = next_holder
            print(f"[Teacher] CS granted to {next_holder}")
        return "OK"

def release_cs(student_id):
    global current_holder, queue
    with lock:
        print(f"[Teacher] {student_id} released CS")
        queue = [(ts, sid) for ts, sid in queue if sid != student_id]

        if queue:
            queue.sort(key=lambda x: x[0])
            next_holder = queue[0][1]
            current_holder = next_holder
            print(f"[Teacher] CS granted to {next_holder}")
            return next_holder
        else:
            current_holder = "Teacher"
            print("[Teacher] CS back to Teacher")
            return "Teacher"

def get_holder():
    return current_holder

def run_teacher():
    server = SimpleXMLRPCServer(("127.0.0.1", 9005), allow_none=True, logRequests=False)
    server.register_function(request_cs, "request_cs")
    server.register_function(release_cs, "release_cs")
    server.register_function(get_holder, "get_holder")
    print("[Teacher] Server running on port 9001. Initially holds CS.")
    server.serve_forever()

if __name__ == "__main__":
    run_teacher()

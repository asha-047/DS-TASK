from xmlrpc.server import SimpleXMLRPCServer
from xmlrpc.client import ServerProxy
import time

# Set your clients' IPs here
STUDENT_IP = "10.42.99.190"   # Change to student's IP
TEACHER_IP = "10.42.99.190"   # Change to teacher's IP

STUDENT_PORT = 8002
TEACHER_PORT = 8003

# Simulated time (minutes since midnight)
server_time = 645  # 10:45 AM

def synchronize():
    global server_time
    print(f"\n[Step 1] Processor (Time Server) broadcasting its time:{minutes_to_time_str(server_time)}")

    # Step 2: Ask clients for their time
    student = ServerProxy(f"http://10.42.99.190:8003")
    teacher = ServerProxy(f"http://10.42.99.190:8002")

    student_time = student.get_time()
    teacher_time = teacher.get_time()
    print(f"[Step 2] Student time: {minutes_to_time_str(student_time)}, "
          f"Teacher time: {minutes_to_time_str(teacher_time)}")

    # Step 3: Clients calculate CV and send to server (we simulate this here)
    cv_student = student_time - server_time
    cv_teacher = teacher_time - server_time
    cv_server = 0
    print(f"[Step 3] Student CV: {cv_student}, Teacher CV: {cv_teacher}, Server CV: {cv_server}")

    # Step 4: Server collects CVs (already done above)
    cvs = [cv_student, cv_teacher, cv_server]
    print(f"[Step 4] Collected CVs: {cvs}")

    # Step 5: Calculate average CV
    avg_cv = sum(cvs) // len(cvs)
    print(f"[Step 5] Average CV: {avg_cv}")

    # Step 6: Send adjustment to each client
    adj_student = avg_cv - cv_student
    adj_teacher = avg_cv - cv_teacher
    adj_server = avg_cv - cv_server
    print(f"[Step 6] Sending adjustments - Student: {adj_student}, Teacher: {adj_teacher}, Server: {adj_server}")

    student.receive_adjustment(adj_student)
    teacher.receive_adjustment(adj_teacher)
    before = server_time
    server_time += adj_server
    print(f"[Step 7] Server time adjusted from {minutes_to_time_str(before)} to {minutes_to_time_str(server_time)}")
    print(f"[Step 7] Synchronization complete.\n")
    return True

def get_time():
    return server_time

def receive_adjustment(adj):
    global server_time
    server_time += adj
    return f"Server time adjusted by {adj} to {server_time}"

def minutes_to_time_str(minutes):
    hours = minutes // 60
    mins = minutes % 60
    ampm = "AM" if hours < 12 else "PM"
    hours_display = hours if 1 <= hours <= 12 else (hours - 12 if hours > 12 else 12)
    return f"{hours_display:02d}:{mins:02d} {ampm}"

def main():
    server = SimpleXMLRPCServer(("0.0.0.0", 8000), allow_none=True)
    server.register_function(get_time, "get_time")
    server.register_function(receive_adjustment, "receive_adjustment")
    server.register_function(synchronize, "synchronize")
    print("Processor (Time Server) running on port 8000...")
    print("Call synchronize() from this server or a client to start the algorithm.")
    server.serve_forever()

if __name__ == "__main__":
    main()
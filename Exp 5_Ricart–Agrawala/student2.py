# student2.py
import xmlrpc.client
import time

teacher = xmlrpc.client.ServerProxy("http://192.168.7.170:9005/")

student_id = "Student2"
timestamp = 12  # given

print(f"[{student_id}] Sending REQUEST with timestamp={timestamp}")
ok = teacher.request_cs(student_id, timestamp)
print(f"[{student_id}] Received reply: {ok}")

time.sleep(2)  # wait for ordering

while teacher.get_holder() != student_id:
    print(f"[{student_id}] Waiting... Current holder: {teacher.get_holder()}")
    time.sleep(2)

print(f"[{student_id}] Entered Critical Section (Marksheet)")
time.sleep(5)  # simulate work
print(f"[{student_id}] Releasing CS")
teacher.release_cs(student_id)

import grpc
import exam_pb2
import exam_pb2_grpc
import time
import random
import threading

roll_names = {
    35: "esha", 28: "rutuja", 32: "asha", 46: "sakshi", 48: "sia"
}
generated_counts = {roll: 0 for roll in roll_names}
max_generations = 2
end_time = time.time() + 120

def generate_rolls():
    # NOTE: Verify this IP address is correct for your Cheating Server.
    with grpc.insecure_channel('10.42.99.190:50051') as channel:
        stub = exam_pb2_grpc.ExamServiceStub(channel)

        while time.time() < end_time:
            roll = random.choice(list(roll_names))
            if generated_counts[roll] < max_generations:
                generated_counts[roll] += 1
                print(f"\n Generated: {roll} ({roll_names[roll]})")
                
                # Corrected: Use CheatRequest instead of the non-existent RollRequest
                response = stub.CheatCheck(exam_pb2.CheatRequest(roll_no=roll))
                print(f" Response: {response.message}")
            time.sleep(5)

    print("\n Timer complete! Check table on Teacher Server.")

if __name__ == '__main__':
    t = threading.Thread(target=generate_rolls)
    t.start()
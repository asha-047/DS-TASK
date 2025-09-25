import grpc
from concurrent import futures
import exam_pb2
import exam_pb2_grpc

class TeacherServicer(exam_pb2_grpc.ExamServiceServicer):
    def __init__(self):
        self.table = {
            35: {"name": "esha", "percentage": 100},
            28: {"name": "rutuja", "percentage": 100},
            32: {"name": "asha", "percentage": 100},
            46: {"name": "sakshi", "percentage": 100},
            48: {"name": "sia", "percentage": 100},
        }

    def UpdateTeacher(self, request, context):
        roll = request.roll_no
        count = request.counter

        if roll in self.table:
            if count == 1:
                self.table[roll]["percentage"] = 50
            elif count >= 2:
                self.table[roll]["percentage"] = 0

        self.display_table()
        return exam_pb2.TeacherResponse(status="Updated")

    def CheatCheck(self, request, context):
        # This RPC is not implemented on the Teacher server.
        return exam_pb2.CheatResponse(message="Not implemented here", counter=0)

    def display_table(self):
        print("\n📋 Current Exam Table:")
        print(f"{'Roll No':<10}{'Name':<10}{'Percentage':<12}{'Status'}")
        for roll, data in self.table.items():
            percent = data["percentage"]
            status = "Due to Cheating" if percent == 0 else ""
            print(f"{roll:<10}{data['name']:<10}{percent:<12}{status}")

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    exam_pb2_grpc.add_ExamServiceServicer_to_server(TeacherServicer(), server)
    server.add_insecure_port('10.42.99.190:50052')  # Teacher server port
    server.start()
    print("[*] Teacher Server running on port 50052")
    server.wait_for_termination()

if __name__ == '__main__':
    serve()
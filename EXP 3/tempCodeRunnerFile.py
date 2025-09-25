import grpc 
from concurrent import futures 
import exam_pb2 
import exam_pb2_grpc 
 
class CheatingServicer(exam_pb2_grpc.ExamServiceServicer): 
    def _init_(self): 
        self.cheat_counter = {} 
        self.roll_names = { 
            35: "esha", 28: "rutuja", 32: "asha", 46: "sakshi", 48: "sia" 
        } 
 
    def CheatCheck(self, request, context): 
        roll = request.roll_no 
        name = self.roll_names.get(roll, "Unknown") 
        count = self.cheat_counter.get(roll, 0) + 1 
        self.cheat_counter[roll] = count 
 
        if count == 1: 
            msg = f"⚠ Warning One: {name} (Roll: {roll})" 
        elif count == 2: 
            msg = f"❌ Final Warning: {name} (Roll: {roll}) - Exam terminated"
        else: 
            msg = f"🚫 {name} (Roll: {roll}) already terminated" 
 
        # Call Teacher Server 
        with grpc.insecure_channel('172.16.233.197:50052') as channel:  # IP of Teacher Laptop 
            stub = exam_pb2_grpc.ExamServiceStub(channel) 
            stub.UpdateTeacher(exam_pb2.TeacherRequest(roll_no=roll, counter=count)) 
 
        return exam_pb2.CheatResponse(message=msg, counter=count) 
 
    def UpdateTeacher(self, request, context): 
        return exam_pb2.TeacherResponse(status="Not handled here") 
 
def serve(): 
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10)) 
    exam_pb2_grpc.add_ExamServiceServicer_to_server(CheatingServicer(), server) 
    server.add_insecure_port('[::]:50051')  # Cheating port 
    server.start() 
    print("[*] Cheating Server running on port 50051") 
    server.wait_for_termination() 
 
if __name__ == '__main__': 
    serve() 

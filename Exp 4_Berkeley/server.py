import grpc
from concurrent import futures
import exam_pb2
import exam_pb2_grpc


class ExamServiceServicer(exam_pb2_grpc.ExamServiceServicer):
    def init(self):  # Fix typo here
        self.call_counter = {}

    def CheatCheck(self, request, context):
        roll_no = request.roll_no
        count = self.call_counter.get(roll_no, 0)

        if count == 0:
            self.call_counter[roll_no] = 1
            return exam_pb2.CheatResponse(message=f"Warning: suspicious activity on roll {roll_no}")
        elif count == 1:
            self.call_counter[roll_no] = 2
            return exam_pb2.CheatResponse(message=f"Exam Terminated for roll {roll_no}")
        else:
            return exam_pb2.CheatResponse(message=f"This roll number {roll_no} is already terminated!")


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    exam_pb2_grpc.add_ExamServiceServicer_to_server(ExamServiceServicer(), server)
    server.add_insecure_port('[::]:50051')
    server.start()
    print("Server is running on port 50051...")
    server.wait_for_termination()


if __name__ == '__main__':  # Fix typo here
    serve()
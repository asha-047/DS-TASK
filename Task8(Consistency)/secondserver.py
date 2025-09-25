import os
import json
import threading
from typing import Dict, Any
from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn


SECOND_HOST = "localhost"
SECOND_PORT = 8001

DATA_ROOT = os.path.join(os.path.dirname(__file__), "data")
SECOND_DATA_DIR = os.path.join(DATA_ROOT, "second")


def ensure_dirs() -> None:
    os.makedirs(SECOND_DATA_DIR, exist_ok=True)


def chunk_file_path(base_dir: str, chunk_id: int, replica_id: int) -> str:
    return os.path.join(base_dir, f"chunk{chunk_id}.{replica_id}.json")


def read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass


class ChunkServer:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.locks: Dict[int, Dict[str, Any]] = {}
        for cid in range(1, 5):
            self.locks[cid] = {
                "readers": 0,
                "writer": False,
                "cv": threading.Condition(),
            }

    def acquire_read_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            print(f"[SECOND] acquire_read_lock: waiting while writer holds lock on chunk {chunk_id}")
            while lk["writer"]:
                cv.wait()
            lk["readers"] += 1
            print(f"[SECOND] acquire_read_lock: acquired on chunk {chunk_id}, readers={lk['readers']}")
            return True

    def release_read_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            if lk["readers"] > 0:
                lk["readers"] -= 1
            print(f"[SECOND] release_read_lock: released on chunk {chunk_id}, readers={lk['readers']}")
            cv.notify_all()
            return True

    def acquire_write_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            print(f"[SECOND] acquire_write_lock: waiting for readers/writer on chunk {chunk_id}")
            while lk["writer"] or lk["readers"] > 0:
                cv.wait()
            lk["writer"] = True
            print(f"[SECOND] acquire_write_lock: acquired on chunk {chunk_id}")
            return True

    def release_write_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            lk["writer"] = False
            print(f"[SECOND] release_write_lock: released on chunk {chunk_id}")
            cv.notify_all()
            return True

    def _read_chunk(self, chunk_id: int, replica_id: int) -> Dict[str, Any]:
        path = chunk_file_path(self.base_dir, chunk_id, replica_id)
        return read_json(path)

    def _write_chunk(self, chunk_id: int, replica_id: int, data: Dict[str, Any]) -> None:
        path = chunk_file_path(self.base_dir, chunk_id, replica_id)
        write_json(path, data)

    def chunk_get_student(self, roll_no: str) -> Dict[str, Any]:
        # This endpoint is only for processor's internal use; it doesn't know mapping.
        return {"ok": False, "error": "NOT_SUPPORTED_REMOTE_READ_BY_ROLL"}

    def chunk_update_student(self, roll_no: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        # Search only replica 2 files on second server
        for cid in range(1, 5):
            path = chunk_file_path(self.base_dir, cid, 2)
            if not os.path.exists(path):
                continue
            data = read_json(path)
            if roll_no in data:
                data[roll_no].update(updates)
                self._write_chunk(cid, 2, data)
                return {"ok": True, "chunk_id": cid}
        return {"ok": False, "error": "ROLL_NOT_FOUND"}


def build_server() -> ThreadedXMLRPCServer:
    ensure_dirs()
    chunk = ChunkServer(SECOND_DATA_DIR)
    server = ThreadedXMLRPCServer((SECOND_HOST, SECOND_PORT), allow_none=True, logRequests=False)
    server.register_introspection_functions()

    # Expose lock and chunk update APIs
    server.register_function(chunk.acquire_read_lock, "acquire_read_lock")
    server.register_function(chunk.release_read_lock, "release_read_lock")
    server.register_function(chunk.acquire_write_lock, "acquire_write_lock")
    server.register_function(chunk.release_write_lock, "release_write_lock")
    server.register_function(chunk.chunk_get_student, "chunk_get_student")
    server.register_function(chunk.chunk_update_student, "chunk_update_student")
    return server


if __name__ == "__main__":
    srv = build_server()
    print(f"Second server listening on http://{SECOND_HOST}:{SECOND_PORT}")
    srv.serve_forever()



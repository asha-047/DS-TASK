import os
import json
import threading
import random
from typing import Dict, Any, List, Tuple
from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
import xmlrpc.client


# ---------- Configuration ----------
PROCESSOR_HOST = "10.42.99.190"
PROCESSOR_PORT = 8000

# CHANGE THIS to the IP address of the second server machine
SECOND_SERVER_URL = "http://10.42.99.44:8001" 
PROCESSOR_SERVER_URL = f"http://{PROCESSOR_HOST}:{PROCESSOR_PORT}"

DATA_ROOT = os.path.join(os.path.dirname(__file__), "data")
PROCESSOR_DATA_DIR = os.path.join(DATA_ROOT, "processor")
SECOND_DATA_DIR = os.path.join(DATA_ROOT, "second")


# ---------- Student Master List (seed) ----------
STUDENTS_SEED: Dict[str, Dict[str, Any]] = {
    "23102A0026": {"name": "Siya", "ISA": 34, "MSE": 11, "ESE": 35},
    "23102A0027": {"name": "john singh", "ISA": 36, "MSE": 13, "ESE": 31},
    "23102A0028": {"name": "Riya Chavan", "ISA": 39, "MSE": 19, "ESE": 22},
    "23102A0029": {"name": "kajal", "ISA": 17, "MSE": 8, "ESE": None},
    "23102A0031": {"name": "Saish more", "ISA": 33, "MSE": 15, "ESE": 32},
    "23102A0032": {"name": "Ketki Gaikwad", "ISA": 30, "MSE": 11, "ESE": 39},
    "23102A0033": {"name": "Sahil Ghogare", "ISA": 39, "MSE": 15, "ESE": 26},
    "23102A0034": {"name": "Esha pawar", "ISA": 36, "MSE": 18, "ESE": 26},
    "23102A0035": {"name": "Vaishnavi Patil", "ISA": 38, "MSE": 9, "ESE": 33},
    "23102A0036": {"name": "Asha bhokare", "ISA": 35, "MSE": 17, "ESE": 28},
    "23102A0037": {"name": "Sakshi Patil", "ISA": 26, "MSE": 8, "ESE": None},
    "23102A0038": {"name": "Diksha more", "ISA": 38, "MSE": 17, "ESE": 25},
    "23102A0039": {"name": "Devanshi Mahajan", "ISA": 39, "MSE": 16, "ESE": 25},
    "23102A0040": {"name": "Rutuja Kamale", "ISA": 34, "MSE": 9, "ESE": 37},
    "23102A0041": {"name": "sneha Patil", "ISA": 35, "MSE": 9, "ESE": 36},
    "23102A0042": {"name": "Shruti Tambade", "ISA": 33, "MSE": 7, "ESE": 40},
    "23102A0043": {"name": "Mohammad Equaan Kacchi", "ISA": 15, "MSE": 7, "ESE": None},
    "23102A0044": {"name": "Vaishnavi Khopkar", "ISA": 38, "MSE": 7, "ESE": 35},
    "23102A0045": {"name": "Urvish", "ISA": 33, "MSE": 9, "ESE": 38},
    "23102A0046": {"name": "Prasana Shangloo", "ISA": 35, "MSE": 19, "ESE": 38},
    "23102A0047": {"name": "Neel Shinde", "ISA": 38, "MSE": 16, "ESE": 26},
    "23102A0048": {"name": "Sandeep Majumdar", "ISA": 4, "MSE": None, "ESE": None},
    "23102A0049": {"name": "Siddhesh Patil", "ISA": 31, "MSE": 11, "ESE": 38},
    "23102A0050": {"name": "Anushka Unde", "ISA": 33, "MSE": 11, "ESE": 40},
    "23102A0051": {"name": "Sajiya Ashfaq Shaikh", "ISA": 33, "MSE": 10, "ESE": 39},
    "23102A0052": {"name": "Riya more", "ISA": 34, "MSE": 12, "ESE": 34},
    "23102A0053": {"name": "tanaya singh", "ISA": 23, "MSE": 7, "ESE": None},
    "23102A0054": {"name": "Arav Mahind", "ISA": 31, "MSE": 13, "ESE": 36},
}


# ---------- Utilities ----------
def ensure_dirs() -> None:
    os.makedirs(PROCESSOR_DATA_DIR, exist_ok=True)
    os.makedirs(SECOND_DATA_DIR, exist_ok=True)


def chunk_roll_numbers(roll_numbers: List[str]) -> Dict[int, List[str]]:
    chunks: Dict[int, List[str]] = {}
    for idx in range(4):
        start = idx * 7
        end = start + 7
        chunks[idx + 1] = roll_numbers[start:end]
    return chunks


def randomized_marks(seed: Dict[str, Any]) -> Dict[str, Any]:
    # Randomize ISA 13-15, MSE 15-20, ESE 30-40
    return {
        "name": seed["name"],
        "ISA": random.randint(13, 15),
        "MSE": random.randint(15, 20),
        "ESE": random.randint(30, 40),
    }


def chunk_file_path(base_dir: str, chunk_id: int, replica_id: int) -> str:
    return os.path.join(base_dir, f"chunk{chunk_id}.{replica_id}.json")


def write_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- Metadata and Data Initialization ----------
ROLL_TO_CHUNK: Dict[str, int] = {}
CHUNK_TO_ROLLS: Dict[int, List[str]] = {}


def initialize_data_if_needed() -> None:
    """Initialize chunk files for both replicas on processor side if missing.

    Note: Second server initializes its own data files as well. For demo, both
    servers will hold identical replicas for chunkX.1 and chunkX.2.
    """
    ensure_dirs()

    roll_numbers = sorted(STUDENTS_SEED.keys())
    chunks = chunk_roll_numbers(roll_numbers)

    # Build metadata
    CHUNK_TO_ROLLS.clear()
    CHUNK_TO_ROLLS.update(chunks)
    ROLL_TO_CHUNK.clear()
    for chunk_id, rolls in chunks.items():
        for r in rolls:
            ROLL_TO_CHUNK[r] = chunk_id

    # Create randomized records per chunk
    for chunk_id, rolls in chunks.items():
        chunk_records: Dict[str, Dict[str, Any]] = {}
        for r in rolls:
            chunk_records[r] = randomized_marks(STUDENTS_SEED[r])

        # Create replica 1 on processor, replica 2 on second server
        path_proc = chunk_file_path(PROCESSOR_DATA_DIR, chunk_id, 1)
        if not os.path.exists(path_proc):
            write_json(path_proc, chunk_records)
        path_second = chunk_file_path(SECOND_DATA_DIR, chunk_id, 2)
        if not os.path.exists(path_second):
            write_json(path_second, chunk_records)


# ---------- Threaded XML-RPC Server ----------
class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass


# ---------- Chunk Server with Locks (local to processor) ----------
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

    # Locking
    def acquire_read_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            print(f"[LOCAL] acquire_read_lock: waiting while writer holds lock on chunk {chunk_id}")
            while lk["writer"]:
                cv.wait()
            lk["readers"] += 1
            print(f"[LOCAL] acquire_read_lock: acquired on chunk {chunk_id}, readers={lk['readers']}")
            return True

    def release_read_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            if lk["readers"] > 0:
                lk["readers"] -= 1
            print(f"[LOCAL] release_read_lock: released on chunk {chunk_id}, readers={lk['readers']}")
            cv.notify_all()
            return True

    def acquire_write_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            print(f"[LOCAL] acquire_write_lock: waiting for readers/writer on chunk {chunk_id}")
            while lk["writer"] or lk["readers"] > 0:
                cv.wait()
            lk["writer"] = True
            print(f"[LOCAL] acquire_write_lock: acquired on chunk {chunk_id}")
            return True

    def release_write_lock(self, chunk_id: int) -> bool:
        lk = self.locks[chunk_id]
        cv: threading.Condition = lk["cv"]
        with cv:
            lk["writer"] = False
            print(f"[LOCAL] release_write_lock: released on chunk {chunk_id}")
            cv.notify_all()
            return True

    # Data helpers
    def _read_chunk(self, chunk_id: int, replica_id: int) -> Dict[str, Any]:
        path = chunk_file_path(self.base_dir, chunk_id, replica_id)
        return read_json(path)

    def _write_chunk(self, chunk_id: int, replica_id: int, data: Dict[str, Any]) -> None:
        path = chunk_file_path(self.base_dir, chunk_id, replica_id)
        write_json(path, data)

    # RPC methods
    def chunk_get_student(self, roll_no: str) -> Dict[str, Any]:
        if roll_no not in ROLL_TO_CHUNK:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        chunk_id = ROLL_TO_CHUNK[roll_no]
        print(f"[LOCAL] Read record for {roll_no} from chunk {chunk_id} (local replica)")
        # Local server holds replica 1 only
        data = self._read_chunk(chunk_id, 1)
        rec = data.get(roll_no)
        if rec is None:
            return {"ok": False, "error": "RECORD_NOT_FOUND"}
        return {"ok": True, "chunk_id": chunk_id, "replica_id": 1, "data": rec}

    def chunk_update_student(self, roll_no: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        if roll_no not in ROLL_TO_CHUNK:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        chunk_id = ROLL_TO_CHUNK[roll_no]
        print(f"[LOCAL] Update record for {roll_no} in chunk {chunk_id} (replica 1)")
        # Update local replica (replica 1) only on processor side
        data = self._read_chunk(chunk_id, 1)
        if roll_no not in data:
            return {"ok": False, "error": "RECORD_NOT_FOUND"}
        data[roll_no].update(updates)
        self._write_chunk(chunk_id, 1, data)
        return {"ok": True, "chunk_id": chunk_id}


# ---------- Coordinator (Processor) ----------
class Coordinator:
    def __init__(self, local_chunk: ChunkServer, peers: List[str]):
        self.local_chunk = local_chunk
        self.peers = peers
        self.peer_clients = [xmlrpc.client.ServerProxy(url, allow_none=True) for url in peers]
        # Include local as a client as well for uniformity
        self.local_client = xmlrpc.client.ServerProxy(PROCESSOR_SERVER_URL, allow_none=True)
        # Track active read/write sessions by chunk
        self._state_lock = threading.Lock()
        self._active_reads: Dict[int, int] = {}
        self._active_writes: Dict[int, int] = {}

    def _total_reads(self) -> int:
        return sum(self._active_reads.values()) if self._active_reads else 0

    def _total_writes(self) -> int:
        return sum(self._active_writes.values()) if self._active_writes else 0

    def _chunk_of_roll(self, roll_no: str) -> int:
        if roll_no not in ROLL_TO_CHUNK:
            raise ValueError("ROLL_NOT_FOUND")
        return ROLL_TO_CHUNK[roll_no]

    def _acquire_read_all(self, chunk_id: int) -> None:
        # Acquire on local first, then peers
        print(f"[PROCESSOR] Acquire READ locks for chunk {chunk_id} on local and peers")
        assert self.local_chunk.acquire_read_lock(chunk_id)
        acquired: List[Tuple[str, bool]] = [("local", True)]
        try:
            for client in self.peer_clients:
                print(f"[PROCESSOR] Asking peer to acquire READ lock on chunk {chunk_id}")
                client.acquire_read_lock(chunk_id)
                acquired.append(("peer", True))
        except Exception:
            # release any acquired
            for idx, (kind, _) in enumerate(acquired):
                if kind == "local":
                    self.local_chunk.release_read_lock(chunk_id)
                else:
                    try:
                        self.peer_clients[idx - 1].release_read_lock(chunk_id)
                    except Exception:
                        pass
            raise

    def _release_read_all(self, chunk_id: int) -> None:
        try:
            for client in self.peer_clients:
                print(f"[PROCESSOR] Asking peer to RELEASE READ lock on chunk {chunk_id}")
                client.release_read_lock(chunk_id)
        finally:
            self.local_chunk.release_read_lock(chunk_id)

    def _acquire_write_all(self, chunk_id: int) -> None:
        # Acquire on local first, then peers
        print(f"[PROCESSOR] Acquire WRITE locks for chunk {chunk_id} on local and peers")
        assert self.local_chunk.acquire_write_lock(chunk_id)
        acquired: List[Tuple[str, bool]] = [("local", True)]
        try:
            for client in self.peer_clients:
                print(f"[PROCESSOR] Asking peer to acquire WRITE lock on chunk {chunk_id}")
                client.acquire_write_lock(chunk_id)
                acquired.append(("peer", True))
        except Exception:
            # release any acquired
            for idx, (kind, _) in enumerate(acquired):
                if kind == "local":
                    self.local_chunk.release_write_lock(chunk_id)
                else:
                    try:
                        self.peer_clients[idx - 1].release_write_lock(chunk_id)
                    except Exception:
                        pass
            raise

    def _release_write_all(self, chunk_id: int) -> None:
        try:
            for client in self.peer_clients:
                print(f"[PROCESSOR] Asking peer to RELEASE WRITE lock on chunk {chunk_id}")
                client.release_write_lock(chunk_id)
        finally:
            self.local_chunk.release_write_lock(chunk_id)

    # Public Coordinator API
    def coord_begin_read(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        locations = ["processor(local)", SECOND_SERVER_URL]
        print(f"[PROCESSOR] BEGIN READ request for {roll_no}. Chunk {chunk_id}. Replicas at: {locations}")
        # If a write is ongoing, don't block; inform client to wait
        with self._state_lock:
            if self._active_writes.get(chunk_id, 0) > 0:
                return {"ok": False, "error": "WRITE_IN_PROGRESS", "message": "Teacher is updating marks. Please wait."}
        self._acquire_read_all(chunk_id)
        with self._state_lock:
            self._active_reads[chunk_id] = self._active_reads.get(chunk_id, 0) + 1
        res = self.local_chunk.chunk_get_student(roll_no)
        if not res.get("ok"):
            # Rollback locks if not found
            with self._state_lock:
                self._active_reads[chunk_id] = max(0, self._active_reads.get(chunk_id, 1) - 1)
            self._release_read_all(chunk_id)
            return res
        print(f"[PROCESSOR] READ lock held for chunk {chunk_id}. Readers now: {self._active_reads.get(chunk_id)}")
        return {"ok": True, "roll_no": roll_no, "record": res["data"], "chunk_id": chunk_id}

    def coord_end_read(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        with self._state_lock:
            readers = self._active_reads.get(chunk_id, 0)
            if readers > 0:
                self._active_reads[chunk_id] = readers - 1
        print(f"[PROCESSOR] END READ for {roll_no} on chunk {chunk_id}. Releasing one READ lock.")
        self._release_read_all(chunk_id)
        return {"ok": True}

    def coord_begin_write(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        locations = ["processor(local)", SECOND_SERVER_URL]
        print(f"[PROCESSOR] BEGIN WRITE request for {roll_no}. Chunk {chunk_id}. Replicas at: {locations}")
        # If reads or writes are ongoing, don't block; inform client to wait
        with self._state_lock:
            if self._active_writes.get(chunk_id, 0) > 0:
                return {"ok": False, "error": "WRITE_IN_PROGRESS", "message": "Another update is in progress for this chunk. Please wait."}
            if self._active_reads.get(chunk_id, 0) > 0:
                return {"ok": False, "error": "READ_IN_PROGRESS", "message": "Student is reading marks from this chunk. Please wait."}
        self._acquire_write_all(chunk_id)
        with self._state_lock:
            self._active_writes[chunk_id] = self._active_writes.get(chunk_id, 0) + 1
        # Return current record to teacher
        res = self.local_chunk.chunk_get_student(roll_no)
        if not res.get("ok"):
            with self._state_lock:
                self._active_writes[chunk_id] = max(0, self._active_writes.get(chunk_id, 1) - 1)
            self._release_write_all(chunk_id)
            return res
        print(f"[PROCESSOR] WRITE lock held for chunk {chunk_id}.")
        return {"ok": True, "roll_no": roll_no, "record": res["data"], "chunk_id": chunk_id}

    def coord_write_update_field(self, roll_no: str, field: str, value: Any) -> Dict[str, Any]:
        allowed = {"ISA", "MSE", "ESE"}
        if field not in allowed:
            return {"ok": False, "error": "INVALID_FIELD"}
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        with self._state_lock:
            if self._active_writes.get(chunk_id, 0) <= 0:
                return {"ok": False, "error": "NO_WRITE_LOCK_HELD"}
        print(f"[PROCESSOR] WRITE update field {field} for {roll_no} in chunk {chunk_id}")
        updates = {field: value}
        # Perform update locally and on peers without (re)acquiring locks
        local_res = self.local_chunk.chunk_update_student(roll_no, updates)
        if not local_res.get("ok"):
            return local_res
        for client in self.peer_clients:
            peer_res = client.chunk_update_student(roll_no, updates)
            if not peer_res.get("ok"):
                return peer_res
        read_back = self.local_chunk.chunk_get_student(roll_no)
        return {"ok": True, "roll_no": roll_no, "record": read_back.get("data"), "chunk_id": chunk_id}

    def coord_end_write(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        with self._state_lock:
            writers = self._active_writes.get(chunk_id, 0)
            if writers > 0:
                self._active_writes[chunk_id] = writers - 1
        print(f"[PROCESSOR] END WRITE for {roll_no} on chunk {chunk_id}. Releasing WRITE lock.")
        self._release_write_all(chunk_id)
        return {"ok": True}

    # Teacher read-all session: acquire read locks on all chunks
    def _read_all_students_unlocked(self) -> List[Dict[str, Any]]:
        # Aggregate from local replica 1
        all_records: List[Dict[str, Any]] = []
        for chunk_id in sorted(CHUNK_TO_ROLLS.keys()):
            data = self.local_chunk._read_chunk(chunk_id, 1)
            for roll_no, rec in data.items():
                one = {"roll_no": roll_no, **rec}
                all_records.append(one)
        # Sort by roll number for stable display
        all_records.sort(key=lambda r: r["roll_no"])
        return all_records

    def coord_begin_read_all(self) -> Dict[str, Any]:
        with self._state_lock:
            if self._total_writes() > 0:
                return {"ok": False, "error": "WRITE_IN_PROGRESS", "message": "Teacher is updating marks. Please wait."}
        # Acquire read locks on all chunks
        for chunk_id in sorted(CHUNK_TO_ROLLS.keys()):
            self._acquire_read_all(chunk_id)
        with self._state_lock:
            for chunk_id in sorted(CHUNK_TO_ROLLS.keys()):
                self._active_reads[chunk_id] = self._active_reads.get(chunk_id, 0) + 1
        records = self._read_all_students_unlocked()
        print(f"[PROCESSOR] BEGIN READ-ALL for teacher. Readers per chunk: {self._active_reads}")
        return {"ok": True, "records": records}

    def coord_end_read_all(self) -> Dict[str, Any]:
        # Release one read lock per chunk
        with self._state_lock:
            for chunk_id in sorted(CHUNK_TO_ROLLS.keys()):
                readers = self._active_reads.get(chunk_id, 0)
                if readers > 0:
                    self._active_reads[chunk_id] = readers - 1
        for chunk_id in sorted(CHUNK_TO_ROLLS.keys()):
            self._release_read_all(chunk_id)
        print("[PROCESSOR] END READ-ALL for teacher. Read locks released across all chunks.")
        return {"ok": True}

    # Utility RPC for clients to check if any write is ongoing
    def coord_is_write_in_progress(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        with self._state_lock:
            return {"ok": True, "write_in_progress": self._active_writes.get(chunk_id, 0) > 0}
    def coord_student_read(self, roll_no: str) -> Dict[str, Any]:
        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}
        locations = ["processor(local)", SECOND_SERVER_URL]
        print(f"[PROCESSOR] Student READ request for {roll_no}. Located in chunk {chunk_id}. Replicas at: {locations}")
        self._acquire_read_all(chunk_id)
        try:
            # Read from local
            res = self.local_chunk.chunk_get_student(roll_no)
            if not res.get("ok"):
                return res
            return {"ok": True, "roll_no": roll_no, "record": res["data"], "chunk_id": chunk_id}
        finally:
            print(f"[PROCESSOR] Completed READ for {roll_no} on chunk {chunk_id}. Releasing locks.")
            self._release_read_all(chunk_id)

    def coord_teacher_read(self, roll_no: str) -> Dict[str, Any]:
        return self.coord_student_read(roll_no)

    def coord_teacher_write(self, roll_no: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        # validate update keys
        allowed = {"ISA", "MSE", "ESE", "name"}
        updates = {k: v for k, v in updates.items() if k in allowed}
        if not updates:
            return {"ok": False, "error": "NO_VALID_FIELDS"}

        try:
            chunk_id = self._chunk_of_roll(roll_no)
        except ValueError:
            return {"ok": False, "error": "ROLL_NOT_FOUND"}

        locations = ["processor(local)", SECOND_SERVER_URL]
        print(f"[PROCESSOR] Teacher WRITE request for {roll_no}. Located in chunk {chunk_id}. Replicas at: {locations}. Updates: {updates}")
        # Acquire write locks on all replicas/servers
        self._acquire_write_all(chunk_id)
        try:
            # Update locally (both replicas)
            local_res = self.local_chunk.chunk_update_student(roll_no, updates)
            if not local_res.get("ok"):
                return local_res

            # Update on peers (both replicas handled remotely inside their own method)
            for client in self.peer_clients:
                peer_res = client.chunk_update_student(roll_no, updates)
                if not peer_res.get("ok"):
                    return peer_res

            # Return updated record to caller
            read_back = self.local_chunk.chunk_get_student(roll_no)
            print(f"[PROCESSOR] Completed WRITE for {roll_no} on chunk {chunk_id}. Releasing locks.")
            return {"ok": True, "roll_no": roll_no, "record": read_back.get("data"), "chunk_id": chunk_id}
        finally:
            self._release_write_all(chunk_id)


def build_server() -> ThreadedXMLRPCServer:
    initialize_data_if_needed()
    local_chunk = ChunkServer(PROCESSOR_DATA_DIR)
    coord = Coordinator(local_chunk=local_chunk, peers=[SECOND_SERVER_URL])

    server = ThreadedXMLRPCServer((PROCESSOR_HOST, PROCESSOR_PORT), allow_none=True, logRequests=False)
    server.register_introspection_functions()

    # Register coordinator API
    server.register_function(coord.coord_student_read, "coord_student_read")
    server.register_function(coord.coord_teacher_read, "coord_teacher_read")
    server.register_function(coord.coord_teacher_write, "coord_teacher_write")
    # Session-based APIs
    server.register_function(coord.coord_begin_read, "coord_begin_read")
    server.register_function(coord.coord_end_read, "coord_end_read")
    server.register_function(coord.coord_begin_write, "coord_begin_write")
    server.register_function(coord.coord_write_update_field, "coord_write_update_field")
    server.register_function(coord.coord_end_write, "coord_end_write")
    server.register_function(coord.coord_begin_read_all, "coord_begin_read_all")
    server.register_function(coord.coord_end_read_all, "coord_end_read_all")
    server.register_function(coord.coord_is_write_in_progress, "coord_is_write_in_progress")

    # Register chunk API with locks (so peers and self can call)
    server.register_function(local_chunk.acquire_read_lock, "acquire_read_lock")
    server.register_function(local_chunk.release_read_lock, "release_read_lock")
    server.register_function(local_chunk.acquire_write_lock, "acquire_write_lock")
    server.register_function(local_chunk.release_write_lock, "release_write_lock")
    server.register_function(local_chunk.chunk_get_student, "chunk_get_student")
    server.register_function(local_chunk.chunk_update_student, "chunk_update_student")

    return server


if __name__ == "__main__":
    srv = build_server()
    print(f"Processor listening on {PROCESSOR_SERVER_URL}")
    srv.serve_forever()
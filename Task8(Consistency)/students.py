import xmlrpc.client
import time


# CHANGE THIS to the IP address of the processor machine
PROCESSOR_URL = "http://10.42.99.223:8000"


def main() -> None:
    client = xmlrpc.client.ServerProxy(PROCESSOR_URL, allow_none=True)
    while True:
        print("Choose: 1) Read marks  2) Exit")
        choice = input("Enter 1 or 2: ").strip()
        if choice == "2" or choice.lower() == "exit":
            print("Goodbye.")
            break
        if choice != "1":
            print("Invalid choice")
            continue
        roll_no = input("Enter roll number: ").strip()
        if roll_no.lower() == "exit":
            print("Goodbye.")
            break
        if not roll_no:
            print("Roll number is required.")
            continue
        # If a teacher is writing for this student's chunk, wait here and inform once
        try:
            notified = False
            while True:
                status = client.coord_is_write_in_progress(roll_no)
                if status.get("ok") and not status.get("write_in_progress"):
                    break
                if not notified:
                    print("Teacher is updating marks. Please wait...")
                    notified = True
                time.sleep(1.0)
        except Exception:
            pass
        # BEGIN read session (acquires and holds read lock until 'done')
        res = client.coord_begin_read(roll_no)
        if not res.get("ok"):
            msg = res.get("message") or res.get("error")
            print(msg)
            continue
        record = res.get("record")
        print(f"Roll: {roll_no}")
        print(f"Name: {record.get('name')}")
        print(f"ISA: {record.get('ISA')}")
        print(f"MSE: {record.get('MSE')}")
        print(f"ESE: {record.get('ESE')}")
        done = input("Type 'done' when finished: ").strip().lower()
        if done == "done":
            client.coord_end_read(roll_no)
            print("Done.")


if __name__ == "__main__":
    main()
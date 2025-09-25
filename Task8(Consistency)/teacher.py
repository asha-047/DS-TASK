import json
import xmlrpc.client


# CHANGE THIS to the IP address of the processor machine
PROCESSOR_URL = "http://10.42.99.223:8000"


def main() -> None:
    client = xmlrpc.client.ServerProxy(PROCESSOR_URL, allow_none=True)
    while True:
        print("Choose action: 1) View all marks  2) Update marks  3) Exit")
        choice = input("Enter 1, 2, or 3: ").strip()

        if choice == "1":
            res = client.coord_begin_read_all()
            if not res.get("ok"):
                msg = res.get("message") or res.get("error")
                print(msg)
                continue
            rows = res.get("records", [])
            # Tabular print
            print("Roll No        Name                           ISA  MSE  ESE")
            print("-----------------------------------------------------------")
            for r in rows:
                print(f"{r.get('roll_no'):13} {r.get('name'):28} {str(r.get('ISA')).rjust(3)}  {str(r.get('MSE')).rjust(3)}  {str(r.get('ESE')).rjust(3)}")
            done = input("Type 'done' when finished: ").strip().lower()
            if done == "done":
                client.coord_end_read_all()
                print("Done.")
        elif choice == "2":
            roll_no = input("Enter roll number: ").strip()
            if not roll_no:
                print("Roll number is required.")
                continue
            # Begin write session
            res = client.coord_begin_write(roll_no)
            if not res.get("ok"):
                msg = res.get("message") or res.get("error")
                print(msg)
                continue
            print("Current record:")
            rec = res.get("record", {})
            print(f"Roll: {res.get('roll_no')}")
            print(f"Name: {rec.get('name')}")
            print(f"ISA: {rec.get('ISA')}")
            print(f"MSE: {rec.get('MSE')}")
            print(f"ESE: {rec.get('ESE')}")
            while True:
                print("Select field to update: 1) ISA  2) MSE  3) ESE  4) Done")
                fchoice = input("Enter 1-4: ").strip()
                if fchoice == "4" or fchoice.lower() == "done":
                    break
                field_map = {"1": "ISA", "2": "MSE", "3": "ESE"}
                field = field_map.get(fchoice)
                if not field:
                    print("Invalid choice")
                    continue
                val_raw = input(f"Enter new value for {field}: ").strip()
                value = val_raw
                if field in ("ISA", "MSE", "ESE"):
                    try:
                        value = int(val_raw)
                    except Exception:
                        print("Please enter an integer value.")
                        continue
                ures = client.coord_write_update_field(roll_no, field, value)
                if not ures.get("ok"):
                    print(f"Error: {ures.get('error')}")
                else:
                    rec = ures.get("record", {})
                    print("Updated record:")
                    print(f"ISA: {rec.get('ISA')}")
                    print(f"MSE: {rec.get('MSE')}")
                    print(f"ESE: {rec.get('ESE')}")
            client.coord_end_write(roll_no)
            print("Done.")
        elif choice == "3" or choice.lower() == "exit":
            print("Goodbye.")
            break
        else:
            print("Invalid choice")


if __name__ == "__main__":
    main()
from xmlrpc.server import SimpleXMLRPCServer

# Simulated time: 45 min behind server
local_time = 600  # 10:00 AM

def minutes_to_time_str(minutes):
    hours = minutes // 60
    mins = minutes % 60
    ampm = "AM" if hours < 12 else "PM"
    hours_display = hours if 1 <= hours <= 12 else (hours - 12 if hours > 12 else 12)
    return f"{hours_display:02d}:{mins:02d} {ampm}"

def get_time():
    print(f"[Student] Step 2: Returning local time {local_time} ({minutes_to_time_str(local_time)})")
    return local_time

def receive_adjustment(adj):
    global local_time
    print(f"[Student] Step 6: Received adjustment {adj}")
    before = local_time
    local_time += adj
    print(f"[Student] Step 7: Adjusted local time from {minutes_to_time_str(before)} to {minutes_to_time_str(local_time)}")
    return f"Student time adjusted by {adj} to {minutes_to_time_str(local_time)}"

def main():
    server = SimpleXMLRPCServer(("0.0.0.0", 8002), allow_none=True)
    server.register_function(get_time, "get_time")
    server.register_function(receive_adjustment, "receive_adjustment")
    print("Student RPC server running on port 8002...")
    server.serve_forever()

if __name__ == "__main__":
    main()
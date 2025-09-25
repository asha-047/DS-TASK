from xmlrpc.client import ServerProxy

PROCESSOR_IP = "10.42.99.190"  # Or the actual processor IP if calling remotely
PROCESSOR_PORT = 8000

proxy = ServerProxy(f"http://10.42.99.190:8000")
result = proxy.synchronize()
print("Synchronization triggered, result:", result)


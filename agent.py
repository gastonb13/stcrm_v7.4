from fastapi import FastAPI
import psutil
import socket

app = FastAPI()

def get_stats():
    return {
        "cpu": psutil.cpu_percent(),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage("/").percent,
        "net_sent": psutil.net_io_counters().bytes_sent,
        "net_recv": psutil.net_io_counters().bytes_recv,
        "hostname": socket.gethostname()
    }

@app.get("/metrics")
def metrics():
    return get_stats()
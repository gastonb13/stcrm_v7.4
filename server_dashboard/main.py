from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import time
import psutil
import socket
from collections import deque
from system_monitor import get_system_stats, get_connections

app = FastAPI()

# -------------------------
# MEMORY STORAGE (REAL TIME)
# -------------------------
request_log = deque(maxlen=200)
active_users = {}

cpu_history = deque(maxlen=30)
ram_history = deque(maxlen=30)
disk_history = deque(maxlen=30)
req_history = deque(maxlen=30)

REQUEST_COUNT = 0


# -------------------------
# REQUEST MIDDLEWARE (FIXED)
# -------------------------
@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    global REQUEST_COUNT

    start = time.time()

    client_ip = request.client.host
    path = request.url.path
    method = request.method

    # ignore dashboard internal calls (IMPORTANT FIX)
    if path.startswith("/api"):
        pass
    else:
        REQUEST_COUNT += 1

    response = await call_next(request)

    duration = round((time.time() - start) * 1000, 2)

    request_log.append({
        "ip": client_ip,
        "path": path,
        "method": method,
        "status": response.status_code,
        "time_ms": duration,
        "timestamp": time.strftime("%H:%M:%S")
    })

    # USER TRACKING
    now = time.time()
    if client_ip not in active_users:
        active_users[client_ip] = {
            "first_seen": now,
            "last_seen": now,
            "requests": 1
        }
    else:
        active_users[client_ip]["last_seen"] = now
        active_users[client_ip]["requests"] += 1

    return response


# -------------------------
# SYSTEM API
# -------------------------
@app.get("/api/stats")
def stats():
    data = get_system_stats()

    cpu_history.append(data["cpu"])
    ram_history.append(data["ram"])
    disk_history.append(data["disk"])

    req_history.append(len(request_log))

    return {
        "cpu": list(cpu_history),
        "ram": list(ram_history),
        "disk": list(disk_history),
        "requests": list(req_history),
        "active_requests": len(request_log),
        "total_requests": REQUEST_COUNT,
        "connections": len(psutil.net_connections()),
        "hostname": socket.gethostname()
    }


@app.get("/api/logs")
def logs():
    return list(request_log)


@app.get("/api/users")
def users():
    now = time.time()

    result = []
    for ip, data in active_users.items():
        result.append({
            "ip": ip,
            "first_seen": time.strftime("%H:%M:%S", time.localtime(data["first_seen"])),
            "last_seen": time.strftime("%H:%M:%S", time.localtime(data["last_seen"])),
            "duration_sec": int(now - data["first_seen"]),
            "requests": data["requests"]
        })

    return result


@app.get("/api/connections")
def connections():
    return get_connections()


@app.get("/", response_class=HTMLResponse)
def dashboard():
    with open("dashboard.html", "r", encoding="utf-8") as f:
        return f.read()
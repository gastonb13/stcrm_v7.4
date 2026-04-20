from fastapi import FastAPI, Request
import psutil, time
from datetime import datetime

app = FastAPI()

requests_log = []
connections = {}

@app.middleware("http")
async def track_requests(request: Request, call_next):
    start = time.time()

    # ignore dashboard polling
    if request.url.path.startswith("/metrics"):
        return await call_next(request)

    ip = request.client.host
    now = datetime.now()

    if ip not in connections:
        connections[ip] = {
            "ip": ip,
            "connected_at": now,
            "last_seen": now
        }
    else:
        connections[ip]["last_seen"] = now

    response = await call_next(request)

    duration = round((time.time() - start) * 1000, 2)

    requests_log.append({
        "path": request.url.path,
        "ip": ip,
        "duration": duration,
        "time": now.strftime("%H:%M:%S")
    })

    # keep last 100 requests
    if len(requests_log) > 100:
        requests_log.pop(0)

    return response


@app.get("/metrics")
def get_metrics():
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent

    active_connections = []
    now = datetime.now()

    for conn in connections.values():
        duration = (now - conn["connected_at"]).seconds
        active_connections.append({
            "ip": conn["ip"],
            "connected_since": conn["connected_at"].strftime("%H:%M:%S"),
            "duration": duration
        })

    return {
        "name": "Server-1",
        "cpu": cpu,
        "ram": ram,
        "connections": active_connections,
        "requests": requests_log[-20:]
    }
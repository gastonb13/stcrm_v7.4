from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import requests

app = FastAPI()

SERVERS = [
    {"name": "Server 1", "url": "http://192.168.1.10:9000/metrics"},
    {"name": "Server 2", "url": "http://192.168.1.11:9000/metrics"},
    {"name": "Local Agent", "url": "http://127.0.0.1:9000/metrics"},
]


@app.get("/api/all")
def get_all():
    results = []

    for s in SERVERS:
        try:
            r = requests.get(s["url"], timeout=2)
            data = r.json()
            data["name"] = s["name"]
            data["status"] = "online"
            results.append(data)

        except Exception as e:
            results.append({
                "name": s["name"],
                "status": "offline",
                "error": str(e)
            })

    return results


@app.get("/", response_class=HTMLResponse)
def home():
    with open("dashboard.html", "r", encoding="utf-8") as f:
        return f.read()
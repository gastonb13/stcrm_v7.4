
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import psutil
import time
import platform

app = FastAPI()

@app.get("/api/stats")
def stats():
    return {
        "cpu": psutil.cpu_percent(interval=0.5),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage('/').percent,
        "processes": len(psutil.pids()),
        "network_sent": psutil.net_io_counters().bytes_sent,
        "network_recv": psutil.net_io_counters().bytes_recv,
        "uptime": int(time.time() - psutil.boot_time()),
        "system": platform.system(),
        "node": platform.node()
    }

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
    <html>
    <head>
        <title>Server Dashboard</title>
        <style>
            body { background:#0f172a; color:white; font-family:Arial; text-align:center; }
            .card { display:inline-block; margin:10px; padding:20px; background:#1e293b; border-radius:12px; width:180px; }
            h1 { color:#38bdf8; }
            .v { font-size:24px; font-weight:bold; }
        </style>
    </head>
    <body>

        <h1>🚀 Server Dashboard</h1>

        <div class="card"><h3>CPU</h3><div class="v" id="cpu"></div></div>
        <div class="card"><h3>RAM</h3><div class="v" id="ram"></div></div>
        <div class="card"><h3>Disk</h3><div class="v" id="disk"></div></div>
        <div class="card"><h3>Processes</h3><div class="v" id="proc"></div></div>
        <div class="card"><h3>Sent</h3><div class="v" id="sent"></div></div>
        <div class="card"><h3>Recv</h3><div class="v" id="recv"></div></div>
        <div class="card"><h3>Uptime</h3><div class="v" id="uptime"></div></div>

        <script>
        async function load(){
            const r = await fetch('/api/stats');
            const d = await r.json();

            document.getElementById('cpu').innerText = d.cpu + "%";
            document.getElementById('ram').innerText = d.ram + "%";
            document.getElementById('disk').innerText = d.disk + "%";
            document.getElementById('proc').innerText = d.processes;
            document.getElementById('sent').innerText = (d.network_sent/1024/1024).toFixed(2)+" MB";
            document.getElementById('recv').innerText = (d.network_recv/1024/1024).toFixed(2)+" MB";
            document.getElementById('uptime').innerText = Math.floor(d.uptime/60)+" min";
        }

        setInterval(load, 2000);
        load();
        </script>

    </body>
    </html>
    """

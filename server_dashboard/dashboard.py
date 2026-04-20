from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import requests

app = FastAPI()

# 🔥 ADD YOUR SERVERS HERE
SERVERS = [
    {"name": "Main Server", "url": "http://127.0.0.1:9000/metrics"},
    # {"name": "Server 2", "url": "http://192.168.1.20:9000/metrics"},
]

@app.get("/api/servers")
def get_servers():
    results = []

    for s in SERVERS:
        try:
            res = requests.get(s["url"], timeout=2).json()
            results.append(res)
        except:
            results.append({
                "name": s["name"],
                "cpu": 0,
                "ram": 0,
                "connections": [],
                "requests": []
            })

    return {"servers": results}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
<!DOCTYPE html>
<html>
<head>
<title>Server Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body { font-family: Arial; background:#0f172a; color:white; margin:0; }
.container { display:flex; flex-wrap:wrap; }
.card {
    background:#1e293b;
    margin:10px;
    padding:10px;
    border-radius:10px;
    width:48%;
}
canvas { height:150px !important; }
.small { font-size:12px; color:#ccc; }
</style>
</head>

<body>

<h2 style="padding:10px;">🚀 Server Dashboard</h2>
<div id="container" class="container"></div>

<script>
async function load() {
    const res = await fetch('/api/servers');
    const data = await res.json();

    const container = document.getElementById("container");
    container.innerHTML = "";

    if (!data.servers) return;

    data.servers.forEach((server, index) => {

        const div = document.createElement("div");
        div.className = "card";

        div.innerHTML = `
            <h3>${server.name}</h3>
            <canvas id="cpu${index}"></canvas>
            <canvas id="ram${index}"></canvas>

            <h4>Connections</h4>
            <div class="small">
                ${server.connections.map(c => 
                    `${c.ip} | ${c.duration}s`
                ).join("<br>")}
            </div>

            <h4>Requests</h4>
            <div class="small">
                ${server.requests.map(r => 
                    `${r.time} - ${r.ip} - ${r.path}`
                ).join("<br>")}
            </div>
        `;

        container.appendChild(div);

        createChart("cpu"+index, "CPU", server.cpu);
        createChart("ram"+index, "RAM", server.ram);
    });
}

function createChart(id, label, value) {
    const ctx = document.getElementById(id);

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: [label, "Free"],
            datasets: [{
                data: [value, 100 - value]
            }]
        },
        options: {
            plugins: {
                legend: { display: false }
            }
        }
    });
}

setInterval(load, 2000);
load();
</script>

</body>
</html>
"""
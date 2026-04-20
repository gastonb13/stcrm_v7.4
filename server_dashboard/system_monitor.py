import psutil
import time
import socket

def get_system_stats():
    return {
        "cpu": psutil.cpu_percent(interval=0.2),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage("/").percent,
        "net_sent": psutil.net_io_counters().bytes_sent,
        "net_recv": psutil.net_io_counters().bytes_recv,
        "connections": len(psutil.net_connections()),
        "boot_time": psutil.boot_time(),
        "hostname": socket.gethostname()
    }

def get_connections():
    conns = psutil.net_connections()
    result = []
    for c in conns[:50]:
        if c.raddr:
            result.append({
                "ip": c.raddr.ip,
                "port": c.raddr.port,
                "status": c.status
            })
    return result
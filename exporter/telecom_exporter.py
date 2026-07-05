#!/usr/bin/env python3
import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    generate_latest,
)

NODES = [
    {"node": "BTS-HCM-01", "region": "south", "type": "ran"},
    {"node": "BTS-HCM-02", "region": "south", "type": "ran"},
    {"node": "BTS-HN-01", "region": "north", "type": "ran"},
    {"node": "CORE-HCM-01", "region": "south", "type": "core"},
    {"node": "TX-LINK-NORTH-SOUTH", "region": "backbone", "type": "transmission"},
    {"node": "TX-LINK-CENTRAL", "region": "central", "type": "transmission"},
]

registry = CollectorRegistry()

g_up = Gauge("telecom_node_up", "Node up (1) / down (0)", ["node", "region", "type"], registry=registry)
g_latency = Gauge("telecom_node_latency_ms", "Latency in ms", ["node", "region", "type"], registry=registry)
g_loss = Gauge("telecom_node_packet_loss_percent", "Packet loss %", ["node", "region", "type"], registry=registry)
g_throughput = Gauge("telecom_node_throughput_mbps", "Throughput Mbps", ["node", "region", "type"], registry=registry)
g_avail = Gauge("telecom_node_availability_percent", "Cumulative availability %", ["node", "region", "type"], registry=registry)
g_jitter = Gauge("telecom_node_jitter_ms", "Jitter ms", ["node", "region", "type"], registry=registry)

c_alerts = Counter("telecom_alerts_received_total", "Alerts received from Alertmanager", ["severity"], registry=registry)

_avail_state = {n["node"]: {"up": 0, "total": 0} for n in NODES}


def _simulate():
    while True:
        for n in NODES:
            labels = (n["node"], n["region"], n["type"])

            is_up = random.random() > 0.02
            g_up.labels(*labels).set(1 if is_up else 0)

            st = _avail_state[n["node"]]
            st["total"] += 1
            if is_up:
                st["up"] += 1
            g_avail.labels(*labels).set(100.0 * st["up"] / st["total"])

            if is_up:
                base_lat = 20 if n["type"] == "transmission" else 40
                g_latency.labels(*labels).set(max(1, random.gauss(base_lat, 30)))
                g_loss.labels(*labels).set(max(0, random.gauss(0.3, 0.6)))
                g_throughput.labels(*labels).set(max(5, random.gauss(200, 60)))
                g_jitter.labels(*labels).set(max(0, random.gauss(5, 3)))
            else:
                g_latency.labels(*labels).set(0)
                g_loss.labels(*labels).set(100)
                g_throughput.labels(*labels).set(0)
                g_jitter.labels(*labels).set(0)

        time.sleep(5)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            output = generate_latest(registry)
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(output)
        elif self.path == "/healthy":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/alert-sink":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length) if length else b""
            try:
                payload = json.loads(body or b"{}")
                for a in payload.get("alerts", []):
                    sev = a.get("labels", {}).get("severity", "unknown")
                    c_alerts.labels(sev).inc()
                    print(f"[NOC alert] {sev}: {a.get('annotations', {}).get('summary', '')}", flush=True)
            except Exception as e:
                print(f"[alert-sink] parse error: {e}", flush=True)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"received")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("EXPORTER_PORT", "9200"))
    threading.Thread(target=_simulate, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Telecom KPI exporter listening on :{port} (/metrics, /alert-sink)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

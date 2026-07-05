# Telecom NOC Monitoring Platform

A Network Operations Center (NOC) style monitoring platform for telecom networks: real-time tracking
of node/link health, severity-based incident alerting, and SLA availability measurement.

The whole stack runs with a single command: `docker compose up`.

---

## Architecture

The platform follows a standard monitoring pipeline, from metric sources through to alerting:

1. **Metric sources** expose data for Prometheus to scrape:
   - `telecom-exporter` — simulated node/link KPIs (latency, packet loss, throughput, availability)
   - `blackbox-exporter` — real ICMP/HTTP probes to internal and upstream targets
   - `node-exporter` — NOC core host metrics
2. **Prometheus** scrapes all sources every 15s and evaluates 8 SLA-driven alert rules.
3. **Grafana** queries Prometheus and renders the auto-provisioned NOC dashboard.
4. **Alertmanager** receives firing alerts, routes them by severity (critical / warning) with
   inhibition, and delivers them via webhook to the NOC alert sink.

| Component | Role | Port |
|-----------|------|------|
| **Prometheus** | Metric scraping, alert rule evaluation, 30-day retention | 9090 |
| **Alertmanager** | Severity-based routing (critical/warning), inhibition | 9093 |
| **Grafana** | NOC dashboard (auto-provisioned) | 3000 |
| **Blackbox Exporter** | Real ICMP/HTTP probes — latency, packet loss, availability | 9115 |
| **Node Exporter** | NOC core host metrics | 9100 |
| **Telecom Exporter** | Custom Python — simulated node/link KPIs + alert webhook sink | 9200 |

---

## Run

```bash
docker compose up -d --build
```

After ~15 seconds the services are ready:

| Interface | URL | Login |
|-----------|-----|-------|
| Grafana (NOC dashboard) | http://localhost:3000 | admin / admin |
| Prometheus | http://localhost:9090 | — |
| Prometheus Alerts | http://localhost:9090/alerts | — |
| Alertmanager | http://localhost:9093 | — |
| Telecom exporter metrics | http://localhost:9200/metrics | — |

The **"Telecom NOC — Overview"** dashboard lives in the *Telecom NOC* folder (auto-loaded).

Stop:

```bash
docker compose down          # keep data
docker compose down -v       # remove volumes too
```

---

## KPIs & Simulated Metrics

The custom exporter models 6 nodes/links (RAN, core, transmission) and exposes:

| Metric | Meaning |
|--------|---------|
| `telecom_node_up` | Node up (1) / down (0) — 2% random down chance per cycle |
| `telecom_node_latency_ms` | Latency (ms) |
| `telecom_node_packet_loss_percent` | Packet loss (%) |
| `telecom_node_throughput_mbps` | Throughput (Mbps) |
| `telecom_node_availability_percent` | Cumulative availability (%) — used for SLA |
| `telecom_node_jitter_ms` | Jitter (ms) |
| `telecom_alerts_received_total` | Alerts delivered from Alertmanager (by severity) |

Blackbox runs **real** probes to `8.8.8.8`, `1.1.1.1` and an internal host for `probe_success` /
`probe_duration_seconds`.

---

## Alert Rules (SLA-driven)

| Alert | Condition | Severity |
|-------|-----------|----------|
| `NodeDown` | `up == 0` for 1m | critical |
| `LinkDown` | ICMP probe fails for 1m | critical |
| `WebsiteDown` | HTTP probe fails for 2m | critical |
| `LinkAvailabilityLow` | availability < 99.9% (carrier-grade SLA) for 10m | critical |
| `HighLatency` | latency > 150 ms for 5m | warning |
| `HighPacketLoss` | packet loss > 1% for 5m | warning |
| `LowThroughput` | throughput < 50 Mbps for 10m | warning |
| `ProbeHighLatency` | real RTT > 200 ms for 5m | warning |

**Routing:** critical → on-call channel (repeat 1h) · warning → secondary channel · `inhibit` suppresses
warnings when a node is already down.

View firing alerts at http://localhost:9090/alerts or http://localhost:9093.

---

## Directory Structure

```
telecom-noc-monitoring/
├── docker-compose.yml
├── prometheus/
│   ├── prometheus.yml
│   └── rules/telecom_alerts.yml
├── alertmanager/alertmanager.yml
├── blackbox/blackbox.yml
├── exporter/
│   ├── telecom_exporter.py
│   ├── requirements.txt
│   └── Dockerfile
└── grafana/
    ├── provisioning/
    └── dashboards/noc-overview.json
```

---

## Skills Demonstrated

`Prometheus` · `Alertmanager` · `Grafana` · `Blackbox Exporter` · `Node Exporter` · `Docker Compose` ·
`PromQL` · `Python` · `SLA / MTTR` · `Network monitoring` · `NOC operations`

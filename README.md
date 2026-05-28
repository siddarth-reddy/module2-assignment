# SmartFactory IoT Assignment — Module 2

**Real-Time Data Analytics for IoT** · Graduate Course

---

## Quick Start

```bash
# 1. Install dependencies and start Docker services
bash setup.sh

# 2. Run MQTT publisher + subscriber (2 terminals)
python -m src.mqtt.publisher       # Terminal 1
python -m src.mqtt.subscriber      # Terminal 2

# 3. Run CoAP server + observer (2 terminals)
python -m src.coap.server          # Terminal 1
python -m src.coap.observer        # Terminal 2

# 4. Run all tests
pytest tests/mqtt/ -v
pytest tests/coap/ -v

# 5. QoS experiment — copy the printed table into report/comparison_report.md Section 5.1
pytest tests/mqtt/test_qos_loss.py -v -s

# 6. Packet capture (run while publisher + CoAP server are running)
bash scripts/capture.sh
```

---

## What is Completed

| File | Status |
|------|--------|
| `src/mqtt/publisher.py` | ✅ Complete |
| `src/mqtt/subscriber.py` | ✅ Complete |
| `src/coap/server.py` | ✅ Complete |
| `src/coap/observer.py` | ✅ Complete |
| `src/amqp/topology.py` |  |
| `src/amqp/producer.py` |  |
| `src/amqp/consumer.py` | |
| `report/comparison_report.md` |  ✅ Complete  |
| `report/packet_analysis.md` |  ✅ Complete  |

---

## Repository Structure

```
module1-assignment/
├── src/
│   ├── mqtt/
│   │   ├── publisher.py      ← Task 1.1  COMPLETED
│   │   └── subscriber.py     ← Task 1.2  COMPLETED
│   ├── coap/
│   │   ├── server.py         ← Task 2.1  COMPLETED
│   │   └── observer.py       ← Task 2.2  COMPLETED
│   └── amqp/
│       ├── topology.py       ← Task 3.1
│       ├── producer.py       ← Task 3.2  
│       └── consumer.py       ← Task 3.3  
├── tests/                    ← 
├── report/
│   ├── comparison_report.md  ← Task 5  COMPLETED 
│   └── packet_analysis.md    ← Task 4  COMPLETED
├── captures/                 ← pcap files go here after capture.sh
├── scripts/capture.sh        ← Task 4 packet capture
├── config/mosquitto.conf
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
└── setup.sh
```

---

## Infrastructure Ports

| Service | Port | Notes |
|---------|------|-------|
| Mosquitto MQTT | 1883 | Start: `docker compose up -d` |
| RabbitMQ AMQP | 5672 | Start: `docker compose up -d` |
| RabbitMQ Management UI | 15672 | http://localhost:15672 guest/guest |
| CoAP server | 5683 (UDP) | Start: `python -m src.coap.server` |

---


*Graduate Course: Real-Time Data Analytics for IoT · Module 2*

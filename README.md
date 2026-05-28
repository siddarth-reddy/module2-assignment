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
| `src/amqp/topology.py` | ⛔ Skipped (professor said ignore AMQP) |
| `src/amqp/producer.py` | ⛔ Skipped |
| `src/amqp/consumer.py` | ⛔ Skipped |
| `report/comparison_report.md` | ✏️ Fill in your name + real QoS test numbers |
| `report/packet_analysis.md` | ✏️ Fill in `__` blanks from tshark output |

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
│       ├── topology.py       ← Task 3.1  SKIPPED (professor instruction)
│       ├── producer.py       ← Task 3.2  SKIPPED
│       └── consumer.py       ← Task 3.3  SKIPPED
├── tests/                    ← DO NOT MODIFY
├── report/
│   ├── comparison_report.md  ← Task 5  fill in name + real numbers
│   └── packet_analysis.md    ← Task 4  fill in tshark values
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

## Things YOU Still Need to Do Before Submitting

1. **Run `pytest tests/mqtt/test_qos_loss.py -v -s`** and copy the printed table into `report/comparison_report.md` Section 5.1 (replace the sample numbers)
2. **Run `bash scripts/capture.sh`** (with publisher + CoAP server running) to produce `captures/mqtt.pcap` and `captures/coap.pcap`
3. **Open each pcap with tshark** and fill in the `__` blanks in `report/packet_analysis.md`
4. **Add your name and student ID** at the top of `report/comparison_report.md`
5. **Run `pytest tests/coap/test_proxy.py -v -s`** and fill in Section 5.2 HTTP header values
6. Push to GitHub and submit the repo URL on Canvas

---

*Graduate Course: Real-Time Data Analytics for IoT · Module 2*

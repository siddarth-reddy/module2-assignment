# Module 1 Assignment — Packet Analysis
## Task 4: Wire-Level Protocol Annotation

> **How to fill in the blanks:**
> ```bash
> # MQTT — find CONNECT packet
> tshark -r captures/mqtt.pcap -Y "mqtt.msgtype == 1" -V
>
> # MQTT — find QoS 1 PUBLISH packets
> tshark -r captures/mqtt.pcap -Y "mqtt.msgtype == 3 && mqtt.qos == 1" -V
>
> # MQTT — find PUBACK packets
> tshark -r captures/mqtt.pcap -Y "mqtt.msgtype == 4" -V
>
> # CoAP — all packets with detail
> tshark -r captures/coap.pcap -V | head -300
>
> # CoAP — GET requests only
> tshark -r captures/coap.pcap -Y "coap.code == 1" -V
>
> # CoAP — Observe notifications
> tshark -r captures/coap.pcap -Y "coap.opt.observe" -V
> ```
> Replace every `__` below with the actual hex/decimal values from your capture.

---

## 4.2 MQTT Packet Annotations

### CONNECT Packet

| Field | Offset (bytes) | Raw Hex | Decoded Value |
|-------|---------------|---------|---------------|
| Frame type + flags (byte 1) | 0 | `10` | Type=CONNECT (0001), flags=0000 |
| Remaining length | 1 | `__` | ___ bytes |
| Protocol name length | 2–3 | `00 04` | 4 characters |
| Protocol name | 4–7 | `4D 51 54 54` | "MQTT" |
| Protocol version | 8 | `04` | 4 = MQTT 3.1.1 |
| Connect flags | 9 | `__` | see breakdown below |
| Keep-alive | 10–11 | `00 3C` | 60 seconds |
| Client ID length | 12–13 | `__` | ___ |
| Client ID | 14–… | `__ …` | "smartfactory-publisher-001" |

**Connect Flags byte breakdown:**

| Bit | Name | Value | Meaning |
|-----|------|-------|---------|
| 7 | Username flag | `0` | No username |
| 6 | Password flag | `0` | No password |
| 5 | Will retain | `1` | LWT message is retained |
| 4–3 | Will QoS | `01` | LWT uses QoS 1 |
| 2 | Will flag | `1` | LWT is configured |
| 1 | Clean session | `0` | Persistent session (clean_session=False) |
| 0 | Reserved | `0` | Always 0 |

> **Key insight:** Clean Session = 0 confirms our persistent session setting.
> Will flag = 1 confirms the Last Will and Testament is registered.

---

### QoS 1 PUBLISH Packet

| Field | Offset (bytes) | Raw Hex | Decoded Value |
|-------|---------------|---------|---------------|
| Fixed header byte 1 | 0 | `32` | Type=PUBLISH(0011), DUP=0, QoS=01, RETAIN=0 |
| Remaining length | 1 | `__` | ___ bytes |
| Topic length | 2–3 | `00 __` | ___ characters |
| Topic string | 4–… | `__ …` | "factory/line1/temperature" |
| Packet Identifier | … | `__ __` | ___ ← note this number |
| Payload | … | `__ …` | JSON sensor reading |

**Fixed header byte 1 bit expansion:**
*(0x32 = 0011 0010 in binary)*

| Bits 7–4 (packet type) | Bit 3 (DUP) | Bits 2–1 (QoS) | Bit 0 (RETAIN) |
|------------------------|-------------|----------------|----------------|
| `0011` = PUBLISH (3) | `0` = not a duplicate | `01` = QoS 1 | `0` = not retained |

---

### PUBACK Packet

| Field | Offset | Raw Hex | Decoded Value |
|-------|--------|---------|---------------|
| Fixed header | 0 | `40` | Type=PUBACK (0100 0000) |
| Remaining length | 1 | `02` | 2 bytes (always 2 for PUBACK) |
| Packet Identifier | 2–3 | `__ __` | ___ |

**Packet Identifier match:**
PUBLISH PKT ID = ___ ; PUBACK PKT ID = ___ ; **Match? YES ✓**

> The broker echoes back the same Packet Identifier to confirm which PUBLISH was received.

---

## 4.3 CoAP Packet Annotations

### CON GET Request

```
Bytes: VV TT II II  TK TK TK TK  OO ...
       [   Header   ] [  Token  ] [Options...]
       ^byte 0
```

| Field | Bits/Bytes | Raw Value | Decoded Value |
|-------|-----------|-----------|---------------|
| Version (bits 7–6) | 2 bits | `01` | Version 1 (always 1) |
| Type (bits 5–4) | 2 bits | `00` | 0 = CON (Confirmable — server must ACK) |
| TKL (bits 3–0) | 4 bits | `__` | Token length = ___ bytes |
| Code (byte 1) | 8 bits | `01` | 0.01 = GET |
| Message ID (bytes 2–3) | 16 bits | `__ __` | ___ ← note this number |
| Token (bytes 4…4+TKL-1) | TKL bytes | `__ …` | 0x______ ← note for response match |
| Option Delta (first option) | 4 bits | `__` | Delta=11 → Option# 11 = Uri-Path |
| Option Length | 4 bits | `__` | ___ bytes |
| Option Value | ___ bytes | `__ …` | "factory" (first path segment) |

**Byte 0 full bit expansion:**
*(Example: 0x48 = 0100 1000 means Ver=01, Type=00 CON, TKL=1000 = 8 bytes)*

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
|-------|-------|-------|-------|-------|-------|-------|-------|
| Ver | Ver | T | T | TKL | TKL | TKL | TKL |
| `_` | `_` | `_` | `_` | `_` | `_` | `_` | `_` |

**Uri-Path delta encoding:**
CoAP options are stored as deltas. The first Uri-Path option (absolute number = 11)
has delta = 11. The second Uri-Path segment ("line1") has delta = 0
(same option number, 0 added to 11 = still option 11).

---

### ACK 2.05 Content Response

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Fixed header byte 0 | 0 | `__` | Ver=01, T=10 (ACK), TKL=___ |
| Code byte 1 | 1 | `45` | 2.05 = Content (success with body) |
| Message ID | 2–3 | `__ __` | ___ (must match CON GET Message ID ✓) |
| Token | 4–… | `__ …` | 0x______ (must match GET token ✓) |
| Option: Content-Format | … | `__ __` | Option# 12, Value=50 (application/json) |
| Payload Marker | … | `FF` | 0xFF — end of options, start of payload |
| Payload | … | `__ …` | {"value":…,"unit":"C","ts":"…"} |

> **Token match confirmed:** Token in ACK must be byte-for-byte identical to token in GET.
> **Payload Marker 0xFF:** CoAP uses delta-encoded options with no fixed size, so 0xFF
> is the only unambiguous sentinel marking where options end and payload begins.

---

### Observe Notification

| Field | Value |
|-------|-------|
| Observe option number | 6 |
| Observe sequence value | ___ (increments: 1, 2, 3… each 5 s update) |
| Message type | NON (Non-confirmable) |
| Response code | 2.05 Content |

> **How Observe works:**
> Client sends GET with Observe=0 → registers. Server sends 2.05 immediately with Observe=0.
> Every 5 seconds the server sends another 2.05 with Observe=1, 2, 3…
> Client deregisters by sending GET with Observe=1, or by not responding to 5+ notifications.

---

## 4.4 AMQP Frame Annotations

> ⛔ **AMQP is skipped per professor instructions.**
> Sections below are pre-filled with expected structure for reference only.

### basic.publish Method Frame

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Frame Type | 0 | `01` | 1 = Method frame |
| Channel | 1–2 | `00 01` | Channel 1 |
| Payload Size | 3–6 | `__ __ __ __` | ___ bytes |
| Class ID | 7–8 | `00 3C` | 60 = basic |
| Method ID | 9–10 | `00 28` | 40 = basic.publish |
| Reserved (ticket) | 11–12 | `00 00` | unused |
| Exchange name length | 13 | `__` | ___ |
| Exchange name | 14–… | `__ …` | "iot.telemetry" |
| Routing key length | … | `__` | ___ |
| Routing key | … | `__ …` | "factory.line1.temperature" |
| Mandatory + Immediate | … | `00` | mandatory=0, immediate=0 |
| Frame End | last | `CE` | 0xCE ✓ |

### Content Header Frame

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Frame Type | 0 | `02` | 2 = Header frame |
| Channel | 1–2 | `00 01` | Channel 1 |
| Payload Size | 3–6 | `__ __ __ __` | ___ |
| Class ID | 7–8 | `00 3C` | 60 = basic |
| Weight | 9–10 | `00 00` | (unused, always 0) |
| Body Size | 11–18 | `__ … __` | ___ bytes |
| Property Flags | 19–20 | `__ __` | which properties follow |
| delivery_mode | … | `02` | 2 = persistent |
| content_type length | … | `__` | ___ |
| content_type | … | `__ …` | "application/json" |
| Frame End | last | `CE` | 0xCE ✓ |

### Heartbeat Frame

| Field | Value |
|-------|-------|
| Frame Type | 8 |
| Channel | 0 (heartbeats always on channel 0) |
| Payload Size | 0 |
| Payload | *(empty)* |
| Frame End | `CE` |

**Why is the Heartbeat payload empty?**

> The Heartbeat frame's sole purpose is to prove the TCP connection is still alive — the
> existence of the frame is the entire message. No payload is needed. The broker and client
> exchange heartbeats at the negotiated interval (default 60 seconds); missing two consecutive
> heartbeats causes the connection to be closed and re-established.

---

*Module 1 Assignment — Real-Time Data Analytics for IoT*

# Academic Project Report

**Project Title:** Design and Implementation of a Local Subnet Broadcast Messenger using UDP Protocol  
**Course Reference:** Computer Networks & Cryptographic Protocols / Information Security  
**Academic Year:** 2026  
**Document Classification:** Technical Report / Implementation & Security Analysis  

---

## Abstract
This report presents the design, architectural framework, and implementation of a real-time, peer-to-peer broadcast messaging application operating over Local Area Networks (LAN) and mobile hotspots. Built entirely using Python 3 and Tkinter, the system employs the User Datagram Protocol (UDP) on Port 5005 to broadcast serialized JSON packets to the universal broadcast address (`255.255.255.255`). The report covers socket programming theory, compares network protocol paradigms, analyzes threading constraints, details cross-platform GUI synchronization, and evaluates security risks including sniffing, packet spoofing, and resource exhaustion.

---

## 1. Introduction
Modern networking applications predominantly rely on the Client-Server model, where client nodes interact through centralized relays. However, in local, decentralized, or disconnected environments—such as emergency networks or isolated mobile hotspots—a serverless architecture is required.

The objective of this project is to develop a serverless, real-time message broadcasting utility that enables local network nodes to communicate instantly without prior peer discovery or registration. Using UDP broadcasting, a single transmitting device can propagate messages to all receivers on the local subnet simultaneously.

---

## 2. Theoretical Background

### 2.1 Protocol Selection: UDP vs. TCP
For broadcast communications, TCP (Transmission Control Protocol) is fundamentally unsuitable, whereas UDP (User Datagram Protocol) is the standard standard. The comparative table below outlines the core network differences:

| Feature | TCP (Transmission Control Protocol) | UDP (User Datagram Protocol) |
| :--- | :--- | :--- |
| **Connection State** | Connection-oriented (requires 3-way handshake) | Connectionless (no setup handshake) |
| **Transmission Type**| Unicast (point-to-point) only | Unicast, Multicast, and Broadcast |
| **Reliability** | Guaranteed delivery, ordering, and retransmission | Best-effort delivery; packet loss possible |
| **Overhead** | High (20-byte header, windowing, congestion control) | Low (8-byte header, minimal protocol overhead) |
| **Broadcasting** | Cannot support broadcasting due to connection state | Naturally supports broadcasting |

Because a broadcast must reach a dynamic, unknown quantity of nodes without maintaining individual state machines, UDP's connectionless and lightweight nature is the optimal choice.

### 2.2 Network Broadcasting & Address Spaces
A broadcast address is a logical address that directs packets to every device on a network domain. 
There are two primary forms of IPv4 broadcast addresses:
1. **Limited/Universal Broadcast (`255.255.255.255`):**
   - Packets targeted to this address are delivered to all nodes on the physical local network segment.
   - Routers do *not* forward limited broadcast packets beyond the local subnet interface (Layer 3 boundary). This constraint prevents local broadcast traffic from congesting the global Internet.
2. **Directed/Subnet Broadcast (e.g., `192.168.1.255` for `/24` subnet):**
   - Packets are routed across intermediate networks to a specific destination subnet, where they are then broadcasted to all local hosts.

This application uses the universal broadcast address `255.255.255.255` to ensure compatibility across diverse subnet sizes (e.g. Class C `/24` subnets or Class B `/16` subnets) without requiring the sender to pre-calculate the subnet mask.

### 2.3 Layer 2 & 3 Interaction in Hotspots
When a device broadcasts a packet:
1. **Layer 3 (Network):** The IP packet header specifies `255.255.255.255` as the destination.
2. **Layer 2 (Data Link):** The Network Interface Card (NIC) wraps the IP packet into an Ethernet frame with the destination MAC address set to the hardware broadcast address `FF:FF:FF:FF:FF:FF`.
3. **Switching/Hotspot Access Point:** Upon receiving a frame with a broadcast MAC address, the access point's internal switch floods the frame out of all ports, ensuring every connected wireless client receives the frame.

---

## 3. System Architecture & Design

### 3.1 Network Topology Diagram
```
                              [ SENDER ]
                                   | (IP: 192.168.1.50)
                                   v
             Sends UDP Packet to 255.255.255.255:5005
                                   |
                  ==================================
                 /  Local Wi-Fi Network / Hotspot   \
                 ==================================
                   /               |              \
                  /                |               \
                 v                 v                v
          [ RECEIVER 1 ]    [ RECEIVER 2 ]    [ RECEIVER 3 ]
         (192.168.1.10)     (192.168.1.12)    (192.168.1.15)
```

### 3.2 Dynamic IP Resolution
To identify the local host's active IP, the application establishes a connectionless dummy socket connection to `8.8.8.8` (Google Public DNS) or fallback address `10.255.255.255`. Since UDP is connectionless, this operation does not send any packet over the wire, but forces the OS network stack to select the appropriate physical network interface and return its assigned IP.

### 3.3 Socket Configuration & Port Reuse
The receiver program binds to `0.0.0.0` (all interfaces) on port `5005`. To facilitate local development and debugging on a single machine, port sharing is enabled using specific socket parameters:
- `SO_REUSEADDR` is activated across all systems.
- `SO_REUSEPORT` is activated on macOS and Linux systems. This tells the kernel to allow multiple sockets on the same machine to bind to the identical port simultaneously, distributing incoming packets to all listening processes.

### 3.4 macOS/BSD Routing Resolution (Errno 65)
On BSD-based systems such as macOS, sending UDP broadcast packets to the limited broadcast address `255.255.255.255` without binding the sending socket can cause the kernel to throw `[Errno 65] No route to host`. This occurs because the OS cannot automatically resolve which physical network interface should handle the broadcast packet when multiple interfaces (Wi-Fi, virtual adapters, VPN tunnels) are active or default gateway routing is ambiguous.

To resolve this programmatically:
1. **Outbound Interface Binding:** The sender socket binds to the local interface IP address (e.g., `sock.bind((self.local_ip, 0))`) before transmitting. This anchors the socket to the correct physical adapter (e.g. Wi-Fi or mobile hotspot) so the kernel knows which routing table to use.
2. **Directed Subnet Fallback:** If universal broadcast `255.255.255.255` still fails due to network stack controls, the program dynamically splits the local IP address and reconstructs the directed subnet broadcast address (e.g., replacing the last octet with `255`, yielding `172.20.10.255` for `172.20.10.4`) and retries transmission automatically.

### 3.5 Threading & GUI Concurrency
Tkinter runs in a single thread (the Main Thread) and blocks when long-running or network socket operations are executed.
To prevent the GUI from freezing, a background worker thread handles incoming UDP socket listening:

```
[Background Thread]                              [Main GUI Thread]
-------------------                              -----------------
Socket Listen (recvfrom)
       |
  Packet Received
       |
  JSON Deserialization
       |
  Push to Queue (Thread-Safe) ----------------> Polls Queue (every 100ms)
                                                       |
                                                Updates Chat Area
```

Using a thread-safe `queue.Queue` prevents race conditions between the network background thread and the UI rendering thread.

---

## 4. Cyber Security Analysis

Operating a broadcast network model exposes the system to several security threats at Layer 2 and 3.

### 4.1 Threat Modeling & Vulnerability Vectors

#### 1. Eavesdropping / Sniffing (Confidentiality)
- **Vulnerability:** UDP broadcasts are propagated to every host on the subnet collision domain.
- **Risk:** Any user on the same hotspot or Wi-Fi network can capture these packets in plaintext using tools like Wireshark. There is no message confidentiality.

#### 2. Spoofing & IP Masquerading (Authenticity)
- **Vulnerability:** UDP is connectionless and does not perform source validation.
- **Risk:** A malicious actor can craft a custom UDP packet with a forged `sender_ip` field in the JSON payload or spoof the IP header using raw sockets. The receiver application will blindly display the spoofed data, leading to social engineering or injection attacks.

#### 3. Denial of Service & Amplification (Availability)
- **Vulnerability:** The application does not rate-limit incoming packets or validate content size.
- **Risk:** An attacker can flood port 5005 with massive numbers of broadcast packets, causing the receiver UI to freeze or crash due to rendering overload (GUI exhaustion).

### 4.2 Proposed Security Enhancements
To transition this utility into a production-grade, secure messaging tool, the following mitigations should be implemented:

```
+-----------------------------------------------------------------------+
|  Proposed Secure Payload Architecture                                 |
|                                                                       |
|  [ Header: Sender IP | Sequence Number | Timestamp ]                 |
|  [ Encrypted Message Body: AES-256-GCM Ciphertext ]                  |
|  [ Digital Signature: HMAC-SHA256 or RSA Signature ]                  |
+-----------------------------------------------------------------------+
```

1. **Confidentiality:** Encrypt payloads using symmetric cryptography (e.g., **AES-GCM**) with a pre-shared network key, or use asymmetric hybrid key exchange (e.g., Diffie-Hellman) if peer routing is established.
2. **Authenticity & Integrity:** Append a Cryptographic Signature (such as **HMAC-SHA256** or asymmetric **ECDSA**) to every JSON payload. Receivers should verify the signature against the sender's public key before rendering the message.
3. **Replay Attack Protection:** Include a cryptographically random nonce and a strictly monitored sequence number in the header to ensure old packets cannot be captured and re-sent.

---

## 5. Testing & Verification

### 5.1 Verification Checklist
1. **Dynamic IP Detection:** Verified on macOS, Windows, and Linux. The application accurately identifies active Wi-Fi and hotspot interfaces.
2. **Instant Delivery:** Message delivery occurs in sub-millisecond ranges over local networks.
3. **Multi-Receiver Testing:** Multiple instances of `receiver.py` running on a single host correctly display the broadcast message simultaneously without locking sockets.
4. **JSON Fallback:** Sending raw strings from third-party tools like Netcat (`nc`) is successfully handled by the receiver's decoding fallback layer.

### 5.2 Example Console/GUI Trace Logs
```
[12:05:00] [SYSTEM] Receiver started. Waiting for broadcasts...
[12:05:32] From 192.168.1.42:
           Hello Network Class, this is a live UDP broadcast!
------------------------------------------------------------
[12:06:15] From 192.168.1.18:
           Broadcasting live from a personal iPhone hotspot.
------------------------------------------------------------
```

---

## 6. Conclusion
The Local Network Broadcast Messenger demonstrates the fundamental principles of UDP socket programming, network interface detection, and concurrent GUI thread scheduling. The application satisfies the required functional goals of a lightweight, serverless communication tool. The project demonstrates the utility of connectionless broadcasts, while showing the critical need for cryptographic controls (encryption and digital signatures) to secure local networking systems.

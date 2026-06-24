# Local Network Broadcast Messenger

A production-ready, real-time local network messaging application built using Python 3, Tkinter, and UDP socket broadcasting. It allows a sender to broadcast messages to all receiver instances listening on the same local network subnet (e.g., Wi-Fi network or personal hotspot) instantly on port **5005**.

```
   +-----------------------+              +-----------------------+
   |   Sender (sender.py)  |              | Receiver (receiver.py)|
   |                       |              |                       |
   |   [GUI Msg Entry]     |              |   [Scrollable Chat]   |
   |          |            |              |           ^           |
   |          v            |              |           | Queue     |
   |  JSON Serialization   |              |   GUI Queue Polling   |
   |          |            |              |           ^           |
   |          v            |              |           |           |
   |  UDP Broadcast Socket |              | Background Listener   |
   +----------|------------+              +-----------^-----------+
              |                                       |
              |     UDP Broadcast (Port 5005)         |
              +---------------------------------------+
                                |
                                v
               [ Subnet Broadcast: 255.255.255.255 ]
                                |
               +----------------+----------------+
               |                                 |
               v (Device 1)                      v (Device 2)
       +---------------+                 +---------------+
       |  Receiver #1  |                 |  Receiver #2  |
       +---------------+                 +---------------+
```

---

## Technical Specifications
- **Programming Language:** Python 3 (3.6+)
- **Graphical User Interface (GUI):** Tkinter (Built-in)
- **Protocol:** UDP (User Datagram Protocol) Broadcast
- **Port Number:** 5005
- **Dependencies:** Built-in libraries only (`socket`, `threading`, `json`, `queue`, `tkinter`)
- **Port Sharing Support:** Enabled (via `SO_REUSEADDR` & `SO_REUSEPORT`) to run multiple receivers on the same machine.

---

## Installation

This application runs entirely on Python's built-in standard libraries. No external packages (like `pip`) are required.

### 1. Prerequisites
Ensure Python 3 is installed on your system. You can verify this by running:
```bash
python3 --version
```

### 2. OS-Specific Requirements
- **macOS / Windows:** Python installers bundle Tkinter automatically.
- **Linux (Ubuntu/Debian):** Tkinter may not be pre-installed on some Linux distributions. Install it manually using your package manager:
  ```bash
  sudo apt-get update
  sudo apt-get install python3-tk
  ```

---

## Running the Application

### Method A: Single-Machine Testing (Easiest Verification)
Because the receiver utilizes socket port-sharing flags (`SO_REUSEPORT` on macOS/Linux and `SO_REUSEADDR` on Windows), you can run multiple receivers on the same machine to verify the network broadcasting functionality.

1. **Start the first receiver instance:**
   ```bash
   python3 receiver.py
   ```
2. **Start a second receiver instance (optional, in a new terminal window):**
   ```bash
   python3 receiver.py
   ```
3. **Start the sender instance (in a third terminal window):**
   ```bash
   python3 sender.py
   ```
4. **Broadcast a message:** Type a message into the sender app interface and click **"Send Broadcast"**. The message will appear instantly in **both** receiver windows.

### Method B: Testing Across Multiple Devices (Real Network Test)
To verify wireless broadcast capabilities over a physical network:
1. Connect all testing devices (laptops or desktops) to the **same Wi-Fi router** or **personal mobile hotspot**.
2. Run `python3 receiver.py` on all listening computers.
3. Run `python3 sender.py` on the computer acting as the sender.
4. Keep note of the interface IP displayed on each application window to confirm they reside on the same subnet (e.g. `192.168.1.X` or `172.20.10.X`).
5. Send a message from the sender. All receivers on the network will display the message instantly.

---

## Troubleshooting Guide

If receivers are not displaying messages, check the following common issues:

### 1. Active VPNs and Virtual Adapters
- **Issue:** Virtual Private Networks (VPNs) or virtualization software (Docker, VirtualBox, VMware) create virtual network adapters that can capture default UDP broadcast routes.
- **Solution:** Temporarily **disable all VPNs** and disconnect from virtual adapters. Use the **"Refresh IP"** button on the sender to verify that the active IP interface matches your physical Wi-Fi/Ethernet address subnet.

### 2. Access Point (AP) / Hotspot Isolation
- **Issue:** Many enterprise Wi-Fi networks and some mobile hotspots enable **"AP Isolation"** (also known as Client Isolation or Guest Network Mode). This security feature blocks wireless clients from directly communicating with one another.
- **Solution:** Use a personal mobile hotspot (iOS or Android) to conduct testing, as they typically have AP isolation disabled by default, permitting local network peer-to-peer broadcast traffic.

### 3. Firewalls Blocking UDP Port 5005
- **Issue:** OS-level firewalls often intercept and block incoming UDP packets on unprivileged ports.
- **Solutions:**
  - **macOS:** Go to *System Settings > Network > Firewall* and ensure python3 is permitted to accept incoming network connections, or temporarily disable the firewall for testing.
  - **Windows:** If prompted by Windows Defender Firewall, check the boxes to allow python to communicate on both **Private** and **Public** networks.
  - **Linux:** If you are running `ufw`, permit port 5005:
    ```bash
    sudo ufw allow 5005/udp
    ```

---

## Network Architecture & Data Payload
Messages are transmitted as UTF-8 encoded text containing serialized JSON:
```json
{
  "sender_ip": "192.168.1.15",
  "timestamp": "2026-06-23 00:08:40",
  "message": "Hello Local Subnet!"
}
```
This structured format ensures that receiver nodes can parse, validate, and separate sender metadata from the message contents.

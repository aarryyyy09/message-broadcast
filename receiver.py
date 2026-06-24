#!/usr/bin/env python3
"""
Local Network Broadcast Messenger - Receiver Application
Author: Senior Python Network Engineer
Description: A production-ready Python Tkinter GUI application that listens for UDP broadcast
             messages on Port 5005. It features port-sharing (allowing multiple receivers on the
             same machine), thread-safe queue updates, and a styled scrollable message display.
"""

import socket
import datetime
import json
import threading
import queue
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import scrolledtext

# Configuration Constants
DEFAULT_PORT = 5005

class ReceiverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Local Network Broadcast Messenger - Receiver")
        self.root.geometry("650x550")
        self.root.configure(bg="#1e1e2e")  # Premium Mocha dark theme background
        self.root.resizable(True, True)

        # Threading and Network Controls
        self.running = True
        self.msg_queue = queue.Queue()
        self.local_ip = self.detect_local_ip()

        # Design custom font structures
        self.title_font = tkfont.Font(family="Helvetica", size=16, weight="bold")
        self.header_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        self.label_font = tkfont.Font(family="Helvetica", size=11, weight="normal")
        self.bold_label_font = tkfont.Font(family="Helvetica", size=11, weight="bold")
        self.chat_font = tkfont.Font(family="Helvetica", size=11)
        self.chat_bold_font = tkfont.Font(family="Helvetica", size=11, weight="bold")
        self.status_font = tkfont.Font(family="Helvetica", size=10, weight="normal")

        # Set up GUI layouts
        self.create_widgets()

        # Bind window closing protocol for graceful cleanup
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Start the background receiver socket listener
        self.start_receiver_thread()

        # Start the GUI polling loop to consume messages from background queue
        self.poll_queue()

    def detect_local_ip(self):
        """
        Dynamically detects the host's active local IP address.
        Maintains consistency with the sender's interface detection method.
        """
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except Exception:
            try:
                s.connect(("10.255.255.255", 1))
                ip = s.getsockname()[0]
            except Exception:
                ip = "127.0.0.1"
        finally:
            s.close()
        return ip

    def create_widgets(self):
        # 1. Header Area
        header_frame = tk.Frame(self.root, bg="#252538", height=60)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        title_lbl = tk.Label(
            header_frame, 
            text="BROADCAST RECEIVER", 
            fg="#a6e3a1",  # Pastel Green Accent
            bg="#252538", 
            font=self.title_font
        )
        title_lbl.pack(side="left", padx=20, pady=15)

        self.status_pill = tk.Label(
            header_frame, 
            text="LISTENING", 
            fg="#11111b", 
            bg="#a6e3a1",  # Active green accent pill
            font=self.header_font,
            padx=10,
            pady=3
        )
        self.status_pill.pack(side="right", padx=20, pady=15)

        # 2. System Status Bar / Network Info Panel
        info_frame = tk.Frame(self.root, bg="#1e1e2e")
        info_frame.pack(fill="x", padx=20, pady=15)
        info_frame.columnconfigure(1, weight=1)

        ip_lbl = tk.Label(info_frame, text="Listening Address:", fg="#a6adc8", bg="#1e1e2e", font=self.label_font)
        ip_lbl.grid(row=0, column=0, sticky="w", pady=2)

        ip_val_lbl = tk.Label(
            info_frame, 
            text=f"0.0.0.0 (All interfaces) : {DEFAULT_PORT}", 
            fg="#f38ba8", 
            bg="#1e1e2e", 
            font=self.bold_label_font
        )
        ip_val_lbl.grid(row=0, column=1, sticky="w", padx=10, pady=2)

        host_ip_lbl = tk.Label(info_frame, text="Your Interface IP:", fg="#a6adc8", bg="#1e1e2e", font=self.label_font)
        host_ip_lbl.grid(row=1, column=0, sticky="w", pady=2)

        host_ip_val_lbl = tk.Label(info_frame, text=self.local_ip, fg="#cdd6f4", bg="#1e1e2e", font=self.bold_label_font)
        host_ip_val_lbl.grid(row=1, column=1, sticky="w", padx=10, pady=2)

        # Clear Chat Button
        clear_btn = tk.Button(
            info_frame,
            text="Clear Log",
            command=self.clear_chat,
            bg="#313244",
            fg="#cdd6f4",
            activebackground="#45475a",
            activeforeground="#cdd6f4",
            font=self.header_font,
            relief="flat",
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2"
        )
        clear_btn.config(highlightbackground="#1e1e2e")
        clear_btn.grid(row=0, column=2, rowspan=2, sticky="e", padx=5)

        # 3. Main Chat History / Message Display Area (Scrollable Text)
        chat_frame = tk.Frame(self.root, bg="#1e1e2e")
        chat_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        self.chat_area = scrolledtext.ScrolledText(
            chat_frame,
            wrap="word",
            bg="#181825",
            fg="#cdd6f4",
            insertbackground="#cdd6f4",
            font=self.chat_font,
            relief="flat",
            bd=0,
            highlightbackground="#313244",
            highlightthickness=1,
            padx=12,
            pady=12,
            state="disabled"  # Start read-only
        )
        self.chat_area.pack(fill="both", expand=True)

        # Set up modern text styles/tags for different sections of the chat message block
        self.chat_area.tag_configure("timestamp", foreground="#7f849c", font=self.status_font)
        self.chat_area.tag_configure("ip", foreground="#89b4fa", font=self.chat_bold_font)
        self.chat_area.tag_configure("msg", foreground="#cdd6f4", font=self.chat_font)
        self.chat_area.tag_configure("sys", foreground="#a6e3a1", font=self.chat_bold_font)
        self.chat_area.tag_configure("divider", foreground="#313244", font=self.chat_font)

        # Log initial system startup message in the UI
        self.log_system_message("Receiver started. Waiting for broadcasts...")

    def log_system_message(self, message):
        """Helper to append a colored system log message in the scrollable log area."""
        self.chat_area.config(state="normal")
        now = datetime.datetime.now().strftime("%H:%M:%S")
        self.chat_area.insert("end", f"[{now}] ", "timestamp")
        self.chat_area.insert("end", "[SYSTEM] ", "sys")
        self.chat_area.insert("end", f"{message}\n", "msg")
        self.chat_area.insert("end", "-" * 60 + "\n", "divider")
        self.chat_area.config(state="disabled")
        self.chat_area.see("end")

    def clear_chat(self):
        """Clears the message log window."""
        self.chat_area.config(state="normal")
        self.chat_area.delete("1.0", "end")
        self.chat_area.config(state="disabled")
        self.log_system_message("Log cleared. Awaiting new broadcasts...")

    def start_receiver_thread(self):
        """Initializes and runs the listener socket thread."""
        self.thread = threading.Thread(target=self.receive_loop, daemon=True)
        self.thread.start()

    def receive_loop(self):
        """
        Runs on background worker thread.
        Sets up port-sharing, binds to port, and listens for UDP packets.
        """
        # Create an IPv4 UDP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # Configure Port Sharing (critical for running multiple instances on one host)
        # SO_REUSEADDR allows binding to local address if currently in TIME_WAIT state
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            # SO_REUSEPORT allows multiple processes to bind to the exact same port (macOS/Linux)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except AttributeError:
            # SO_REUSEPORT is not supported natively by Windows OS, so we catch the attribute error
            pass

        try:
            # Bind to empty string '' (which evaluates to INADDR_ANY/0.0.0.0) on port 5005
            sock.bind(("", DEFAULT_PORT))
        except Exception as e:
            # Report initialization errors to the queue
            self.msg_queue.put({"error": f"Failed to bind to port {DEFAULT_PORT}: {e}"})
            sock.close()
            return

        # Set socket timeout to 1 second so the blocking recvfrom operation terminates
        # regularly to check if the main Tkinter thread is still active (running == True)
        sock.settimeout(1.0)

        while self.running:
            try:
                # Buffer size of 4096 bytes is sufficient for network broadcasts
                data, addr = sock.recvfrom(4096)
                
                # Try parsing JSON payload
                try:
                    payload = json.loads(data.decode("utf-8"))
                    self.msg_queue.put(payload)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # Handle raw/malformed text fallback packets from standard netcat/socket tools
                    fallback_payload = {
                        "sender_ip": addr[0],
                        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "message": data.decode("utf-8", errors="replace")
                    }
                    self.msg_queue.put(fallback_payload)

            except socket.timeout:
                # Timeout occurred; loop resumes and checks self.running status
                continue
            except Exception as e:
                # If socket is closed or experiences fatal interface drop
                if self.running:
                    self.msg_queue.put({"error": f"Socket error: {e}"})
                break

        sock.close()

    def poll_queue(self):
        """
        Periodically checks the thread-safe queue.
        Executed exclusively on the main thread, maintaining Tkinter GUI safety.
        """
        try:
            # Process all pending messages currently inside the queue
            while True:
                item = self.msg_queue.get_nowait()
                
                if "error" in item:
                    # Print error in system log or pop dialogue
                    self.log_system_message(f"NETWORK ERROR: {item['error']}")
                    self.status_pill.config(text="ERROR", bg="#f38ba8")
                else:
                    self.display_message(item)
                    
                self.msg_queue.task_done()
        except queue.Empty:
            # Queue is cleared, pass
            pass

        # Schedule next queue check in 100 milliseconds
        if self.running:
            self.root.after(100, self.poll_queue)

    def display_message(self, payload):
        """Appends formatted messages to the GUI chat log area."""
        sender_ip = payload.get("sender_ip", "Unknown IP")
        timestamp = payload.get("timestamp", "")
        message = payload.get("message", "")

        # Format timestamp to show just time if it has full date
        time_display = timestamp
        if " " in timestamp:
            time_display = timestamp.split(" ")[1]

        # Enable text modifications, append data, and disable to enforce read-only
        self.chat_area.config(state="normal")
        
        # 1. Print header containing Timestamp + Sender IP
        self.chat_area.insert("end", f"[{time_display}] ", "timestamp")
        self.chat_area.insert("end", f"From {sender_ip}:\n", "ip")
        
        # 2. Print message body
        self.chat_area.insert("end", f"{message}\n", "msg")
        
        # 3. Print separating divider line
        self.chat_area.insert("end", "-" * 60 + "\n", "divider")
        
        self.chat_area.config(state="disabled")
        
        # Scroll to view the newly added message automatically
        self.chat_area.see("end")

    def on_closing(self):
        """Called when window close event 'X' is triggered. Cleans up threads."""
        if messagebox.askokcancel("Quit", "Do you want to close the Broadcast Receiver?"):
            self.running = False
            # Wait briefly to let socket loop terminate via timeout checking
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ReceiverApp(root)
    root.mainloop()

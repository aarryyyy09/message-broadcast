#!/usr/bin/env python3
"""
Local Network Broadcast Messenger - Sender Application
Author: Senior Python Network Engineer
Description: A production-ready Python Tkinter GUI application that broadcasts text 
             messages to all devices on the same local network subnet using UDP broadcast (Port 5005).
"""

import socket
import datetime
import json
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

# Configuration Constants
DEFAULT_PORT = 5005
BROADCAST_IP = "255.255.255.255"

class SenderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Local Network Broadcast Messenger - Sender")
        self.root.geometry("600x480")
        self.root.configure(bg="#1e1e2e")  # Premium Mocha dark theme background
        self.root.resizable(False, False)

        # Retrieve local IP address
        self.local_ip = self.detect_local_ip()

        # Design modern custom font styles
        self.title_font = tkfont.Font(family="Helvetica", size=16, weight="bold")
        self.header_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        self.label_font = tkfont.Font(family="Helvetica", size=11, weight="normal")
        self.bold_label_font = tkfont.Font(family="Helvetica", size=11, weight="bold")
        self.text_font = tkfont.Font(family="Courier New", size=11)
        self.status_font = tkfont.Font(family="Helvetica", size=10, weight="normal")

        # Set up GUI layouts
        self.create_widgets()
        
    def detect_local_ip(self):
        """
        Dynamically detects the host's active local IP address.
        It does this by establishing a dummy UDP connection to a public IP (8.8.8.8).
        This does not send actual packets over the Internet, but queries the OS routing table 
        to determine the correct interface and IP address used for local network access.
        """
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # Connect to Google Public DNS to find the active outbound network interface
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except Exception:
            # Fallback check if the device is offline or has no gateway (e.g. isolated router or localhost)
            try:
                s.connect(("10.255.255.255", 1))
                ip = s.getsockname()[0]
            except Exception:
                ip = "127.0.0.1"  # Hard fallback to loopback interface
        finally:
            s.close()
        return ip

    def refresh_ip(self):
        """Re-runs IP address detection and updates UI."""
        self.local_ip = self.detect_local_ip()
        self.ip_val_lbl.config(text=self.local_ip)
        self.log_status(f"IP address refreshed: {self.local_ip}", "info")

    def create_widgets(self):
        # 1. Header Area
        header_frame = tk.Frame(self.root, bg="#252538", height=60)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        title_lbl = tk.Label(
            header_frame, 
            text="BROADCAST SENDER", 
            fg="#89b4fa",  # Pastel Blue Accent
            bg="#252538", 
            font=self.title_font
        )
        title_lbl.pack(side="left", padx=20, pady=15)

        status_pill = tk.Label(
            header_frame, 
            text="ONLINE", 
            fg="#11111b", 
            bg="#a6e3a1",  # Pastel Green for active/online status
            font=self.header_font,
            padx=10,
            pady=3
        )
        status_pill.pack(side="right", padx=20, pady=15)

        # 2. Network Information Panel (Info Display)
        info_frame = tk.Frame(self.root, bg="#1e1e2e", bd=0)
        info_frame.pack(fill="x", padx=20, pady=15)

        # Grid styling for alignment
        info_frame.columnconfigure(1, weight=1)

        # Local IP Details
        ip_lbl = tk.Label(info_frame, text="Your Local IP Address:", fg="#a6adc8", bg="#1e1e2e", font=self.label_font)
        ip_lbl.grid(row=0, column=0, sticky="w", pady=4)
        
        self.ip_val_lbl = tk.Label(info_frame, text=self.local_ip, fg="#cdd6f4", bg="#1e1e2e", font=self.bold_label_font)
        self.ip_val_lbl.grid(row=0, column=1, sticky="w", padx=10, pady=4)

        # Refresh IP Button
        refresh_btn = tk.Button(
            info_frame, 
            text="Refresh IP", 
            command=self.refresh_ip,
            bg="#313244", 
            fg="#cdd6f4",
            activebackground="#45475a",
            activeforeground="#cdd6f4",
            font=self.header_font,
            relief="flat",
            bd=0,
            padx=8,
            pady=3,
            cursor="hand2"
        )
        # MacOS compatibility support for colored button borders
        refresh_btn.config(highlightbackground="#1e1e2e")
        refresh_btn.grid(row=0, column=2, sticky="e", pady=4)

        # Broadcast Port Details
        port_lbl = tk.Label(info_frame, text="Broadcast Endpoint:", fg="#a6adc8", bg="#1e1e2e", font=self.label_font)
        port_lbl.grid(row=1, column=0, sticky="w", pady=4)

        port_val_lbl = tk.Label(
            info_frame, 
            text=f"{BROADCAST_IP} : {DEFAULT_PORT}", 
            fg="#f38ba8",  # Pastel Red highlight
            bg="#1e1e2e", 
            font=self.bold_label_font
        )
        port_val_lbl.grid(row=1, column=1, sticky="w", padx=10, pady=4)

        # Divider line
        divider = tk.Frame(self.root, height=1, bg="#313244")
        divider.pack(fill="x", padx=20, pady=5)

        # 3. Message Input Area
        msg_frame = tk.Frame(self.root, bg="#1e1e2e")
        msg_frame.pack(fill="both", expand=True, padx=20, pady=10)

        msg_lbl = tk.Label(msg_frame, text="Type Broadcast Message:", fg="#cdd6f4", bg="#1e1e2e", font=self.bold_label_font)
        msg_lbl.pack(anchor="w", pady=(0, 5))

        # Text input widget with custom styling
        self.msg_text = tk.Text(
            msg_frame, 
            height=6, 
            bg="#181825", 
            fg="#cdd6f4",
            insertbackground="#cdd6f4", # cursor color
            font=self.text_font,
            relief="flat",
            bd=0,
            highlightbackground="#313244",
            highlightthickness=1,
            padx=10,
            pady=10
        )
        self.msg_text.pack(fill="both", expand=True)
        self.msg_text.bind("<KeyRelease>", self.update_char_count)

        # Character Counter and Action Panel
        action_frame = tk.Frame(msg_frame, bg="#1e1e2e")
        action_frame.pack(fill="x", pady=(10, 0))

        self.char_count_lbl = tk.Label(action_frame, text="0 characters", fg="#7f849c", bg="#1e1e2e", font=self.status_font)
        self.char_count_lbl.pack(side="left")

        # Broadcast button
        self.send_btn = tk.Button(
            action_frame,
            text="Send Broadcast 🚀",
            command=self.send_broadcast_threaded,
            bg="#89b4fa",
            fg="#11111b",
            activebackground="#b4befe",
            activeforeground="#11111b",
            font=self.bold_label_font,
            relief="flat",
            bd=0,
            padx=20,
            pady=8,
            cursor="hand2"
        )
        self.send_btn.config(highlightbackground="#1e1e2e")
        self.send_btn.pack(side="right")

        # 4. Status Bar
        self.status_frame = tk.Frame(self.root, bg="#11111b", height=30)
        self.status_frame.pack(fill="x", side="bottom")
        self.status_frame.pack_propagate(False)

        self.status_lbl = tk.Label(
            self.status_frame, 
            text="Ready to broadcast messages.", 
            fg="#a6adc8", 
            bg="#11111b", 
            font=self.status_font
        )
        self.status_lbl.pack(side="left", padx=15, pady=5)

    def update_char_count(self, event=None):
        """Updates character counter based on Text widget content."""
        msg = self.msg_text.get("1.0", "end-1c")
        self.char_count_lbl.config(text=f"{len(msg)} characters")

    def log_status(self, text, level="info"):
        """Updates the bottom status bar with visual cues for success/errors."""
        self.status_lbl.config(text=text)
        if level == "success":
            self.status_lbl.config(fg="#a6e3a1")
        elif level == "error":
            self.status_lbl.config(fg="#f38ba8")
        elif level == "info":
            self.status_lbl.config(fg="#89b4fa")
        else:
            self.status_lbl.config(fg="#a6adc8")

    def send_broadcast_threaded(self):
        """Validates input and starts network operation in a background thread."""
        message = self.msg_text.get("1.0", "end-1c").strip()
        
        if not message:
            messagebox.showwarning("Empty Message", "Please type a message before broadcasting.")
            return

        # Disable button to prevent rapid multiple clicks
        self.send_btn.config(state="disabled", text="Sending...")
        self.log_status("Broadcasting message...", "info")

        # Start background worker thread
        sender_thread = threading.Thread(target=self._broadcast_worker, args=(message,), daemon=True)
        sender_thread.start()

    def _broadcast_worker(self, message):
        """
        Executes socket operation in background thread.
        Prepares a serialized JSON packet and broadcasts it.
        """
        try:
            # Construct standard JSON payload
            payload = {
                "sender_ip": self.local_ip,
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "message": message
            }
            # Serialize payload to UTF-8 bytes
            payload_bytes = json.dumps(payload).encode("utf-8")

            # Create UDP socket
            # AF_INET specifies IPv4 address family
            # SOCK_DGRAM specifies UDP connectionless socket type
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            
            # Set socket option to permit broadcasting packets
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            
            # Bind timeout to prevent socket hanging indefinitely
            sock.settimeout(2.0)

            # Fix for macOS/BSD "No route to host" (Errno 65):
            # Binding the socket to the local IP and port 0 (OS chosen ephemeral port)
            # forces the packet out of the correct active network interface.
            if self.local_ip and self.local_ip != "127.0.0.1":
                try:
                    sock.bind((self.local_ip, 0))
                except Exception as bind_err:
                    print(f"Warning: Failed to bind to local IP {self.local_ip}: {bind_err}")

            # Send broadcast packet
            try:
                sock.sendto(payload_bytes, (BROADCAST_IP, DEFAULT_PORT))
            except OSError as route_err:
                # If universal broadcast (255.255.255.255) fails, fallback to subnet directed broadcast
                if self.local_ip and self.local_ip != "127.0.0.1":
                    ip_parts = self.local_ip.split(".")
                    if len(ip_parts) == 4:
                        subnet_broadcast = ".".join(ip_parts[:3]) + ".255"
                        sock.sendto(payload_bytes, (subnet_broadcast, DEFAULT_PORT))
                    else:
                        raise route_err
                else:
                    raise route_err

            sock.close()

            # Queue update back to the main thread GUI
            self.root.after(0, self._on_send_success)
        except Exception as e:
            self.root.after(0, self._on_send_error, str(e))

    def _on_send_success(self):
        """Called when thread successfully broadcasts message."""
        self.msg_text.delete("1.0", "end")
        self.update_char_count()
        self.send_btn.config(state="normal", text="Send Broadcast 🚀")
        self.log_status("Success: Message broadcasted successfully!", "success")

    def _on_send_error(self, error_msg):
        """Called when thread encounters a network/socket error."""
        self.send_btn.config(state="normal", text="Send Broadcast 🚀")
        self.log_status(f"Error: {error_msg}", "error")
        messagebox.showerror("Network Error", f"Failed to send broadcast:\n{error_msg}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SenderApp(root)
    root.mainloop()

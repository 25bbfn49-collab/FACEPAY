"""
FacePay - Face Recognition Payment System
==========================================
Requirements:
    pip install opencv-python face-recognition pillow

Setup:
    1. Place a clear photo of your face named "my_face.jpg" in this folder.
    2. Edit USER_DATA below with your real details.
    3. Run:  python main.py
"""

import cv2
import face_recognition
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import threading
import time

# ──────────────────────────────────────────────
#  USER DATA  –  edit everything here
# ──────────────────────────────────────────────
USER_DATA = {
    "name":        "Sneha",
    "bank":        "State Bank of India",
    "upi":         "sneha@sbi",
    "phone":       "9876543210",
    "address":     "12, Gandhi Nagar, Chennai - 600001",
    "balance":     5000.00,          # starting balance in ₹
    "photo":       "my_face.jpg",    # face photo file in same folder
}
# ──────────────────────────────────────────────


class FacePayApp:
    # ── colours ──
    BG        = "#0D0D0D"
    PANEL     = "#141414"
    CARD      = "#1A1A2E"
    ACCENT    = "#00D4AA"   # teal-green
    ACCENT2   = "#6C63FF"   # violet
    TEXT      = "#E8E8E8"
    SUBTEXT   = "#888888"
    SUCCESS   = "#00C896"
    ERROR     = "#FF4D6D"
    BORDER    = "#2A2A40"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("FacePay")
        self.root.configure(bg=self.BG)
        self.root.geometry("1050x680")
        self.root.resizable(False, False)

        self.balance   = USER_DATA["balance"]
        self.verified  = False
        self.cap       = None
        self.running   = False
        self.known_enc = self._load_face_encoding()

        self._build_ui()
        self._start_camera()

    # ── face encoding ──────────────────────────
    def _load_face_encoding(self):
        try:
            img = face_recognition.load_image_file(USER_DATA["photo"])

            import numpy as np
            if img.ndim == 2:
                img = np.stack([img] * 3, axis=-1)
            elif img.shape[2] == 4:
                img = img[:, :, :3]
            img = np.ascontiguousarray(img, dtype=np.uint8)

            encs = face_recognition.face_encodings(img)
            if not encs:
                print("[ERROR] No face found in photo.")
                return None
            return encs[0]
        except FileNotFoundError:
            print(f"[ERROR] Photo '{USER_DATA['photo']}' not found.")
            return None
    # ── UI layout ──────────────────────────────
    def _build_ui(self):
        f = tkfont
        self.ft_title  = f.Font(family="Helvetica", size=20, weight="bold")
        self.ft_label  = f.Font(family="Helvetica", size=11, weight="bold")
        self.ft_value  = f.Font(family="Helvetica", size=11)
        self.ft_bal    = f.Font(family="Helvetica", size=28, weight="bold")
        self.ft_status = f.Font(family="Helvetica", size=12, weight="bold")
        self.ft_btn    = f.Font(family="Helvetica", size=12, weight="bold")
        self.ft_tiny   = f.Font(family="Helvetica", size=9)

        # header
        hdr = tk.Frame(self.root, bg=self.PANEL, height=58)
        hdr.pack(fill="x")
        tk.Label(hdr, text="⬡  FacePay", font=self.ft_title,
                 fg=self.ACCENT, bg=self.PANEL).pack(side="left", padx=20, pady=12)
        tk.Label(hdr, text="Secure · Face Recognition · Payment",
                 font=self.ft_tiny, fg=self.SUBTEXT, bg=self.PANEL).pack(side="left", pady=14)

        # main content
        body = tk.Frame(self.root, bg=self.BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # left: camera
        left = tk.Frame(body, bg=self.PANEL, bd=0,
                        highlightbackground=self.BORDER, highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(left, text="CAMERA FEED", font=self.ft_tiny,
                 fg=self.SUBTEXT, bg=self.PANEL).pack(anchor="w", padx=14, pady=(10, 0))

        self.cam_label = tk.Label(left, bg="#000")
        self.cam_label.pack(padx=14, pady=(6, 0))

        self.status_label = tk.Label(
            left, text="⏳  Scanning for face…",
            font=self.ft_status, fg=self.SUBTEXT, bg=self.PANEL)
        self.status_label.pack(pady=10)

        # right: info + payment
        right = tk.Frame(body, bg=self.BG, width=340)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        # identity card
        self.info_card = tk.Frame(right, bg=self.CARD,
                                   highlightbackground=self.BORDER, highlightthickness=1)
        self.info_card.pack(fill="x", pady=(0, 12))

        tk.Label(self.info_card, text="IDENTITY", font=self.ft_tiny,
                 fg=self.SUBTEXT, bg=self.CARD).pack(anchor="w", padx=14, pady=(10, 4))
        self._sep(self.info_card)

        self.id_widgets = {}
        fields = [
            ("👤  Name",    "name"),
            ("🏦  Bank",    "bank"),
            ("📲  UPI",     "upi"),
            ("📞  Phone",   "phone"),
            ("🏠  Address", "address"),
        ]
        for label, key in fields:
            row = tk.Frame(self.info_card, bg=self.CARD)
            row.pack(fill="x", padx=14, pady=3)
            tk.Label(row, text=label, font=self.ft_label,
                     fg=self.SUBTEXT, bg=self.CARD, width=12, anchor="w").pack(side="left")
            v = tk.StringVar(value="••••••")
            lbl = tk.Label(row, textvariable=v, font=self.ft_value,
                           fg=self.TEXT, bg=self.CARD, anchor="w", wraplength=180)
            lbl.pack(side="left")
            self.id_widgets[key] = v

        # balance card
        bal_card = tk.Frame(right, bg=self.CARD,
                            highlightbackground=self.BORDER, highlightthickness=1)
        bal_card.pack(fill="x", pady=(0, 12))

        tk.Label(bal_card, text="BALANCE", font=self.ft_tiny,
                 fg=self.SUBTEXT, bg=self.CARD).pack(anchor="w", padx=14, pady=(10, 4))
        self._sep(bal_card)

        self.balance_var = tk.StringVar(value="₹ ••••••")
        tk.Label(bal_card, textvariable=self.balance_var,
                 font=self.ft_bal, fg=self.ACCENT, bg=self.CARD).pack(padx=14, pady=(6, 10))

        # payment card
        pay_card = tk.Frame(right, bg=self.CARD,
                            highlightbackground=self.BORDER, highlightthickness=1)
        pay_card.pack(fill="x")

        tk.Label(pay_card, text="PAYMENT", font=self.ft_tiny,
                 fg=self.SUBTEXT, bg=self.CARD).pack(anchor="w", padx=14, pady=(10, 4))
        self._sep(pay_card)

        inp_row = tk.Frame(pay_card, bg=self.CARD)
        inp_row.pack(fill="x", padx=14, pady=8)

        tk.Label(inp_row, text="₹", font=self.ft_bal,
                 fg=self.ACCENT2, bg=self.CARD).pack(side="left")

        self.amount_var = tk.StringVar()
        self.amount_entry = tk.Entry(
            inp_row, textvariable=self.amount_var,
            font=self.ft_bal, bg="#0D0D1F", fg=self.TEXT,
            insertbackground=self.ACCENT, relief="flat", width=10)
        self.amount_entry.pack(side="left", padx=6)
        self.amount_entry.config(state="disabled")

        self.pay_btn = tk.Button(
            pay_card, text="PAY NOW",
            font=self.ft_btn, bg=self.ACCENT2, fg="white",
            relief="flat", cursor="hand2", bd=0,
            activebackground="#4A42CC", activeforeground="white",
            command=self._process_payment, state="disabled")
        self.pay_btn.pack(fill="x", padx=14, pady=(0, 6))

        self.msg_label = tk.Label(pay_card, text="",
                                   font=self.ft_label, bg=self.CARD)
        self.msg_label.pack(pady=(0, 10))

    def _sep(self, parent):
        tk.Frame(parent, bg=self.BORDER, height=1).pack(fill="x", padx=14, pady=2)

    # ── camera loop ────────────────────────────
    def _start_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.running = True
        threading.Thread(target=self._camera_loop, daemon=True).start()

    def _camera_loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            small = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_s = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

            locs  = face_recognition.face_locations(rgb_s)
            encs  = face_recognition.face_encodings(rgb_s, locs)

            matched = False
            for enc, loc in zip(encs, locs):
                if self.known_enc is not None:
                    results = face_recognition.compare_faces([self.known_enc], enc, tolerance=0.5)
                    matched = results[0]

                # scale box back
                top, right, bottom, left = [v * 4 for v in loc]
                color = (0, 212, 170) if matched else (255, 77, 109)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                label = USER_DATA["name"] if matched else "Unknown"
                cv2.putText(frame, label, (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            if matched and not self.verified:
                self.verified = True
                self.root.after(0, self._on_verified)
            elif not matched and self.verified:
                pass  # keep verified once unlocked this session

            # render
            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img   = Image.fromarray(rgb).resize((480, 340))
            photo = ImageTk.PhotoImage(img)
            self.root.after(0, self._update_cam, photo)

            time.sleep(0.03)

    def _update_cam(self, photo):
        self.cam_label.configure(image=photo)
        self.cam_label.image = photo

    # ── verification callback ──────────────────
    def _on_verified(self):
        self.status_label.config(
            text=f"✅  Face Verified: {USER_DATA['name']}",
            fg=self.SUCCESS)

        # reveal details
        mapping = {k: USER_DATA[k] for k in ("name", "bank", "upi", "phone", "address")}
        for key, val in mapping.items():
            self.id_widgets[key].set(str(val))

        self._refresh_balance()

        self.amount_entry.config(state="normal")
        self.pay_btn.config(state="normal")

    # ── payment ────────────────────────────────
    def _process_payment(self):
        self.msg_label.config(text="")
        raw = self.amount_var.get().strip()

        if not raw:
            self._show_msg("Please enter an amount.", self.ERROR)
            return
        try:
            amount = float(raw)
        except ValueError:
            self._show_msg("Enter a valid number.", self.ERROR)
            return
        if amount <= 0:
            self._show_msg("Amount must be > 0.", self.ERROR)
            return
        if amount > self.balance:
            self._show_msg("❌  Insufficient balance!", self.ERROR)
            return

        self.balance -= amount
        self._refresh_balance()
        self.amount_var.set("")
        self._show_msg(f"✅  ₹{amount:,.2f} paid!", self.SUCCESS)

    def _refresh_balance(self):
        self.balance_var.set(f"₹ {self.balance:,.2f}")

    def _show_msg(self, text, colour):
        self.msg_label.config(text=text, fg=colour)

    # ── cleanup ────────────────────────────────
    def on_close(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.root.destroy()


# ── entry point ────────────────────────────────
def main():
    root = tk.Tk()
    app  = FacePayApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()

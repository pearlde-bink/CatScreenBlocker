#!/usr/bin/env python3
"""
🐱 CAT BLOCKER — Privacy Screen Overlay (PNG Meme Edition)
Drop your cat PNGs into a folder called  "cats/"  next to this script.
Run:  python cat_blocker.py
"""

import tkinter as tk
from tkinter import simpledialog, messagebox
import math
import random
import time
import sys
from pathlib import Path

# ── DEPENDENCIES CHECK ────────────────────────────────────────────────────────
try:
    from PIL import Image, ImageTk
except ImportError:
    print("Pillow is required for PNG support.")
    print("Install it with:  pip install Pillow")
    sys.exit(1)

# ── CONFIG ────────────────────────────────────────────────────────────────────
PASSWORD    = "meow"
CATS_FOLDER = Path(__file__).parent / "cats"
NUM_CATS    = 18
SIZE_MIN    = 100
SIZE_MAX    = 260
SPEED_MIN   = 6
SPEED_MAX   = 8.0
ROT_SPEED   = 2.0            # max degrees rotated per frame
BG_COLOR    = "#0d0d0d"
TITLE_TEXT  = "🐱  BRB - CATS ON DUTY  🐱"

# ── HELPERS ───────────────────────────────────────────────────────────────────
def load_cat_images(folder: Path):
    exts = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
    images = []
    if not folder.exists():
        folder.mkdir()
        print(f"Created '{folder}' — add your cat PNG files there and restart.")
        return images
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() in exts:
            try:
                img = Image.open(f).convert("RGBA")
                images.append(img)
                print(f"  Loaded: {f.name}")
            except Exception as e:
                print(f"  Skipped {f.name}: {e}")
    return images


def rotate_image(pil_img, angle, size):
    aspect = pil_img.width / pil_img.height
    w = int(size * aspect)
    resized = pil_img.resize((w, size), Image.LANCZOS)
    rotated = resized.rotate(angle, expand=True, resample=Image.BICUBIC)
    return ImageTk.PhotoImage(rotated)


# ── MAIN APP ──────────────────────────────────────────────────────────────────
class CatBlocker:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🐱 Cat Blocker")
        self.root.withdraw()

        print(f"\nLoading images from '{CATS_FOLDER}/'...")
        self.source_images = load_cat_images(CATS_FOLDER)
        if not self.source_images:
            messagebox.showwarning(
                "No cats found",
                f"No images found in '{CATS_FOLDER}'.\n\nPlease add PNG files to that folder and restart.",
                parent=self.root
            )

        self.overlay           = None
        self.canvas            = None
        self.animation_running = False
        self.floating_cats     = []
        self.photo_refs        = []
        self.frame_id          = None

        self._setup_control_window()

    # ── Control window ────────────────────────────────────────────────────
    def _setup_control_window(self):
        ctrl = tk.Toplevel(self.root)
        ctrl.title("Cat Blocker")
        ctrl.resizable(False, False)
        ctrl.attributes("-topmost", True)

        BG, FG = "#1a1a2e", "#e94560"
        ctrl.configure(bg=BG)

        tk.Label(ctrl, text="🐱 CAT BLOCKER",
                 font=("Courier New", 16, "bold"), bg=BG, fg=FG).pack(pady=(18, 4))
        tk.Label(ctrl, text="Privacy screen — step away with confidence",
                 font=("Courier New", 9), bg=BG, fg="#aaa").pack(pady=(0, 4))

        loaded = len(self.source_images)
        color  = "#2ec4b6" if loaded else "#e94560"
        tk.Label(ctrl,
                 text=f"{loaded} cat image{'s' if loaded != 1 else ''} loaded from cats/",
                 font=("Courier New", 8), bg=BG, fg=color).pack(pady=(0, 14))

        tk.Button(
            ctrl, text="  ACTIVATE  🐾  ",
            font=("Courier New", 13, "bold"),
            bg=FG, fg="white", activebackground="#c73652",
            relief="flat", cursor="hand2",
            command=self.show_overlay, padx=12, pady=8
        ).pack(padx=30, pady=(0, 8))

        tk.Label(ctrl, text=f'Password to close: "{PASSWORD}"',
                 font=("Courier New", 8), bg=BG, fg="#555").pack(pady=(0, 16))

        ctrl.protocol("WM_DELETE_WINDOW", self.root.quit)

    # ── Overlay ───────────────────────────────────────────────────────────
    def show_overlay(self):
        if not self.source_images:
            messagebox.showwarning("No cats",
                                   f"Add PNG files to the '{CATS_FOLDER}' folder and restart.")
            return
        if self.overlay and self.overlay.winfo_exists():
            return

        ov = tk.Toplevel(self.root)
        self.overlay = ov
        ov.attributes("-fullscreen", True)
        ov.attributes("-topmost", True)
        ov.overrideredirect(True)
        ov.configure(bg=BG_COLOR)

        self.canvas = tk.Canvas(ov, bg=BG_COLOR, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        W = ov.winfo_screenwidth()
        H = ov.winfo_screenheight()

        self.canvas.create_text(W // 2, H // 2,
                                text=TITLE_TEXT,
                                font=("Courier New", 26, "bold"),
                                fill="#e94560", tags="title")
        self.canvas.create_text(W // 2, H // 2 + 44,
                                text="Click anywhere or press Enter to unlock",
                                font=("Courier New", 12),
                                fill="#444", tags="hint")

        self.floating_cats = []
        self.photo_refs    = []
        for _ in range(NUM_CATS):
            self._spawn_cat(W, H)

        ov.bind("<Button-1>", lambda e: self.request_unlock())
        ov.bind("<Return>",   lambda e: self.request_unlock())
        ov.bind("<KP_Enter>", lambda e: self.request_unlock())
        ov.bind("<Escape>",   lambda e: self.request_unlock())
        ov.protocol("WM_DELETE_WINDOW", self.request_unlock)

        self.animation_running = True
        self._animate(W, H)

    def _spawn_cat(self, W, H):
        src   = random.choice(self.source_images)
        size  = random.randint(SIZE_MIN, SIZE_MAX)
        angle = random.uniform(0, 360)

        vx = random.uniform(-SPEED_MAX, SPEED_MAX)
        vy = random.uniform(-SPEED_MAX, SPEED_MAX)
        if abs(vx) < SPEED_MIN: vx = math.copysign(SPEED_MIN, vx or 1)
        if abs(vy) < SPEED_MIN: vy = math.copysign(SPEED_MIN, vy or 1)

        va = random.uniform(-ROT_SPEED, ROT_SPEED)
        if abs(va) < 0.3: va = 0.5

        x = random.uniform(size, max(size + 1, W - size))
        y = random.uniform(size, max(size + 1, H - size))

        photo = rotate_image(src, angle, size)
        cid   = self.canvas.create_image(x, y, image=photo,
                                          anchor="center", tags="float_cat")
        self.photo_refs.append(photo)
        self.floating_cats.append({
            "id":        cid,
            "src":       src,
            "size":      size,
            "angle":     angle,
            "va":        va,
            "x":         x,
            "y":         y,
            "vx":        vx,
            "vy":        vy,
            "photo_idx": len(self.photo_refs) - 1,
        })

    def _animate(self, W, H):
        if not self.animation_running:
            return
        if not (self.overlay and self.overlay.winfo_exists()):
            return

        t = time.time()

        for cat in self.floating_cats:
            cat["x"]     += cat["vx"]
            cat["y"]     += cat["vy"]
            cat["angle"]  = (cat["angle"] + cat["va"]) % 360

            half = cat["size"] // 2
            if cat["x"] < half or cat["x"] > W - half:
                cat["vx"] *= -1
                cat["x"]   = max(half, min(W - half, cat["x"]))
            if cat["y"] < half or cat["y"] > H - half:
                cat["vy"] *= -1
                cat["y"]   = max(half, min(H - half, cat["y"]))

            new_photo = rotate_image(cat["src"], cat["angle"], cat["size"])
            self.photo_refs[cat["photo_idx"]] = new_photo
            self.canvas.itemconfig(cat["id"], image=new_photo)
            self.canvas.coords(cat["id"], cat["x"], cat["y"])

        # Pulse title color
        r = int(200 + 55 * math.sin(t * 2.5))
        g = int(30  + 30 * math.sin(t * 1.3))
        b = int(60  + 60 * math.sin(t * 0.9))
        self.canvas.itemconfig("title", fill=f"#{r:02x}{g:02x}{b:02x}")

        self.frame_id = self.overlay.after(40, lambda: self._animate(W, H))

    # ── Unlock ────────────────────────────────────────────────────────────
    def request_unlock(self):
        attempt = simpledialog.askstring(
            "🔒 Unlock", "Enter password to dismiss the cats:",
            show="*", parent=self.overlay
        )
        if attempt is None:
            return
        if attempt == PASSWORD:
            self._close_overlay()
        else:
            messagebox.showerror("❌ Wrong password",
                                 "Nope. The cats stay.", parent=self.overlay)

    def _close_overlay(self):
        self.animation_running = False
        if self.frame_id:
            try: self.overlay.after_cancel(self.frame_id)
            except Exception: pass
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.destroy()
        self.overlay       = None
        self.photo_refs    = []
        self.floating_cats = []

    def run(self):
        self.root.mainloop()


# ── ENTRY POINT ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🐱  Cat Blocker — PNG Meme Edition")
    print(f"   Cats folder : {CATS_FOLDER}")
    print(f"   Password    : {PASSWORD}\n")
    CatBlocker().run()
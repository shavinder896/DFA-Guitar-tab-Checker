import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import re

from dfa import TablatureDFA
from music_theory import MusicEngine
from ocr_engine import OCRProcessor

# Apple HIG: light mode by default, system-aware appearance
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


# ── Palette ───────────────────────────────────────────────────────────────────
# Apple-inspired: near-white backgrounds, blue accent, hairline borders,
# SF-style weight hierarchy via size rather than bold.
BG = "#F2F2F7"  # iOS systemGroupedBackground
CARD = "#FFFFFF"  # card surface (white)
CARD_INNER = "#F2F2F7"  # inset control bg  (light gray)
BORDER = "#D1D1D6"  # separator / border (Apple gray-4)
ACCENT = "#0071E3"  # Apple blue
ACCENT_HOVER = "#0051A8"  # pressed state
LABEL_PRIMARY = "#1D1D1F"  # near-black
LABEL_SECOND = "#6E6E73"  # secondary label (gray)
DESTRUCTIVE = "#FF3B30"  # system red (unused but available)
TAB_SEL_BG = "#FFFFFF"
TAB_UNSEL_BG = "#E5E5EA"
# ──────────────────────────────────────────────────────────────────────────────


class Divider(ctk.CTkFrame):
    """1-px horizontal hairline separator — Apple-style."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, height=1, fg_color=BORDER, **kwargs)
        self.pack_propagate(False)


class SectionLabel(ctk.CTkLabel):
    """All-caps, letter-spaced section header (like iOS grouped table section title)."""

    def __init__(self, parent, text, **kwargs):
        font = ctk.CTkFont(family="SF Pro Text", size=11, weight="normal")
        super().__init__(
            parent,
            text=text.upper(),
            font=font,
            text_color=LABEL_SECOND,
            **kwargs,
        )


class AppleButton(ctk.CTkButton):
    """Filled pill button — Apple's primary CTA style."""

    def __init__(self, parent, text, command, width=200, **kwargs):
        font = ctk.CTkFont(family="SF Pro Text", size=15, weight="bold")
        super().__init__(
            parent,
            text=text,
            command=command,
            font=font,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#FFFFFF",
            corner_radius=980,  # fully rounded pill
            height=44,
            width=width,
            border_width=0,
            **kwargs,
        )


class GhostButton(ctk.CTkButton):
    """Tinted ghost / secondary button."""

    def __init__(self, parent, text, command, width=180, **kwargs):
        font = ctk.CTkFont(family="SF Pro Text", size=15)
        super().__init__(
            parent,
            text=text,
            command=command,
            font=font,
            fg_color="#EBF3FF",
            hover_color="#D6E8FF",
            text_color=ACCENT,
            corner_radius=980,
            height=44,
            width=width,
            border_width=0,
            **kwargs,
        )


class GuitarTabApp:
    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("TabLens")
        self.root.geometry("900x740")
        self.root.resizable(True, True)
        self.root.configure(fg_color=BG)

        self.dfa = TablatureDFA()
        self.theory = MusicEngine()

        self._build_ui()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Title bar area ────────────────────────────────────────────────────
        header = ctk.CTkFrame(self.root, fg_color=BG, corner_radius=0)
        header.pack(fill="x", padx=0, pady=(28, 0))

        ctk.CTkLabel(
            header,
            text="TabLens",
            font=ctk.CTkFont(family="SF Pro Display", size=28, weight="bold"),
            text_color=LABEL_PRIMARY,
        ).pack(side="left", padx=30)

        ctk.CTkLabel(
            header,
            text="Guitar Tab · Scale Analyzer",
            font=ctk.CTkFont(family="SF Pro Text", size=13),
            text_color=LABEL_SECOND,
        ).pack(side="left", padx=(4, 0), pady=(6, 0))

        # ── Tesseract config card ─────────────────────────────────────────────
        self._build_config_card()

        # ── Tab switcher + main content card ─────────────────────────────────
        self._build_main_card()

        # ── Results card ──────────────────────────────────────────────────────
        self._build_results_card()

    def _card(self, pady=(10, 0)):
        """Create a white rounded card pinned to full width."""
        frame = ctk.CTkFrame(
            self.root,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        frame.pack(fill="x", padx=24, pady=pady)
        return frame

    def _build_config_card(self):
        card = self._card(pady=(16, 0))

        SectionLabel(card, "Tesseract OCR Engine").pack(
            anchor="w", padx=20, pady=(14, 4)
        )
        Divider(card).pack(fill="x", padx=20)

        row = ctk.CTkFrame(card, fg_color=CARD, corner_radius=0)
        row.pack(fill="x", padx=20, pady=(10, 14))

        ctk.CTkLabel(
            row,
            text="Executable Path",
            font=ctk.CTkFont(family="SF Pro Text", size=14),
            text_color=LABEL_PRIMARY,
            width=130,
            anchor="w",
        ).pack(side="left")

        self.tesseract_path_var = ctk.StringVar(
            value=r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )
        ctk.CTkEntry(
            row,
            textvariable=self.tesseract_path_var,
            font=ctk.CTkFont(family="SF Mono", size=13),
            fg_color=CARD_INNER,
            border_color=BORDER,
            border_width=1,
            text_color=LABEL_PRIMARY,
            corner_radius=8,
            height=36,
        ).pack(side="left", fill="x", expand=True)

    def _build_main_card(self):
        card = ctk.CTkFrame(
            self.root,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="both", expand=True, padx=24, pady=(12, 0))

        # Custom segment control (Apple-style pill segment)
        seg_bar = ctk.CTkFrame(card, fg_color=CARD, corner_radius=0)
        seg_bar.pack(fill="x", padx=20, pady=(16, 0))

        self._active_tab = ctk.StringVar(value="text")
        self._tab_text_frame = None
        self._tab_ocr_frame = None

        seg_bg = ctk.CTkFrame(
            seg_bar, fg_color=TAB_UNSEL_BG, corner_radius=10, height=34
        )
        seg_bg.pack(anchor="w")
        seg_bg.pack_propagate(False)

        seg_inner = ctk.CTkFrame(seg_bg, fg_color="transparent", corner_radius=10)
        seg_inner.pack(fill="both", expand=True, padx=2, pady=2)

        btn_font = ctk.CTkFont(family="SF Pro Text", size=13, weight="bold")

        self._seg_text_btn = ctk.CTkButton(
            seg_inner,
            text="Paste Tab",
            font=btn_font,
            fg_color=TAB_SEL_BG,
            hover_color=TAB_SEL_BG,
            text_color=LABEL_PRIMARY,
            corner_radius=8,
            height=30,
            width=130,
            border_width=0,
            command=lambda: self._switch_tab("text"),
        )
        self._seg_text_btn.pack(side="left")

        self._seg_ocr_btn = ctk.CTkButton(
            seg_inner,
            text="Upload Image",
            font=btn_font,
            fg_color="transparent",
            hover_color=TAB_UNSEL_BG,
            text_color=LABEL_SECOND,
            corner_radius=8,
            height=30,
            width=130,
            border_width=0,
            command=lambda: self._switch_tab("ocr"),
        )
        self._seg_ocr_btn.pack(side="left")

        Divider(card).pack(fill="x", padx=20, pady=(14, 0))

        # Content container
        self._content_host = ctk.CTkFrame(card, fg_color=CARD, corner_radius=0)
        self._content_host.pack(fill="both", expand=True)

        self._build_text_tab()
        self._build_ocr_tab()

        # Show text tab by default
        self._tab_text_frame.pack(fill="both", expand=True, padx=20, pady=16)

    def _build_text_tab(self):
        f = ctk.CTkFrame(self._content_host, fg_color=CARD, corner_radius=0)
        self._tab_text_frame = f

        ctk.CTkLabel(
            f,
            text="Paste your ASCII guitar tab below",
            font=ctk.CTkFont(family="SF Pro Text", size=13),
            text_color=LABEL_SECOND,
        ).pack(anchor="w", pady=(0, 8))

        self.text_input = ctk.CTkTextbox(
            f,
            font=ctk.CTkFont(family="SF Mono", size=14),
            fg_color=CARD_INNER,
            border_color=BORDER,
            border_width=1,
            text_color=LABEL_PRIMARY,
            corner_radius=10,
            wrap="none",
        )
        self.text_input.pack(fill="both", expand=True)

        btn_row = ctk.CTkFrame(f, fg_color=CARD, corner_radius=0)
        btn_row.pack(fill="x", pady=(12, 0))
        AppleButton(btn_row, "Analyze Tab", self.analyze_text, width=160).pack(
            side="right"
        )

    def _build_ocr_tab(self):
        f = ctk.CTkFrame(self._content_host, fg_color=CARD, corner_radius=0)
        self._tab_ocr_frame = f

        # Drop zone visual
        drop_zone = ctk.CTkFrame(
            f,
            fg_color=CARD_INNER,
            corner_radius=14,
            border_width=1,
            border_color=BORDER,
        )
        drop_zone.pack(fill="both", expand=True)

        # Icon (unicode musical note as stand-in)
        ctk.CTkLabel(
            drop_zone,
            text="🎸",
            font=ctk.CTkFont(size=38),
        ).pack(pady=(32, 4))

        self.img_path_var = ctk.StringVar(value="No image selected")
        ctk.CTkLabel(
            drop_zone,
            textvariable=self.img_path_var,
            font=ctk.CTkFont(family="SF Pro Text", size=13),
            text_color=LABEL_SECOND,
        ).pack(pady=(0, 20))

        btn_row = ctk.CTkFrame(drop_zone, fg_color="transparent", corner_radius=0)
        btn_row.pack(pady=(0, 28))

        GhostButton(btn_row, "Choose Image…", self.browse_image, width=150).pack(
            side="left", padx=6
        )
        AppleButton(btn_row, "Run OCR & Analyze", self.analyze_image, width=180).pack(
            side="left", padx=6
        )

    def _build_results_card(self):
        card = ctk.CTkFrame(
            self.root,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="both", expand=True, padx=24, pady=(12, 24))

        header_row = ctk.CTkFrame(card, fg_color=CARD, corner_radius=0)
        header_row.pack(fill="x", padx=20, pady=(14, 0))

        SectionLabel(card, "Analysis Results").pack(anchor="w", padx=20, pady=(14, 4))
        Divider(card).pack(fill="x", padx=20)

        self.result_output = ctk.CTkTextbox(
            card,
            font=ctk.CTkFont(family="SF Mono", size=13),
            fg_color=CARD_INNER,
            border_color=BORDER,
            border_width=1,
            text_color=LABEL_PRIMARY,
            corner_radius=10,
            wrap="none",
        )
        self.result_output.pack(fill="both", expand=True, padx=20, pady=(10, 16))
        self.result_output.configure(state="disabled")

        # Clear button — subtle, bottom-right
        clear_btn = ctk.CTkButton(
            card,
            text="Clear",
            font=ctk.CTkFont(family="SF Pro Text", size=13),
            fg_color="transparent",
            hover_color=CARD_INNER,
            text_color=ACCENT,
            corner_radius=6,
            height=28,
            width=60,
            border_width=0,
            command=self.clear_results,
        )
        clear_btn.place(relx=1.0, rely=0.0, x=-20, y=10, anchor="ne")

    # ── Tab switching ─────────────────────────────────────────────────────────

    def _switch_tab(self, which: str):
        self._active_tab.set(which)

        if which == "text":
            self._tab_ocr_frame.pack_forget()
            self._tab_text_frame.pack(fill="both", expand=True, padx=20, pady=16)
            self._seg_text_btn.configure(fg_color=TAB_SEL_BG, text_color=LABEL_PRIMARY)
            self._seg_ocr_btn.configure(fg_color="transparent", text_color=LABEL_SECOND)
        else:
            self._tab_text_frame.pack_forget()
            self._tab_ocr_frame.pack(fill="both", expand=True, padx=20, pady=16)
            self._seg_ocr_btn.configure(fg_color=TAB_SEL_BG, text_color=LABEL_PRIMARY)
            self._seg_text_btn.configure(
                fg_color="transparent", text_color=LABEL_SECOND
            )

    # ── Logging helpers ───────────────────────────────────────────────────────

    def log_result(self, message: str):
        self.result_output.configure(state="normal")
        self.result_output.insert("end", message + "\n")
        self.result_output.see("end")
        self.result_output.configure(state="disabled")

    def clear_results(self):
        self.result_output.configure(state="normal")
        self.result_output.delete("1.0", "end")
        self.result_output.configure(state="disabled")

    # ── Core logic ────────────────────────────────────────────────────────────

    def browse_image(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")]
        )
        if filepath:
            self.img_path_var.set(os.path.basename(filepath))
            self._img_full_path = filepath
        else:
            self._img_full_path = None

    def process_and_display(self, raw_text: str, is_ocr: bool = False):
        self.log_result("  Validating with DFA…")
        clean_lines = []

        for line in raw_text.split("\n"):
            line = line.strip()
            if not line:
                continue

            string_tuning = ""
            if line[0] in "eBGDAE":
                string_tuning = line[0]

            if is_ocr:
                if not any(ch.isdigit() for ch in line):
                    continue
                line = line.replace(" ", "-")
                match = re.search(r"([eBGDAE]\||\d)", line)
                if match:
                    line = line[match.start() :]
                    if line[0] in "eBGDAE":
                        string_tuning = line[0]

            if "-" in line or "|" in line or any(ch.isdigit() for ch in line):
                valid_line = self.dfa.clean_and_validate(line)
                if string_tuning:
                    valid_line = string_tuning + valid_line[1:]
                clean_lines.append(valid_line)

        clean_block = "\n".join(clean_lines)

        self.log_result("\nCorrected Tab\n" + "─" * 40)
        self.log_result(clean_block)

        self.log_result("\nMusic Theory\n" + "─" * 40)
        notes = self.theory.analyze_block(clean_block)
        scales = self.theory.identify_scale(notes)

        note_names = sorted([self.theory.notes_map[n] for n in notes]) if notes else []
        self.log_result(f"Notes   {note_names}")
        self.log_result(f"Scales  {scales}")
        self.log_result("")

    def analyze_text(self):
        self.clear_results()
        raw_text = self.text_input.get("1.0", "end").strip()
        if not raw_text:
            messagebox.showwarning("Empty Input", "Please paste some tab text first.")
            return
        self.process_and_display(raw_text, is_ocr=False)

    def analyze_image(self):
        self.clear_results()
        img_path = getattr(self, "_img_full_path", None) or self.img_path_var.get()
        tesseract_path = self.tesseract_path_var.get()

        if not img_path or img_path in ("No image selected", "No image selected..."):
            messagebox.showwarning("No Image", "Please select an image file first.")
            return
        if not os.path.exists(img_path):
            messagebox.showwarning("File Not Found", f"Could not find:\n{img_path}")
            return
        if not os.path.exists(tesseract_path) and os.name == "nt":
            messagebox.showerror(
                "Tesseract Error",
                f"Tesseract not found at:\n{tesseract_path}\nPlease update the path.",
            )
            return

        self.log_result(f"Scanning  {os.path.basename(img_path)}…\n")
        try:
            ocr = OCRProcessor(tesseract_path)
            raw_ocr_text = ocr.process_image(img_path)
            self.log_result("Raw OCR captured. Cleaning…\n")
            self.process_and_display(raw_ocr_text, is_ocr=True)
        except Exception as exc:
            self.log_result(f"Error: {exc}")
            messagebox.showerror("Processing Error", str(exc))


if __name__ == "__main__":
    root = ctk.CTk()
    app = GuitarTabApp(root)
    root.mainloop()
p

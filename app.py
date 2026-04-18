import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
import time

# ─── Recargar PATH de Windows (Para detectar FFmpeg recién instalado) ────────
# ─── Recargar PATH de Windows (Para detectar FFmpeg recién instalado) ────────
if os.name == 'nt':
    try:
        import winreg
        paths = []
        for key_path, hkey in [
            (r'Environment', winreg.HKEY_CURRENT_USER),
            (r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment', winreg.HKEY_LOCAL_MACHINE)
        ]:
            try:
                with winreg.OpenKey(hkey, key_path, 0, winreg.KEY_READ) as key:
                    val = winreg.QueryValueEx(key, 'PATH')[0]
                    if val: paths.append(val)
            except Exception:
                pass
        
        # Buscar explícitamente en la carpeta de Winget para ffmpeg si no está en path
        import glob
        localappdata = os.environ.get("LOCALAPPDATA", "")
        if localappdata:
            ffmpeg_winget = glob.glob(os.path.join(localappdata, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "**", "bin"), recursive=True)
            for fw in ffmpeg_winget:
                if os.path.exists(os.path.join(fw, "ffmpeg.exe")):
                    paths.append(fw)

        if paths:
            # Añadimos los paths del registro al PATH actual para esta ejecución
            os.environ["PATH"] = ";".join(paths) + ";" + os.environ.get("PATH", "")
    except Exception as e:
        print("Aviso: No se pudo recargar el PATH del sistema:", e)

# ─── Dependencia pydub ───────────────────────────────────────────────────────
try:
    from pydub import AudioSegment
    # Forzar a pydub a reevaluar por si acaso detecta los nuevos paths
    AudioSegment.converter = "ffmpeg"
except ImportError:
    messagebox.showerror(
        "Dependencia faltante",
        "Instala pydub con:\n\n  pip install pydub\n\nY también ffmpeg (ver README)."
    )
    sys.exit(1)

# ─── Paleta de colores ────────────────────────────────────────────────────────
BG        = "#121212"
CARD      = "#1e1e1e"
ACCENT    = "#3b82f6"  # Azul brillante y visible
ACCENT2   = "#60a5fa"
SUCCESS   = "#22c55e"
ERROR     = "#ef4444"
TEXT      = "#f8fafc"
SUBTEXT   = "#cbd5e1"
BORDER    = "#334155"
HOVER     = "#2563eb"
BTN_BG    = "#3f3f46"
BTN_HOVER = "#52525b"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_LABEL  = ("Segoe UI", 11)
FONT_SMALL  = ("Segoe UI", 10)
FONT_BTN    = ("Segoe UI", 12, "bold")
FONT_MONO   = ("Consolas", 10)


class MP3toWAVApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Conversor de Audio")
        self.configure(bg=BG)
        self.resizable(True, True)

        # Estado
        self.files: list[str] = []
        self.output_dir: str = ""
        self.converting = False
        self.conversion_type = tk.StringVar(value="mp3_to_wav")  # "mp3_to_wav" o "wav_to_mp3"

        self._build_ui()
        self._center_window()

    # ── Centrar ventana y tamaño dinámico ─────────────────────────────────────
    def _center_window(self):
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        
        # Tamaño dinámico: 55% del ancho de pantalla, 75% del alto
        w = int(screen_w * 0.55)
        h = int(screen_h * 0.75)
        
        # Ajustes de topes razonables (mínimos para que la app se vea bien)
        if w < 750: w = 750
        if h < 780: h = 780
        
        # Evitar que se salga por arriba/abajo en monitores pequeños
        if h > screen_h - 80: h = screen_h - 80
        
        # Centrado
        x = int((screen_w - w) / 2)
        y = int((screen_h - h) / 2)
        
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(700, int(screen_h * 0.65))

    # ── UI principal ─────────────────────────────────────────────────────────
    def _build_ui(self):
        # Encabezado
        header = tk.Frame(self, bg=CARD, pady=18)
        header.pack(fill="x")
        tk.Label(header, text="🎵  Conversor de Audio", font=FONT_TITLE,
                 bg=CARD, fg=TEXT).pack()
        tk.Label(header, text="Convierte tus archivos de audio con calidad sin pérdidas",
                 font=FONT_SMALL, bg=CARD, fg=SUBTEXT).pack(pady=(2, 0))

        # ── Selector de tipo de conversión ─────────────────────────────────────
        selector_frame = tk.Frame(header, bg=CARD, pady=10)
        selector_frame.pack()

        self.rb_mp3_to_wav = tk.Radiobutton(
            selector_frame, text="MP3 → WAV",
            variable=self.conversion_type, value="mp3_to_wav",
            font=FONT_LABEL, bg=CARD, fg=TEXT, selectcolor=CARD,
            activebackground=CARD, activeforeground=ACCENT,
            command=self._on_conversion_type_changed
        )
        self.rb_mp3_to_wav.pack(side="left", padx=10)

        self.rb_wav_to_mp3 = tk.Radiobutton(
            selector_frame, text="WAV → MP3",
            variable=self.conversion_type, value="wav_to_mp3",
            font=FONT_LABEL, bg=CARD, fg=TEXT, selectcolor=CARD,
            activebackground=CARD, activeforeground=ACCENT,
            command=self._on_conversion_type_changed
        )
        self.rb_wav_to_mp3.pack(side="left", padx=10)

        # Cuerpo
        body = tk.Frame(self, bg=BG, padx=24, pady=16)
        body.pack(fill="both", expand=True)

        # ── Zona drop / selección de archivos ───────────────────────────────
        self.drop_frame = tk.Frame(body, bg=CARD, bd=0,
                                   highlightthickness=2,
                                   highlightbackground=BORDER,
                                   cursor="hand2")
        self.drop_frame.pack(fill="x", pady=(0, 14))
        self.drop_frame.bind("<Button-1>", lambda e: self._add_files())
        self.drop_frame.bind("<Enter>",
                             lambda e: self.drop_frame.config(highlightbackground=ACCENT))
        self.drop_frame.bind("<Leave>",
                             lambda e: self.drop_frame.config(highlightbackground=BORDER))

        inner_drop = tk.Frame(self.drop_frame, bg=CARD, pady=30, cursor="hand2")
        inner_drop.pack(fill="both", expand=True)
        inner_drop.bind("<Button-1>", lambda e: self._add_files())

        lbl_icon = tk.Label(inner_drop, text="📂", font=("Segoe UI Emoji", 34),
                            bg=CARD, fg=ACCENT2, cursor="hand2")
        lbl_icon.pack()
        lbl_icon.bind("<Button-1>", lambda e: self._add_files())

        self.lbl_title = tk.Label(inner_drop, text="Haz clic para seleccionar archivos MP3",
                             font=FONT_LABEL, bg=CARD, fg=TEXT, cursor="hand2")
        self.lbl_title.pack(pady=(8, 2))
        self.lbl_title.bind("<Button-1>", lambda e: self._add_files())

        self.lbl_sub = tk.Label(inner_drop, text="Puedes seleccionar varios a la vez",
                           font=FONT_SMALL, bg=CARD, fg=SUBTEXT, cursor="hand2")
        self.lbl_sub.pack()
        self.lbl_sub.bind("<Button-1>", lambda e: self._add_files())

        # ── Lista de archivos + botones de gestión ───────────────────────────
        list_header = tk.Frame(body, bg=BG)
        list_header.pack(fill="x", pady=(0, 6))
        self.lbl_count = tk.Label(list_header, text="Sin archivos seleccionados",
                                  font=FONT_LABEL, bg=BG, fg=SUBTEXT)
        self.lbl_count.pack(side="left")

        btn_clear = self._flat_btn(list_header, "✕ Limpiar",
                                   command=self._clear_files,
                                   fg=ERROR, bg=BG, active_bg="#1f0a0a")
        btn_clear.pack(side="right")

        list_frame = tk.Frame(body, bg=CARD, bd=0,
                              highlightthickness=1, highlightbackground=BORDER)
        list_frame.pack(fill="both", expand=True, pady=(0, 14))

        sb = ttk.Scrollbar(list_frame, orient="vertical")
        sb.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            list_frame,
            bg=CARD, fg=TEXT,
            selectbackground=ACCENT, selectforeground="white",
            font=FONT_MONO, bd=0, highlightthickness=0,
            activestyle="none",
            yscrollcommand=sb.set
        )
        self.listbox.pack(fill="both", expand=True, padx=8, pady=8)
        sb.config(command=self.listbox.yview)

        self._style_scrollbar(sb)

        # ── Carpeta de destino ───────────────────────────────────────────────
        dest_frame = tk.Frame(body, bg=BG)
        dest_frame.pack(fill="x", pady=(0, 14))

        tk.Label(dest_frame, text="Carpeta de destino:", font=FONT_LABEL,
                 bg=BG, fg=SUBTEXT).pack(side="left")

        self.lbl_dest = tk.Label(dest_frame,
                                 text="  Misma carpeta que los MP3  ",
                                 font=FONT_SMALL, bg=CARD, fg=ACCENT2,
                                 padx=8, pady=4)
        self.lbl_dest.pack(side="left", padx=(8, 0))

        self._flat_btn(dest_frame, "Cambiar…",
                       command=self._choose_output,
                       fg="white", bg=BTN_BG, active_bg=BTN_HOVER).pack(side="left", padx=8)

        self._flat_btn(dest_frame, "Restablecer",
                       command=self._reset_output,
                       fg=SUBTEXT, bg=CARD, active_bg=BTN_BG).pack(side="left")

        # ── Barra de progreso + botón convertir ─────────────────────────────
        self.progress_var = tk.DoubleVar(value=0)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Custom.Horizontal.TProgressbar",
                        troughcolor=CARD,
                        background=ACCENT,
                        bordercolor=CARD,
                        lightcolor=ACCENT2,
                        darkcolor=ACCENT,
                        thickness=8)
        self.progressbar = ttk.Progressbar(body, variable=self.progress_var,
                                           maximum=100,
                                           style="Custom.Horizontal.TProgressbar")
        self.progressbar.pack(fill="x", pady=(0, 4))

        self.lbl_status = tk.Label(body, text="", font=FONT_SMALL,
                                   bg=BG, fg=SUBTEXT)
        self.lbl_status.pack(anchor="w")

        self.btn_convert = tk.Button(
            body,
            text="⚡  Convertir a WAV",
            font=FONT_BTN,
            bg=ACCENT, fg="white",
            activebackground=HOVER, activeforeground="white",
            bd=0, padx=26, pady=10,
            cursor="hand2",
            command=self._start_conversion
        )
        self.btn_convert.pack(pady=(12, 0))
        self._add_hover(self.btn_convert, ACCENT, HOVER)

    # ── Helpers de UI ─────────────────────────────────────────────────────────
    def _flat_btn(self, parent, text, command, fg, bg, active_bg):
        btn = tk.Button(parent, text=text, font=FONT_SMALL,
                        bg=bg, fg=fg,
                        activebackground=active_bg, activeforeground=fg,
                        bd=0, padx=10, pady=4,
                        cursor="hand2", command=command)
        self._add_hover(btn, bg, active_bg)
        return btn

    @staticmethod
    def _add_hover(widget, normal, hover):
        widget.bind("<Enter>", lambda e: widget.config(bg=hover))
        widget.bind("<Leave>", lambda e: widget.config(bg=normal))

    @staticmethod
    def _style_scrollbar(sb):
        try:
            style = ttk.Style()
            style.configure("Vertical.TScrollbar",
                            background=CARD,
                            troughcolor=CARD,
                            arrowcolor=SUBTEXT)
        except Exception:
            pass

    # ── Cambio de tipo de conversión ────────────────────────────────────
    def _on_conversion_type_changed(self):
        conv_type = self.conversion_type.get()
        if conv_type == "mp3_to_wav":
            self.lbl_title.config(text="Haz clic para seleccionar archivos MP3")
            self.lbl_sub.config(text="Puedes seleccionar varios a la vez")
            self.lbl_dest.config(text="  Misma carpeta que los MP3  ")
            self.btn_convert.config(text="⚡  Convertir a WAV")
        else:
            self.lbl_title.config(text="Haz clic para seleccionar archivos WAV")
            self.lbl_sub.config(text="Puedes seleccionar varios a la vez")
            self.lbl_dest.config(text="  Misma carpeta que los WAV  ")
            self.btn_convert.config(text="⚡  Convertir a MP3")
        self._clear_files()

    # ── Lógica de archivos ────────────────────────────────────────────────────
    def _add_files(self):
        conv_type = self.conversion_type.get()
        if conv_type == "mp3_to_wav":
            paths = filedialog.askopenfilenames(
                title="Selecciona archivos MP3",
                filetypes=[("Archivos MP3", "*.mp3"), ("Todos", "*.*")]
            )
        else:
            paths = filedialog.askopenfilenames(
                title="Selecciona archivos WAV",
                filetypes=[("Archivos WAV", "*.wav"), ("Todos", "*.*")]
            )
        for p in paths:
            if p not in self.files:
                self.files.append(p)
        self._refresh_list()

    def _clear_files(self):
        self.files.clear()
        self._refresh_list()
        self._set_status("", "")

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        for f in self.files:
            self.listbox.insert("end", f"  {os.path.basename(f)}")
        n = len(self.files)
        self.lbl_count.config(
            text=f"{n} archivo{'s' if n != 1 else ''} seleccionado{'s' if n != 1 else ''}"
            if n else "Sin archivos seleccionados"
        )

    def _choose_output(self):
        d = filedialog.askdirectory(title="Selecciona carpeta de destino")
        if d:
            self.output_dir = d
            self.lbl_dest.config(text=f"  {d}  ")

    def _reset_output(self):
        self.output_dir = ""
        if self.conversion_type.get() == "mp3_to_wav":
            self.lbl_dest.config(text="  Misma carpeta que los MP3  ")
        else:
            self.lbl_dest.config(text="  Misma carpeta que los WAV  ")

    # ── Conversión ────────────────────────────────────────────────────────────
    def _start_conversion(self):
        if self.converting:
            return
        if not self.files:
            conv_type = self.conversion_type.get()
            if conv_type == "mp3_to_wav":
                messagebox.showwarning("Sin archivos", "Agrega al menos un archivo MP3.")
            else:
                messagebox.showwarning("Sin archivos", "Agrega al menos un archivo WAV.")
            return
        self.converting = True
        self.btn_convert.config(state="disabled", text="⏳  Convirtiendo…")
        threading.Thread(target=self._convert_all, daemon=True).start()

    def _convert_all(self):
        total = len(self.files)
        ok = 0
        errors = []
        conv_type = self.conversion_type.get()

        for i, src in enumerate(self.files, 1):
            name = os.path.basename(src)
            self._set_status(f"Convirtiendo {i}/{total}: {name}", SUBTEXT)
            self._set_progress((i - 1) / total * 100)

            try:
                dest_dir = self.output_dir or os.path.dirname(src)
                base     = os.path.splitext(name)[0]

                if conv_type == "mp3_to_wav":
                    dest = os.path.join(dest_dir, base + ".wav")
                    audio = AudioSegment.from_mp3(src)
                    audio.export(dest, format="wav")
                else:
                    dest = os.path.join(dest_dir, base + ".mp3")
                    audio = AudioSegment.from_wav(src)
                    audio.export(dest, format="mp3", bitrate="192k")

                ok += 1
            except Exception as e:
                errors.append(f"{name}: {e}")

            time.sleep(0.05)

        self._set_progress(100)
        self.converting = False
        self.after(0, self._on_done, ok, errors)

    def _on_done(self, ok: int, errors: list):
        conv_type = self.conversion_type.get()
        if conv_type == "mp3_to_wav":
            self.btn_convert.config(state="normal", text="⚡  Convertir a WAV")
        else:
            self.btn_convert.config(state="normal", text="⚡  Convertir a MP3")

        if errors:
            msg = f"✅ {ok} convertido(s)  ·  ❌ {len(errors)} error(es):\n\n"
            msg += "\n".join(errors)
            self._set_status(f"✅ {ok} ok  ·  ❌ {len(errors)} errores", ERROR)
            messagebox.showerror("Conversión completada con errores", msg)
        else:
            self._set_status(f"✅ {ok} archivo(s) convertido(s) correctamente", SUCCESS)
            messagebox.showinfo("¡Listo!", f"Se convirtieron {ok} archivo(s) correctamente.")

    def _set_status(self, msg: str, color: str):
        self.after(0, lambda: self.lbl_status.config(text=msg, fg=color or SUBTEXT))

    def _set_progress(self, val: float):
        self.after(0, lambda: self.progress_var.set(val))


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = MP3toWAVApp()
    app.mainloop()

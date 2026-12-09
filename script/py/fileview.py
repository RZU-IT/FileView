import os
import sys
import queue
import threading
import time
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox, filedialog
from send2trash import send2trash
from PIL import Image, ImageOps
from datetime import datetime

import theme
from file_views import FileViews, VIEW_LABELS
from widgets import button
from file_index import EXTENSIONS, scan_files

theme.apply_defaults(ctk)


def app_directory():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    current = Path(__file__).resolve()
    return current.parents[2] if current.parent.name.lower() == "py" else current.parent


ROOT_DIR = app_directory()
SCRIPT_DIR = ROOT_DIR / "script"
IMAGE_DIR = SCRIPT_DIR / "images"
USER_DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RZU" / "FileView"
LOG_DIR = USER_DATA_DIR / "logs"
CONFIG_DIR = USER_DATA_DIR / "config"
APP_ICON = Path(getattr(sys, "_MEIPASS", SCRIPT_DIR)) / "images" / "app_icon.ico"
for directory in (LOG_DIR, CONFIG_DIR):
    directory.mkdir(parents=True, exist_ok=True)


class App(FileViews, ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FileView")
        if APP_ICON.exists():
            try:
                self.iconbitmap(str(APP_ICON))
            except Exception:
                pass
        self.geometry("1320x760")
        self.minsize(1120, 660)
        self.configure(fg_color=theme.BACKGROUND)
        self.files = []
        self.current_view = "Dashboard"
        self.selected_path = None
        self.preview_img = None
        self.thumbs = {}
        self.scanning = False
        self.display_limit = 120
        self.scan_roots = []
        self.scan_events = queue.Queue()
        self.stop_event = threading.Event()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(75, self.drain_scan)

        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(
            self, width=230, fg_color=theme.PANEL, corner_radius=0
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        self.content = ctk.CTkFrame(self, fg_color=theme.BACKGROUND)
        self.content.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(3, weight=1)

        self.preview = ctk.CTkFrame(
            self, width=350, fg_color=theme.PANEL, corner_radius=10
        )
        self.preview.grid(row=0, column=2, sticky="ns", padx=(0, 18), pady=18)
        self.preview.grid_propagate(False)

        ctk.CTkLabel(self.sidebar, text="FileView", font=("Segoe UI", 26, "bold")).pack(
            pady=(28, 4)
        )

        button(
            self.sidebar,
            text="Analyser mes dossiers",
            height=42,
            corner_radius=14,
            command=self.scan_personal_files,
        ).pack(fill="x", padx=18, pady=(0, 10))
        button(
            self.sidebar,
            text="Choisir un dossier",
            height=38,
            corner_radius=12,
            fg_color=theme.CARD,
            hover_color=theme.BORDER,
            command=self.choose_folder,
        ).pack(fill="x", padx=18, pady=(0, 10))
        button(
            self.sidebar,
            text="Arrêter l’analyse",
            height=38,
            corner_radius=12,
            fg_color=theme.DANGER,
            hover_color=theme.DANGER_HOVER,
            command=self.stop_scan,
        ).pack(fill="x", padx=18, pady=(0, 18))

        self.status = ctk.CTkLabel(
            self.sidebar,
            text="Choisissez un dossier",
            wraplength=185,
            text_color=theme.MUTED,
        )
        self.status.pack(padx=18, pady=(0, 18))

        self.progress = ctk.CTkProgressBar(self.sidebar, height=8)
        self.progress.pack(fill="x", padx=18, pady=(0, 20))
        self.progress.set(0)

        navigation = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        navigation.pack(fill="both", expand=True, padx=8)
        for name in [
            "Dashboard",
            "Gros fichiers",
            "Doublons",
            "Récents",
            "Documents",
            "Excel",
            "Photos",
            "Vidéos",
            "Archives",
            "Téléchargements",
        ]:
            button(
                navigation,
                text=VIEW_LABELS.get(name, name),
                height=34,
                corner_radius=7,
                fg_color=theme.CARD,
                hover_color=theme.BORDER,
                command=lambda n=name: self.change_view(n),
            ).pack(fill="x", padx=18, pady=5)

        self.title_label = ctk.CTkLabel(
            self.content, text="Vue d’ensemble", font=("Segoe UI", 27, "bold")
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.subtitle_label = ctk.CTkLabel(
            self.content,
            text="",
            text_color=theme.MUTED,
        )
        self.subtitle_label.grid(row=1, column=0, sticky="w", pady=(4, 14))

        self.search = ctk.CTkEntry(
            self.content,
            placeholder_text="Rechercher par nom ou chemin...",
            height=42,
            corner_radius=14,
            fg_color=theme.PANEL,
            border_color=theme.BORDER,
        )
        self.search.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        self.search.bind("<KeyRelease>", lambda e: self.render_current_view())

        self.list_frame = ctk.CTkScrollableFrame(
            self.content, fg_color=theme.PANEL, corner_radius=10
        )
        self.list_frame.grid(row=3, column=0, sticky="nsew")

        ctk.CTkLabel(self.preview, text="Aperçu", font=("Segoe UI", 24, "bold")).pack(
            anchor="w", padx=22, pady=(24, 14)
        )

        self.preview_box = ctk.CTkFrame(
            self.preview,
            fg_color=theme.BACKGROUND,
            corner_radius=8,
            width=314,
            height=245,
        )
        self.preview_box.pack(padx=18, pady=(0, 16))
        self.preview_box.pack_propagate(False)
        self.preview_box.grid_propagate(False)

        ctk.CTkLabel(
            self.preview_box, text="Sélectionnez un fichier", text_color=theme.MUTED
        ).place(relx=0.5, rely=0.5, anchor="center")

        self.info = ctk.CTkLabel(
            self.preview,
            text="Aucun fichier sélectionné",
            justify="left",
            anchor="w",
            wraplength=295,
            text_color=theme.TEXT,
        )
        self.info.pack(fill="x", padx=22, pady=(0, 18))

        button(
            self.preview,
            text="Voir / ouvrir le fichier",
            height=38,
            corner_radius=12,
            command=self.open_file,
        ).pack(fill="x", padx=22, pady=5)
        button(
            self.preview,
            text="Ouvrir le dossier",
            height=38,
            corner_radius=12,
            fg_color=theme.CARD,
            hover_color=theme.BORDER,
            command=self.open_folder,
        ).pack(fill="x", padx=22, pady=5)
        button(
            self.preview,
            text="Mettre à la corbeille",
            height=38,
            corner_radius=12,
            fg_color=theme.DANGER,
            hover_color=theme.DANGER_HOVER,
            command=self.delete_file,
        ).pack(fill="x", padx=22, pady=(20, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="FileView " + theme.VERSION + "\nRZU Informatique",
            text_color=theme.MUTED,
            font=("Segoe UI", 11),
        ).pack(pady=(10, 4))
        self.preview_actions = [
            widget
            for widget in self.preview.winfo_children()
            if isinstance(widget, ctk.CTkButton)
        ]
        self.action_colors = {
            widget: widget.cget("fg_color") for widget in self.preview_actions
        }
        for widget in self.preview_actions:
            widget.configure(state="disabled", fg_color=theme.CARD)
        self.stop_button = next(
            widget
            for widget in self.sidebar.winfo_children()
            if isinstance(widget, ctk.CTkButton)
            and widget.cget("text") == "Arrêter l’analyse"
        )
        self.stop_button.configure(state="disabled", fg_color=theme.CARD)
        self.render_dashboard()

    def get_personal_folders(self):
        home = os.path.expanduser("~")
        names = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]
        return [
            os.path.join(home, n)
            for n in names
            if os.path.exists(os.path.join(home, n))
        ]

    def scan_personal_files(self):
        folders = self.get_personal_folders()
        self.start_scan(folders)

    def choose_folder(self):
        folder = filedialog.askdirectory(title="Choisir un dossier à analyser")
        if folder:
            self.start_scan([folder])

    def start_scan(self, folders):
        if self.scanning:
            return
        self.scan_roots = folders
        self.files = []
        self.thumbs = {}
        self.clear_selection()
        self.scanning = True
        self.stop_button.configure(state="normal", fg_color=theme.DANGER)
        self.stop_event.clear()
        self.display_limit = 120
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        self.status.configure(text="Analyse en cours…")
        self.change_view("Dashboard")
        threading.Thread(target=self.scan_folders, args=(folders,), daemon=True).start()

    def stop_scan(self):
        if self.scanning:
            self.stop_event.set()
            self.status.configure(text="Arrêt demandé…")

    def scan_folders(self, folders):
        entries, skipped = scan_files(
            folders,
            self.stop_event,
            lambda count: self.scan_events.put(("progress", count)),
        )
        self.scan_events.put(("done", entries, skipped, self.stop_event.is_set()))

    def drain_scan(self):
        while not self.scan_events.empty():
            event = self.scan_events.get_nowait()
            if event[0] == "progress":
                self.status.configure(text=f"{event[1]} fichiers trouvés")
            else:
                self.files = event[1]
                self.scanning = False
                self.stop_button.configure(state="disabled", fg_color=theme.CARD)
                self.progress.stop()
                self.progress.configure(mode="determinate")
                self.progress.set(0 if event[3] else 1)
                state = "Analyse interrompue" if event[3] else "Analyse terminée"
                details = f"\n{event[2]} éléments inaccessibles" if event[2] else ""
                self.status.configure(
                    text=f"{state}\n{len(self.files)} fichiers{details}"
                )
                self.render_current_view()
        self.after(75, self.drain_scan)

    def close(self):
        self.stop_event.set()
        self.destroy()

    def get_type(self, ext):
        for cat, exts in EXTENSIONS.items():
            if ext in exts:
                return cat
        return None

    def change_view(self, name):
        if self.current_view != name:
            self.clear_selection()
        self.current_view = name
        self.display_limit = 120
        self.title_label.configure(text=VIEW_LABELS.get(name, name))
        self.render_current_view()

    def render_current_view(self):
        if self.current_view == "Dashboard":
            self.render_dashboard()
        else:
            self.render_file_view(self.current_view)

    def clear_list(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

    def get_items_for_view(self, view):
        items = list(self.files)
        if view in EXTENSIONS:
            return [f for f in items if f["type"] == view]
        if view == "Gros fichiers":
            return sorted(items, key=lambda f: f["size"], reverse=True)[:100]
        if view == "Doublons":
            sizes = {}
            for item in items:
                if item["size"]:
                    sizes.setdefault(item["size"], []).append(item)
            return sorted(
                [item for group in sizes.values() if len(group) > 1 for item in group],
                key=lambda f: (-f["size"], f["name"].lower()),
            )
        if view == "Récents":
            limit = time.time() - 30 * 24 * 60 * 60
            return sorted(
                [f for f in items if f["modified"] >= limit],
                key=lambda f: f["modified"],
                reverse=True,
            )
        if view == "Téléchargements":
            return [
                f
                for f in items
                if "\\Downloads\\" in f["path"] or "\\Téléchargements\\" in f["path"]
            ]
        return items

    def load_more(self):
        self.display_limit += 120
        self.render_current_view()

    def select_file(self, f):
        self.selected_path = f["path"]
        for widget in self.preview_actions:
            widget.configure(state="normal", fg_color=self.action_colors[widget])
        self.info.configure(
            text=f"Nom : {f['name']}\nType : {f['type']}\nTaille : {self.format_size(f['size'])}\nModifié : {self.format_date(f['modified'])}\n\nChemin :\n{f['path']}"
        )

        for w in self.preview_box.winfo_children():
            w.destroy()

        ext = os.path.splitext(f["path"])[1].lower()

        if ext in EXTENSIONS["Photos"]:
            try:
                img = Image.open(f["path"])
                img = ImageOps.exif_transpose(img)
                img.thumbnail((300, 225))
                self.preview_img = ctk.CTkImage(
                    light_image=img, dark_image=img, size=img.size
                )

                holder = ctk.CTkFrame(
                    self.preview_box, fg_color="transparent", width=300, height=225
                )
                holder.place(relx=0.5, rely=0.5, anchor="center")
                holder.pack_propagate(False)

                ctk.CTkLabel(holder, text="", image=self.preview_img).place(
                    relx=0.5, rely=0.5, anchor="center"
                )
            except (OSError, ValueError):
                ctk.CTkLabel(
                    self.preview_box, text="Aperçu impossible", text_color=theme.MUTED
                ).place(relx=0.5, rely=0.5, anchor="center")
        else:
            ctk.CTkLabel(
                self.preview_box, text=self.icon(f["type"]), font=("Segoe UI", 78)
            ).place(relx=0.5, rely=0.45, anchor="center")
            ctk.CTkLabel(
                self.preview_box,
                text="Ouvrez le fichier pour le consulter",
                text_color=theme.MUTED,
            ).place(relx=0.5, rely=0.78, anchor="center")

    def clear_selection(self):
        self.selected_path = None
        self.preview_img = None
        for widget in self.preview_actions:
            widget.configure(state="disabled", fg_color=theme.CARD)
        self.info.configure(text="Aucun fichier sélectionné")
        for widget in self.preview_box.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.preview_box, text="Sélectionnez un fichier", text_color=theme.MUTED
        ).place(relx=0.5, rely=0.5, anchor="center")

    def open_direct(self, f):
        self.select_file(f)
        if os.path.exists(f["path"]):
            os.startfile(f["path"])

    def open_file(self):
        if self.selected_path and os.path.exists(self.selected_path):
            os.startfile(self.selected_path)

    def open_folder(self):
        if self.selected_path and os.path.exists(self.selected_path):
            os.startfile(os.path.dirname(self.selected_path))

    def delete_file(self):
        if not self.selected_path:
            messagebox.showinfo("Info", "Sélectionnez un fichier.")
            return
        if messagebox.askyesno(
            "Confirmation", "Envoyer ce fichier dans la corbeille ?"
        ):
            try:
                send2trash(self.selected_path)
                self.files = [f for f in self.files if f["path"] != self.selected_path]
                self.selected_path = None
                for widget in self.preview_actions:
                    widget.configure(state="disabled", fg_color=theme.CARD)
                self.info.configure(text="Fichier mis à la corbeille.")
                for w in self.preview_box.winfo_children():
                    w.destroy()
                ctk.CTkLabel(
                    self.preview_box,
                    text="Fichier mis à la corbeille",
                    text_color=theme.MUTED,
                ).place(relx=0.5, rely=0.5, anchor="center")
                self.render_current_view()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

    def icon(self, name):
        return {
            "Documents": "TXT",
            "Excel": "XLS",
            "Photos": "IMG",
            "Vidéos": "VID",
            "Archives": "ZIP",
        }.get(name, "FILE")

    def format_size(self, size):
        if size < 1024:
            return f"{size} o"
        if size < 1024**2:
            return f"{size / 1024:.1f} Ko"
        if size < 1024**3:
            return f"{size / 1024**2:.1f} Mo"
        return f"{size / 1024**3:.1f} Go"

    def format_date(self, timestamp):
        try:
            return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y")
        except:
            return "Date inconnue"


if __name__ == "__main__":
    app = App()
    app.mainloop()

import customtkinter as ctk
from PIL import Image, ImageOps
import theme
from widgets import button

VIEW_LABELS = {"Dashboard": "Vue d’ensemble", "Doublons": "Même taille"}


class FileViews:
    def render_dashboard(self):
        self.clear_list()
        self.title_label.configure(text="Vue d’ensemble")
        count = len(self.files)
        total_size = sum(entry["size"] for entry in self.files)
        noun = "fichier trouvé" if count == 1 else "fichiers trouvés"
        self.subtitle_label.configure(
            text=f"{count} {noun} · {self.format_size(total_size)}"
        )
        grid = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        grid.pack(fill="x", padx=10, pady=10)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="category")
        for index, name in enumerate(
            (
                "Photos",
                "Vidéos",
                "Documents",
                "Excel",
                "Archives",
                "Gros fichiers",
                "Doublons",
                "Récents",
            )
        ):
            entries = self.get_items_for_view(name)
            size = sum(entry["size"] for entry in entries)
            noun = "fichier" if len(entries) == 1 else "fichiers"
            label = VIEW_LABELS.get(name, name)
            tile = button(
                grid,
                text=f"{label}\n{len(entries)} {noun} · {self.format_size(size)}",
                height=100,
                anchor="w",
                font=("Segoe UI", 15),
                fg_color=theme.CARD,
                hover_color=theme.BORDER,
                corner_radius=8,
                command=lambda view=name: self.change_view(view),
            )
            tile.grid(row=index // 2, column=index % 2, sticky="ew", padx=6, pady=6)

    def render_file_view(self, view):
        self.clear_list()
        query = self.search.get().lower().strip()
        items = self.get_items_for_view(view)
        if query:
            items = [
                f
                for f in items
                if query in f["name"].lower() or query in f["path"].lower()
            ]
        if self.selected_path and not any(
            item["path"] == self.selected_path for item in items
        ):
            self.clear_selection()
        total_size = sum(f["size"] for f in items)
        self.subtitle_label.configure(
            text=f"{len(items)} {'fichier' if len(items) == 1 else 'fichiers'} • {self.format_size(total_size)}"
        )
        if view == "Photos":
            self.render_gallery(items)
        else:
            self.render_table(items)

    def render_table(self, items):
        header = ctk.CTkFrame(self.list_frame, fg_color="#100c1d", corner_radius=12)
        header.pack(fill="x", padx=10, pady=(10, 6))
        header.grid_columnconfigure(1, weight=1)
        labels = [
            ("Type", 0, 70),
            ("Nom", 1, 0),
            ("Taille", 2, 100),
            ("Date", 3, 100),
            ("", 4, 80),
        ]
        for txt, col, w in labels:
            ctk.CTkLabel(
                header,
                text=txt,
                font=("Segoe UI", 12, "bold"),
                text_color=theme.MUTED,
                anchor="w",
                width=w,
            ).grid(row=0, column=col, sticky="ew", padx=10, pady=10)
        for f in items[: self.display_limit]:
            self.add_table_row(f)
        if len(items) > self.display_limit:
            button(
                self.list_frame,
                text=f"Charger plus ({self.display_limit}/{len(items)})",
                height=40,
                corner_radius=14,
                command=self.load_more,
            ).pack(fill="x", padx=18, pady=16)

    def add_table_row(self, f):
        row = ctk.CTkFrame(self.list_frame, fg_color=theme.CARD, corner_radius=14)
        row.pack(fill="x", padx=10, pady=4)
        row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            row, text=self.icon(f["type"]), font=("Segoe UI", 20), width=70
        ).grid(row=0, column=0, padx=8, pady=10)
        name_label = ctk.CTkLabel(
            row, text=f["name"], font=("Segoe UI", 14, "bold"), anchor="w"
        )
        name_label.grid(row=0, column=1, sticky="ew", padx=8)
        ctk.CTkLabel(
            row,
            text=self.format_size(f["size"]),
            font=("Segoe UI", 13),
            text_color=theme.TEXT,
            width=100,
            anchor="w",
        ).grid(row=0, column=2, padx=8)
        ctk.CTkLabel(
            row,
            text=self.format_date(f["modified"]),
            font=("Segoe UI", 13),
            text_color=theme.MUTED,
            width=100,
            anchor="w",
        ).grid(row=0, column=3, padx=8)
        button(
            row,
            text="Voir",
            width=70,
            height=30,
            corner_radius=10,
            command=lambda: self.open_direct(f),
        ).grid(row=0, column=4, padx=10)

        for widget in [row, name_label]:
            widget.bind("<Button-1>", lambda e, file=f: self.select_file(file))

    def render_gallery(self, items):
        grid = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=12)
        for col in range(5):
            grid.grid_columnconfigure(col, weight=1)

        for i, f in enumerate(items[: self.display_limit]):
            card = ctk.CTkFrame(
                grid, fg_color=theme.CARD, corner_radius=16, width=150, height=190
            )
            card.grid(row=i // 5, column=i % 5, sticky="nsew", padx=7, pady=7)
            card.grid_propagate(False)
            card.pack_propagate(False)

            img_label = ctk.CTkLabel(
                card,
                text="IMG",
                font=("Segoe UI", 38),
                width=130,
                height=105,
                fg_color=theme.BACKGROUND,
                corner_radius=12,
            )
            img_label.pack(padx=10, pady=(10, 6))

            thumb = self.get_thumb(f["path"], (126, 100))
            if thumb:
                img_label.configure(text="", image=thumb)

            name_label = ctk.CTkLabel(
                card, text=f["name"], font=("Segoe UI", 12, "bold"), wraplength=125
            )
            name_label.pack(padx=8)

            ctk.CTkLabel(
                card,
                text=self.format_size(f["size"]),
                font=("Segoe UI", 11),
                text_color=theme.MUTED,
            ).pack()

            button(
                card,
                text="Voir",
                height=28,
                corner_radius=9,
                command=lambda file=f: self.open_direct(file),
            ).pack(padx=10, pady=(6, 10), fill="x")

            for widget in [card, img_label, name_label]:
                widget.bind("<Button-1>", lambda e, file=f: self.select_file(file))

        if len(items) > self.display_limit:
            button(
                self.list_frame,
                text=f"Charger plus ({self.display_limit}/{len(items)})",
                height=40,
                corner_radius=14,
                command=self.load_more,
            ).pack(fill="x", padx=18, pady=16)

    def get_thumb(self, path, size):
        key = (path, size)
        if key in self.thumbs:
            return self.thumbs[key]
        try:
            img = Image.open(path)
            img = ImageOps.exif_transpose(img)
            img.thumbnail(size)
            thumb = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.thumbs[key] = thumb
            return thumb
        except (OSError, ValueError):
            return None

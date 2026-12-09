import os,sys,threading,time
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox, filedialog
from send2trash import send2trash
from PIL import Image,ImageOps
from datetime import datetime

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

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

EXTENSIONS={
"Documents":[".pdf",".doc",".docx",".txt",".rtf",".odt"],
"Excel":[".xls",".xlsx",".csv",".ods"],
"Photos":[".jpg",".jpeg",".png",".webp",".gif",".bmp",".tiff"],
"Vidéos":[".mp4",".mov",".avi",".mkv",".wmv",".webm"],
"Archives":[".zip",".rar",".7z"]
}

EXCLUSIONS=["AppData","node_modules",".git",".venv","venv","__pycache__","dist","build",".cache",".gradle",".android"]

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("RZU FileView - Mes fichiers personnels")
        if APP_ICON.exists():
            try:
                self.iconbitmap(str(APP_ICON))
            except Exception:
                pass
        self.geometry("1320x760")
        self.minsize(1120,660)
        self.configure(fg_color="#0f0b1a")
        self.files=[]
        self.current_view="Dashboard"
        self.selected_path=None
        self.preview_img=None
        self.thumbs={}
        self.scanning=False
        self.display_limit=120
        self.scan_roots=[]

        self.grid_columnconfigure(1,weight=1)
        self.grid_columnconfigure(2,weight=0)
        self.grid_rowconfigure(0,weight=1)

        self.sidebar=ctk.CTkFrame(self,width=230,fg_color="#151027",corner_radius=0)
        self.sidebar.grid(row=0,column=0,sticky="ns")
        self.sidebar.grid_propagate(False)

        self.content=ctk.CTkFrame(self,fg_color="#0f0b1a")
        self.content.grid(row=0,column=1,sticky="nsew",padx=18,pady=18)
        self.content.grid_columnconfigure(0,weight=1)
        self.content.grid_rowconfigure(3,weight=1)

        self.preview=ctk.CTkFrame(self,width=350,fg_color="#151027",corner_radius=22)
        self.preview.grid(row=0,column=2,sticky="ns",padx=(0,18),pady=18)
        self.preview.grid_propagate(False)

        ctk.CTkLabel(self.sidebar,text="RZU FileView",font=("Segoe UI",28,"bold")).pack(pady=(28,4))
        ctk.CTkLabel(self.sidebar,text="Tes fichiers utiles",font=("Segoe UI",13),text_color="#a7a1c2").pack(pady=(0,24))

        ctk.CTkButton(self.sidebar,text="Scanner mes fichiers",height=42,corner_radius=14,command=self.scan_personal_files).pack(fill="x",padx=18,pady=(0,10))
        ctk.CTkButton(self.sidebar,text="Choisir un dossier",height=38,corner_radius=12,fg_color="#287a54",hover_color="#329466",command=self.choose_folder).pack(fill="x",padx=18,pady=(0,10))
        ctk.CTkButton(self.sidebar,text="Stop scan",height=38,corner_radius=12,fg_color="#7f1d1d",hover_color="#991b1b",command=self.stop_scan).pack(fill="x",padx=18,pady=(0,18))

        self.status=ctk.CTkLabel(self.sidebar,text="Aucun scan lancé",wraplength=185,text_color="#a7a1c2")
        self.status.pack(padx=18,pady=(0,18))

        self.progress=ctk.CTkProgressBar(self.sidebar,height=8)
        self.progress.pack(fill="x",padx=18,pady=(0,20))
        self.progress.set(0)

        for name in ["Dashboard","Gros fichiers","Doublons","Récents","Documents","Excel","Photos","Vidéos","Archives","Téléchargements"]:
            ctk.CTkButton(self.sidebar,text=name,height=38,corner_radius=12,fg_color="#21183d",hover_color="#32245c",command=lambda n=name:self.change_view(n)).pack(fill="x",padx=18,pady=5)

        self.title_label=ctk.CTkLabel(self.content,text="Dashboard",font=("Segoe UI",30,"bold"))
        self.title_label.grid(row=0,column=0,sticky="w")

        self.subtitle_label=ctk.CTkLabel(self.content,text="Clique sur Scanner mes fichiers.",text_color="#a7a1c2")
        self.subtitle_label.grid(row=1,column=0,sticky="w",pady=(4,14))

        self.search=ctk.CTkEntry(self.content,placeholder_text="Rechercher par nom ou chemin...",height=42,corner_radius=14,fg_color="#151027",border_color="#2b214c")
        self.search.grid(row=2,column=0,sticky="ew",pady=(0,14))
        self.search.bind("<KeyRelease>",lambda e:self.render_current_view())

        self.list_frame=ctk.CTkScrollableFrame(self.content,fg_color="#151027",corner_radius=22)
        self.list_frame.grid(row=3,column=0,sticky="nsew")

        ctk.CTkLabel(self.preview,text="Aperçu",font=("Segoe UI",24,"bold")).pack(anchor="w",padx=22,pady=(24,14))

        self.preview_box=ctk.CTkFrame(self.preview,fg_color="#0f0b1a",corner_radius=18,width=314,height=245)
        self.preview_box.pack(padx=18,pady=(0,16))
        self.preview_box.pack_propagate(False)
        self.preview_box.grid_propagate(False)

        ctk.CTkLabel(self.preview_box,text="Sélectionne un fichier",text_color="#a7a1c2").place(relx=.5,rely=.5,anchor="center")

        self.info=ctk.CTkLabel(self.preview,text="Aucun fichier sélectionné",justify="left",anchor="w",wraplength=295,text_color="#d8d3ea")
        self.info.pack(fill="x",padx=22,pady=(0,18))

        ctk.CTkButton(self.preview,text="Voir / ouvrir le fichier",height=38,corner_radius=12,command=self.open_file).pack(fill="x",padx=22,pady=5)
        ctk.CTkButton(self.preview,text="Ouvrir le dossier",height=38,corner_radius=12,fg_color="#21183d",hover_color="#32245c",command=self.open_folder).pack(fill="x",padx=22,pady=5)
        ctk.CTkButton(self.preview,text="Supprimer dans la corbeille",height=38,corner_radius=12,fg_color="#7f1d1d",hover_color="#991b1b",command=self.delete_file).pack(fill="x",padx=22,pady=(20,5))

        self.render_dashboard()

    def get_personal_folders(self):
        home=os.path.expanduser("~")
        names=["Desktop","Documents","Downloads","Pictures","Videos","Music"]
        return [os.path.join(home,n) for n in names if os.path.exists(os.path.join(home,n))]

    def scan_personal_files(self):
        folders=self.get_personal_folders()
        self.start_scan(folders)

    def choose_folder(self):
        folder=filedialog.askdirectory(title="Choisir un dossier à analyser")
        if folder:
            self.start_scan([folder])

    def start_scan(self,folders):
        if self.scanning:
            return
        self.scan_roots=folders
        self.files=[]
        self.thumbs={}
        self.selected_path=None
        self.scanning=True
        self.display_limit=120
        self.progress.set(0)
        self.status.configure(text="Scan de tes fichiers...")
        self.change_view("Dashboard")
        threading.Thread(target=self.scan_folders,args=(folders,),daemon=True).start()

    def stop_scan(self):
        self.scanning=False
        self.status.configure(text="Arrêt demandé...")

    def scan_folders(self,folders):
        count=0
        last_update=time.time()
        for folder in folders:
            if not self.scanning:break
            for root,dirs,files in os.walk(folder):
                if not self.scanning:break
                dirs[:]=[d for d in dirs if d not in EXCLUSIONS and not d.startswith(".")]
                for file in files:
                    ext=os.path.splitext(file)[1].lower()
                    file_type=self.get_type(ext)
                    if not file_type:continue
                    path=os.path.join(root,file)
                    try:
                        size=os.path.getsize(path)
                        modified=os.path.getmtime(path)
                    except:
                        continue
                    self.files.append({"type":file_type,"name":file,"size":size,"path":path,"modified":modified})
                    count+=1
                    if time.time()-last_update>.35:
                        last_update=time.time()
                        self.after(0,lambda c=count:self.status.configure(text=f"Scan en cours...\n{c} fichiers trouvés"))
                        self.after(0,self.pulse_progress)
        self.scanning=False
        self.after(0,lambda:self.status.configure(text=f"Scan terminé\n{len(self.files)} fichiers trouvés"))
        self.after(0,lambda:self.progress.set(1))
        self.after(0,self.render_dashboard)

    def pulse_progress(self):
        v=self.progress.get()
        self.progress.set(.15 if v>.9 else v+.05)

    def get_type(self,ext):
        for cat,exts in EXTENSIONS.items():
            if ext in exts:return cat
        return None

    def change_view(self,name):
        self.current_view=name
        self.display_limit=120
        self.title_label.configure(text=name)
        self.render_current_view()

    def render_current_view(self):
        if self.current_view=="Dashboard":
            self.render_dashboard()
        else:
            self.render_file_view(self.current_view)

    def clear_list(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

    def render_dashboard(self):
        self.clear_list()
        self.title_label.configure(text="Dashboard")
        total_size=sum(f["size"] for f in self.files)
        self.subtitle_label.configure(text=f"{len(self.files)} fichiers trouvés • {self.format_size(total_size)}")

        grid=ctk.CTkFrame(self.list_frame,fg_color="transparent")
        grid.pack(fill="x",padx=14,pady=14)
        grid.grid_columnconfigure((0,1),weight=1)

        cards=["Photos","Vidéos","Documents","Excel","Archives","Gros fichiers","Doublons","Récents"]
        for i,name in enumerate(cards):
            items=self.get_items_for_view(name)
            size=sum(f["size"] for f in items)
            card=ctk.CTkFrame(grid,fg_color="#1b1430",corner_radius=20)
            card.grid(row=i//2,column=i%2,sticky="ew",padx=8,pady=8)
            ctk.CTkLabel(card,text=f"{self.icon(name)} {name}",font=("Segoe UI",19,"bold")).pack(anchor="w",padx=18,pady=(16,4))
            ctk.CTkLabel(card,text=f"{len(items)} fichiers",font=("Segoe UI",14),text_color="#d8d3ea").pack(anchor="w",padx=18)
            ctk.CTkLabel(card,text=self.format_size(size),font=("Segoe UI",13),text_color="#a7a1c2").pack(anchor="w",padx=18,pady=(0,12))
            ctk.CTkButton(card,text="Voir",height=32,corner_radius=10,command=lambda n=name:self.change_view(n)).pack(anchor="w",padx=18,pady=(0,16))

    def get_items_for_view(self,view):
        items=list(self.files)
        if view in EXTENSIONS:
            return [f for f in items if f["type"]==view]
        if view=="Gros fichiers":
            return sorted(items,key=lambda f:f["size"],reverse=True)[:100]
        if view=="Doublons":
            sizes={}
            for item in items:
                if item["size"]:
                    sizes.setdefault(item["size"],[]).append(item)
            return sorted([item for group in sizes.values() if len(group)>1 for item in group],key=lambda f:(-f["size"],f["name"].lower()))
        if view=="Récents":
            limit=time.time()-30*24*60*60
            return sorted([f for f in items if f["modified"]>=limit],key=lambda f:f["modified"],reverse=True)
        if view=="Téléchargements":
            return [f for f in items if "\\Downloads\\" in f["path"] or "\\Téléchargements\\" in f["path"]]
        return items

    def render_file_view(self,view):
        self.clear_list()
        query=self.search.get().lower().strip()
        items=self.get_items_for_view(view)
        if query:
            items=[f for f in items if query in f["name"].lower() or query in f["path"].lower()]
        total_size=sum(f["size"] for f in items)
        self.subtitle_label.configure(text=f"{len(items)} fichiers • {self.format_size(total_size)}")
        if view=="Photos":
            self.render_gallery(items)
        else:
            self.render_table(items)

    def render_table(self,items):
        header=ctk.CTkFrame(self.list_frame,fg_color="#100c1d",corner_radius=12)
        header.pack(fill="x",padx=10,pady=(10,6))
        header.grid_columnconfigure(1,weight=1)
        labels=[("Type",0,70),("Nom",1,0),("Taille",2,100),("Date",3,100),("",4,80)]
        for txt,col,w in labels:
            ctk.CTkLabel(header,text=txt,font=("Segoe UI",12,"bold"),text_color="#a7a1c2",anchor="w",width=w).grid(row=0,column=col,sticky="ew",padx=10,pady=10)
        for f in items[:self.display_limit]:
            self.add_table_row(f)
        if len(items)>self.display_limit:
            ctk.CTkButton(self.list_frame,text=f"Charger plus ({self.display_limit}/{len(items)})",height=40,corner_radius=14,command=self.load_more).pack(fill="x",padx=18,pady=16)

    def add_table_row(self,f):
        row=ctk.CTkFrame(self.list_frame,fg_color="#1b1430",corner_radius=14)
        row.pack(fill="x",padx=10,pady=4)
        row.grid_columnconfigure(1,weight=1)

        ctk.CTkLabel(row,text=self.icon(f["type"]),font=("Segoe UI",20),width=70).grid(row=0,column=0,padx=8,pady=10)
        name_label=ctk.CTkLabel(row,text=f["name"],font=("Segoe UI",14,"bold"),anchor="w")
        name_label.grid(row=0,column=1,sticky="ew",padx=8)
        ctk.CTkLabel(row,text=self.format_size(f["size"]),font=("Segoe UI",13),text_color="#d8d3ea",width=100,anchor="w").grid(row=0,column=2,padx=8)
        ctk.CTkLabel(row,text=self.format_date(f["modified"]),font=("Segoe UI",13),text_color="#a7a1c2",width=100,anchor="w").grid(row=0,column=3,padx=8)
        ctk.CTkButton(row,text="Voir",width=70,height=30,corner_radius=10,command=lambda:self.open_direct(f)).grid(row=0,column=4,padx=10)

        for widget in [row,name_label]:
            widget.bind("<Button-1>",lambda e,file=f:self.select_file(file))

    def render_gallery(self,items):
        grid=ctk.CTkFrame(self.list_frame,fg_color="transparent")
        grid.pack(fill="x",padx=12,pady=12)
        for col in range(5):
            grid.grid_columnconfigure(col,weight=1)

        for i,f in enumerate(items[:self.display_limit]):
            card=ctk.CTkFrame(grid,fg_color="#1b1430",corner_radius=16,width=150,height=190)
            card.grid(row=i//5,column=i%5,sticky="nsew",padx=7,pady=7)
            card.grid_propagate(False)
            card.pack_propagate(False)

            img_label=ctk.CTkLabel(card,text="🖼️",font=("Segoe UI",38),width=130,height=105,fg_color="#0f0b1a",corner_radius=12)
            img_label.pack(padx=10,pady=(10,6))

            thumb=self.get_thumb(f["path"],(126,100))
            if thumb:
                img_label.configure(text="",image=thumb)

            name_label=ctk.CTkLabel(card,text=f["name"],font=("Segoe UI",12,"bold"),wraplength=125)
            name_label.pack(padx=8)

            ctk.CTkLabel(card,text=self.format_size(f["size"]),font=("Segoe UI",11),text_color="#a7a1c2").pack()

            ctk.CTkButton(card,text="Voir",height=28,corner_radius=9,command=lambda file=f:self.open_direct(file)).pack(padx=10,pady=(6,10),fill="x")

            for widget in [card,img_label,name_label]:
                widget.bind("<Button-1>",lambda e,file=f:self.select_file(file))

        if len(items)>self.display_limit:
            ctk.CTkButton(self.list_frame,text=f"Charger plus ({self.display_limit}/{len(items)})",height=40,corner_radius=14,command=self.load_more).pack(fill="x",padx=18,pady=16)

    def get_thumb(self,path,size):
        key=(path,size)
        if key in self.thumbs:return self.thumbs[key]
        try:
            img=Image.open(path)
            img=ImageOps.exif_transpose(img)
            img.thumbnail(size)
            thumb=ctk.CTkImage(light_image=img,dark_image=img,size=img.size)
            self.thumbs[key]=thumb
            return thumb
        except:
            return None

    def load_more(self):
        self.display_limit+=120
        self.render_current_view()

    def select_file(self,f):
        self.selected_path=f["path"]
        self.info.configure(text=f'Nom : {f["name"]}\nType : {f["type"]}\nTaille : {self.format_size(f["size"])}\nModifié : {self.format_date(f["modified"])}\n\nChemin :\n{f["path"]}')

        for w in self.preview_box.winfo_children():
            w.destroy()

        ext=os.path.splitext(f["path"])[1].lower()

        if ext in EXTENSIONS["Photos"]:
            try:
                img=Image.open(f["path"])
                img=ImageOps.exif_transpose(img)
                img.thumbnail((300,225))
                self.preview_img=ctk.CTkImage(light_image=img,dark_image=img,size=img.size)

                holder=ctk.CTkFrame(self.preview_box,fg_color="transparent",width=300,height=225)
                holder.place(relx=.5,rely=.5,anchor="center")
                holder.pack_propagate(False)

                ctk.CTkLabel(holder,text="",image=self.preview_img).place(relx=.5,rely=.5,anchor="center")
            except:
                ctk.CTkLabel(self.preview_box,text="Aperçu impossible",text_color="#a7a1c2").place(relx=.5,rely=.5,anchor="center")
        else:
            ctk.CTkLabel(self.preview_box,text=self.icon(f["type"]),font=("Segoe UI",78)).place(relx=.5,rely=.45,anchor="center")
            ctk.CTkLabel(self.preview_box,text="Clique sur Voir pour ouvrir",text_color="#a7a1c2").place(relx=.5,rely=.78,anchor="center")

    def open_direct(self,f):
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
            messagebox.showinfo("Info","Sélectionne un fichier.")
            return
        if messagebox.askyesno("Confirmation","Envoyer ce fichier dans la corbeille ?"):
            try:
                send2trash(self.selected_path)
                self.files=[f for f in self.files if f["path"]!=self.selected_path]
                self.selected_path=None
                self.info.configure(text="Fichier supprimé.")
                for w in self.preview_box.winfo_children():
                    w.destroy()
                ctk.CTkLabel(self.preview_box,text="Fichier supprimé",text_color="#a7a1c2").place(relx=.5,rely=.5,anchor="center")
                self.render_current_view()
            except Exception as e:
                messagebox.showerror("Erreur",str(e))

    def icon(self,name):
        return {"Documents":"📄","Excel":"📊","Photos":"🖼️","Vidéos":"🎬","Archives":"📦","Gros fichiers":"💾","Doublons":"⧉","Récents":"🕒","Téléchargements":"⬇️"}.get(name,"📁")

    def format_size(self,size):
        if size<1024:return f"{size} o"
        if size<1024**2:return f"{size/1024:.1f} Ko"
        if size<1024**3:return f"{size/1024**2:.1f} Mo"
        return f"{size/1024**3:.1f} Go"

    def format_date(self,timestamp):
        try:return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y")
        except:return "Date inconnue"

if __name__ == "__main__":
    app=App()
    app.mainloop()

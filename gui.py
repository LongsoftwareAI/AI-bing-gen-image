"""
Bing Image Creator - Table-Based GUI
New design with per-row reference images and multi-threading support.
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from tkinter import dnd  # For drag and drop
from PIL import Image
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import json
import random
from datetime import date
import yaml
import winsound  # For sound notifications
from bing_image_creator import BingImageCreator
from flow_image_creator import FlowImageCreator
from google_banana_api import GoogleBananaGenerator

# Appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class PromptRow:
    """Represents a single prompt row in the table."""
    MODELS = ["DALL-E 3", "MAI Image 1", "GPT-4o"]
    RATIOS = ["1:1", "7:4", "4:7"]
    STYLES = {
        "None": "",
        "Anime": ", anime style, vibrant colors, Japanese animation",
        "Realistic": ", photorealistic, highly detailed, 8k resolution",
        "Watercolor": ", watercolor painting style, soft edges, artistic",
        "Oil Paint": ", oil painting style, classical art, rich textures",
        "3D Render": ", 3D rendered, octane render, unreal engine",
        "Pixel Art": ", pixel art style, retro game, 8-bit",
        "Sketch": ", pencil sketch, black and white, hand-drawn",
        "Cartoon": ", cartoon style, bold outlines, colorful",
        "Cinematic": ", cinematic lighting, movie scene, dramatic"
    }
    MAX_RETRIES = 3
    
    def __init__(self, parent, index, on_delete, on_image_select, on_duplicate=None, default_model="DALL-E 3", default_ratio="1:1", default_style="None"):
        self.index = index
        self.parent = parent
        self.retry_count = 0  # For auto-retry feature
        
        # Main container
        self.container = ctk.CTkFrame(parent, fg_color="transparent")
        self.container.pack(fill="x", pady=2, padx=5)
        
        # Row frame
        self.frame = ctk.CTkFrame(self.container, fg_color="#2d2d44", corner_radius=8, height=50)
        self.frame.pack(fill="x")
        self.frame.pack_propagate(False)
        
        self.reference_image = None
        self.status = "pending"  # pending, running, done, error
        self.result_folder = None
        self.thumbnails = []  # Store CTkImage references
        
        # Index label
        self.idx_label = ctk.CTkLabel(self.frame, text=f"{index}", width=30, 
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.idx_label.pack(side="left", padx=3)
        
        # Reference image button
        self.img_btn = ctk.CTkButton(self.frame, text="📷", width=35, height=30,
                                      fg_color="#1e1e2e", hover_color="#9C27B0",
                                      command=lambda: on_image_select(self))
        self.img_btn.pack(side="left", padx=2)
        
        # Model dropdown
        self.model_var = ctk.StringVar(value=default_model)
        self.model_dropdown = ctk.CTkOptionMenu(self.frame, values=self.MODELS, 
                                                 variable=self.model_var, width=90, height=30,
                                                 fg_color="#1e1e2e", button_color="#4CAF50")
        self.model_dropdown.pack(side="left", padx=2)
        
        # Ratio dropdown
        self.ratio_var = ctk.StringVar(value=default_ratio)
        self.ratio_dropdown = ctk.CTkOptionMenu(self.frame, values=self.RATIOS,
                                                 variable=self.ratio_var, width=60, height=30,
                                                 fg_color="#1e1e2e", button_color="#2196F3")
        self.ratio_dropdown.pack(side="left", padx=2)
        
        # Style dropdown
        self.style_var = ctk.StringVar(value=default_style)
        self.style_dropdown = ctk.CTkOptionMenu(self.frame, values=list(self.STYLES.keys()),
                                                 variable=self.style_var, width=80, height=30,
                                                 fg_color="#1e1e2e", button_color="#E91E63")
        self.style_dropdown.pack(side="left", padx=2)
        
        # Prompt entry
        self.prompt_entry = ctk.CTkEntry(self.frame, placeholder_text="Nhập prompt...",
                                          fg_color="#1e1e2e", height=30)
        self.prompt_entry.pack(side="left", fill="x", expand=True, padx=3)
        
        # Status label
        self.status_label = ctk.CTkLabel(self.frame, text="⏳", width=30)
        self.status_label.pack(side="left", padx=2)
        
        # Result button (open folder)
        self.result_btn = ctk.CTkButton(self.frame, text="📁", width=35, height=30,
                                         fg_color="#1e1e2e", hover_color="#4CAF50",
                                         command=self._open_result, state="disabled")
        self.result_btn.pack(side="left", padx=2)
        
        # Duplicate button
        self.dup_btn = ctk.CTkButton(self.frame, text="📋", width=35, height=30,
                                      fg_color="#2196F3", hover_color="#1976D2",
                                      command=lambda: on_duplicate(self) if on_duplicate else None)
        self.dup_btn.pack(side="left", padx=2)
        
        # Delete button
        self.del_btn = ctk.CTkButton(self.frame, text="❌", width=35, height=30,
                                      fg_color="#f44336", hover_color="#d32f2f",
                                      command=lambda: on_delete(self))
        self.del_btn.pack(side="left", padx=2)
        
        # Thumbnail gallery (hidden by default)
        self.gallery_frame = ctk.CTkFrame(self.container, fg_color="#1e1e2e", corner_radius=8, height=80)
        self.gallery_visible = False
    
    def get_prompt(self):
        return self.prompt_entry.get().strip()
    
    def get_style(self):
        return self.style_var.get()
    
    def get_full_prompt(self):
        """Get prompt with style suffix appended."""
        prompt = self.get_prompt()
        style_key = self.style_var.get()
        style_suffix = self.STYLES.get(style_key, "")
        return prompt + style_suffix if prompt else ""
    
    def get_model(self):
        return self.model_var.get()
    
    def get_ratio(self):
        # Map short ratio to full format
        ratio_map = {"1:1": "1:1 (Vuông)", "7:4": "7:4 (Ngang)", "4:7": "4:7 (Dọc)"}
        return ratio_map.get(self.ratio_var.get(), "1:1 (Vuông)")
    
    def set_status(self, status):
        self.status = status
        icons = {"pending": "⏳", "running": "🔄", "done": "✅", "error": "❌"}
        self.status_label.configure(text=icons.get(status, "⏳"))
        if status == "done":
            self.result_btn.configure(state="normal")
            # Load and show thumbnails
            self._load_thumbnails()
    
    def set_reference_image(self, path):
        self.reference_image = path
        if path and os.path.exists(path):
            try:
                # Load and display thumbnail on button
                img = Image.open(path)
                img.thumbnail((30, 30))
                self.ref_img_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(30, 30))
                self.img_btn.configure(image=self.ref_img_ctk, text="", fg_color="#9C27B0")
            except Exception:
                self.img_btn.configure(text="🖼️", fg_color="#9C27B0", image=None)
        else:
            self.img_btn.configure(text="📷", fg_color="#1e1e2e", image=None)
    
    def _load_thumbnails(self):
        """Load generated image thumbnails."""
        print(f"[DEBUG] _load_thumbnails called, result_folder: {self.result_folder}")
        
        if not self.result_folder:
            print("[DEBUG] No result_folder set")
            return
            
        if not os.path.exists(self.result_folder):
            print(f"[DEBUG] Folder does not exist: {self.result_folder}")
            return
        
        # Clear existing thumbnails
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()
        self.thumbnails.clear()
        
        # Find images
        image_files = []
        for f in os.listdir(self.result_folder):
            if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                image_files.append(os.path.join(self.result_folder, f))
        
        print(f"[DEBUG] Found {len(image_files)} images")
        
        if not image_files:
            return
        
        # Show gallery frame
        self.gallery_frame.pack(fill="x", pady=(5, 0))
        self.gallery_frame.pack_propagate(False)
        self.gallery_visible = True
        
        # Create thumbnails in a horizontal frame
        thumb_container = ctk.CTkFrame(self.gallery_frame, fg_color="transparent")
        thumb_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        for img_path in image_files[:4]:  # Max 4 thumbnails
            try:
                img = Image.open(img_path)
                img.thumbnail((70, 70))
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(70, 70))
                self.thumbnails.append(ctk_img)  # Keep reference
                
                btn = ctk.CTkButton(
                    thumb_container, image=ctk_img, text="",
                    width=75, height=75, fg_color="#2d2d44", hover_color="#4CAF50",
                    command=lambda p=img_path: os.startfile(p)
                )
                btn.pack(side="left", padx=3)
                print(f"[DEBUG] Added thumbnail: {os.path.basename(img_path)}")
            except Exception as e:
                print(f"[DEBUG] Error loading thumbnail: {e}")
    
    def _open_result(self):
        if self.result_folder and os.path.exists(self.result_folder):
            os.startfile(self.result_folder)
    
    def destroy(self):
        self.container.destroy()


class FlowPromptRow:
    """Represents a single prompt row for Google Flow."""
    MODELS = ["Imagen 4", "Nano Banana", "Nano Banana Pro"]
    RATIOS = ["16:9", "9:16"]
    COUNTS = ["1", "2", "3", "4"]
    
    def __init__(self, parent, index, on_delete, on_image_select, on_duplicate=None):
        self.index = index
        self.parent = parent
        self.retry_count = 0
        
        # Main container
        self.container = ctk.CTkFrame(parent, fg_color="transparent")
        self.container.pack(fill="x", pady=2, padx=5)
        
        # Row frame
        self.frame = ctk.CTkFrame(self.container, fg_color="#2d3a4a", corner_radius=8, height=50)
        self.frame.pack(fill="x")
        self.frame.pack_propagate(False)
        
        self.reference_image = None
        self.status = "pending"
        self.result_folder = None
        self.thumbnails = []
        
        # Index label
        self.idx_label = ctk.CTkLabel(self.frame, text=f"{index}", width=30, 
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.idx_label.pack(side="left", padx=3)
        
        # Reference image button
        self.img_btn = ctk.CTkButton(self.frame, text="📷", width=35, height=30,
                                      fg_color="#1e2a3a", hover_color="#FF9800",
                                      command=lambda: on_image_select(self))
        self.img_btn.pack(side="left", padx=2)
        
        # Model dropdown
        self.model_var = ctk.StringVar(value="Imagen 4")
        self.model_dropdown = ctk.CTkOptionMenu(self.frame, values=self.MODELS, 
                                                 variable=self.model_var, width=120, height=30,
                                                 fg_color="#1e2a3a", button_color="#FF5722")
        self.model_dropdown.pack(side="left", padx=2)
        
        # Ratio dropdown
        self.ratio_var = ctk.StringVar(value="16:9")
        self.ratio_dropdown = ctk.CTkOptionMenu(self.frame, values=self.RATIOS,
                                                 variable=self.ratio_var, width=60, height=30,
                                                 fg_color="#1e2a3a", button_color="#03A9F4")
        self.ratio_dropdown.pack(side="left", padx=2)
        
        # Image count dropdown
        self.count_var = ctk.StringVar(value="1")
        self.count_dropdown = ctk.CTkOptionMenu(self.frame, values=self.COUNTS,
                                                 variable=self.count_var, width=45, height=30,
                                                 fg_color="#1e2a3a", button_color="#9C27B0")
        self.count_dropdown.pack(side="left", padx=2)
        
        # Prompt entry
        self.prompt_entry = ctk.CTkEntry(self.frame, placeholder_text="Nhập prompt cho Flow...",
                                          fg_color="#1e2a3a", height=30)
        self.prompt_entry.pack(side="left", fill="x", expand=True, padx=3)
        
        # Status label
        self.status_label = ctk.CTkLabel(self.frame, text="⏳", width=30)
        self.status_label.pack(side="left", padx=2)
        
        # Result button
        self.result_btn = ctk.CTkButton(self.frame, text="📁", width=35, height=30,
                                         fg_color="#1e2a3a", hover_color="#4CAF50",
                                         command=self._open_result, state="disabled")
        self.result_btn.pack(side="left", padx=2)
        
        # Duplicate button
        self.dup_btn = ctk.CTkButton(self.frame, text="📋", width=35, height=30,
                                      fg_color="#03A9F4", hover_color="#0288D1",
                                      command=lambda: on_duplicate(self) if on_duplicate else None)
        self.dup_btn.pack(side="left", padx=2)
        
        # Delete button
        self.del_btn = ctk.CTkButton(self.frame, text="❌", width=35, height=30,
                                      fg_color="#f44336", hover_color="#d32f2f",
                                      command=lambda: on_delete(self))
        self.del_btn.pack(side="left", padx=2)
        
        # Gallery frame
        self.gallery_frame = ctk.CTkFrame(self.container, fg_color="#1e2a3a", corner_radius=8, height=80)
        self.gallery_visible = False
    
    def get_prompt(self):
        return self.prompt_entry.get().strip()
    
    def get_model(self):
        return self.model_var.get()
    
    def get_ratio(self):
        return self.ratio_var.get()
    
    def get_count(self):
        return int(self.count_var.get())
    
    def set_status(self, status):
        self.status = status
        icons = {"pending": "⏳", "running": "🔄", "done": "✅", "error": "❌"}
        self.status_label.configure(text=icons.get(status, "⏳"))
        if status == "done":
            self.result_btn.configure(state="normal")
    
    def set_reference_image(self, path):
        self.reference_image = path
        if path and os.path.exists(path):
            try:
                img = Image.open(path)
                img.thumbnail((30, 30))
                self.ref_img_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(30, 30))
                self.img_btn.configure(image=self.ref_img_ctk, text="", fg_color="#FF9800")
            except Exception:
                self.img_btn.configure(text="🖼️", fg_color="#FF9800", image=None)
        else:
            self.img_btn.configure(text="📷", fg_color="#1e2a3a", image=None)
    
    def _open_result(self):
        if self.result_folder and os.path.exists(self.result_folder):
            os.startfile(self.result_folder)
    
    def destroy(self):
        self.container.destroy()


class TableGUI(ctk.CTk):
    """Table-based GUI for Bing Image Creator and Google Flow."""
    
    def __init__(self):
        super().__init__()
        
        self.title("🎨 AI Image Creator Pro - Bing & Flow")
        self.geometry("1250x850")
        self.minsize(1100, 750)
        
        # Bing rows
        self.rows = []
        # Flow rows
        self.flow_rows = []
        
        self.is_running = False
        self.config = self._load_config()
        self.cookies_list = self._load_cookies_list()  # Cookie rotation
        
        self._create_ui()
        self._bind_shortcuts()
    
    def _bind_shortcuts(self):
        """Bind keyboard shortcuts."""
        self.bind("<Control-n>", lambda e: self._add_row())
        self.bind("<Control-Return>", lambda e: self._start_generation())
        self.bind("<Control-s>", lambda e: self._save_session())
    
    def _load_cookies_list(self):
        """Load multiple cookies from cookies.json for rotation."""
        if os.path.exists("cookies.json"):
            try:
                with open("cookies.json", 'r') as f:
                    data = json.load(f)
                    # Extract cookie values
                    if isinstance(data, list):
                        return [c.get('value', '') for c in data if c.get('name') == '_U']
                    return []
            except:
                return []
        return []
    
    def _load_config(self):
        if os.path.exists("config.yaml"):
            with open("config.yaml", 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _create_ui(self):
        # Main container with columns
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left: Tab area
        left_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # TabView for Bing and Flow (anchor at top-left like browser tabs)
        self.tabview = ctk.CTkTabview(left_frame, fg_color="#1a1a2e", 
                                       segmented_button_fg_color="#16213e",
                                       segmented_button_selected_color="#4CAF50",
                                       segmented_button_selected_hover_color="#388E3C",
                                       anchor="nw")
        self.tabview.pack(fill="both", expand=True)
        
        # Create tabs
        self.bing_tab = self.tabview.add("🎨 Bing Image Creator")
        self.flow_tab = self.tabview.add("🌊 Google Flow")
        
        # Right: Settings panel container
        self.settings_container = ctk.CTkFrame(main_frame, fg_color="#1e1e2e", corner_radius=10, width=280)
        self.settings_container.pack(side="right", fill="y")
        self.settings_container.pack_propagate(False)
        
        # Create content for each tab
        self._create_bing_table_area(self.bing_tab)
        self._create_flow_table_area(self.flow_tab)
        
        # Create settings frames for both tabs
        self._create_bing_settings(self.settings_container)
        self._create_flow_settings(self.settings_container)
        
        # Initial state: show Bing settings
        self._show_bing_settings()
        
        # Bind tab change callback
        self.tabview.configure(command=self._on_tab_changed)
    
    def _on_tab_changed(self):
        """Handle tab change to update settings panel."""
        current_tab = self.tabview.get()
        if "Flow" in current_tab:
            self._show_flow_settings()
        else:
            self._show_bing_settings()
    
    def _show_bing_settings(self):
        """Show Bing settings panel."""
        self.flow_settings_frame.pack_forget()
        self.bing_settings_frame.pack(fill="both", expand=True)
    
    def _show_flow_settings(self):
        """Show Flow settings panel."""
        self.bing_settings_frame.pack_forget()
        self.flow_settings_frame.pack(fill="both", expand=True)
    
    def _create_bing_table_area(self, parent):
        # Header
        header_frame = ctk.CTkFrame(parent, fg_color="#1e1e2e", corner_radius=10)
        header_frame.pack(fill="x", pady=(0, 10))
        
        header_inner = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_inner.pack(fill="x", padx=10, pady=8)
        
        ctk.CTkLabel(header_inner, text="📋 Danh sách Prompt", 
                     font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
        
        # Add row button
        ctk.CTkButton(header_inner, text="➕ Thêm", width=80,
                      fg_color="#4CAF50", hover_color="#388E3C",
                      command=self._add_row).pack(side="right", padx=3)
        
        # Add 5 rows button
        ctk.CTkButton(header_inner, text="➕5", width=40,
                      fg_color="#2196F3", hover_color="#1976D2",
                      command=lambda: [self._add_row() for _ in range(5)]).pack(side="right", padx=3)
        
        # Import txt button
        ctk.CTkButton(header_inner, text="📄 Import", width=80,
                      fg_color="#FF9800", hover_color="#F57C00",
                      command=self._import_txt).pack(side="right", padx=3)
        
        # Clear all
        ctk.CTkButton(header_inner, text="🗑️", width=40,
                      fg_color="#f44336", hover_color="#d32f2f",
                      command=self._clear_all).pack(side="right", padx=3)
        
        # Table header row
        table_header = ctk.CTkFrame(parent, fg_color="#16213e", corner_radius=5, height=35)
        table_header.pack(fill="x", pady=(0, 5))
        table_header.pack_propagate(False)
        
        # Updated headers with Model, Ratio, and Style
        headers = [("STT", 30), ("Ảnh", 35), ("Model", 90), ("Tỉ lệ", 60), ("Style", 80), ("Prompt", 0), ("TT", 30), ("KQ", 35), ("📋", 35), ("Xóa", 35)]
        for text, width in headers:
            if width == 0:
                lbl = ctk.CTkLabel(table_header, text=text, font=ctk.CTkFont(size=10, weight="bold"))
                lbl.pack(side="left", fill="x", expand=True, padx=3)
            else:
                lbl = ctk.CTkLabel(table_header, text=text, width=width,
                                   font=ctk.CTkFont(size=10, weight="bold"))
                lbl.pack(side="left", padx=3)
        
        # Scrollable table
        self.table_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.table_scroll.pack(fill="both", expand=True)
        
        # Action buttons
        action_frame = ctk.CTkFrame(parent, fg_color="transparent")
        action_frame.pack(fill="x", pady=(10, 0))
        
        self.start_btn = ctk.CTkButton(
            action_frame, text="🚀 BẮT ĐẦU TẠO ẢNH", height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#4CAF50", hover_color="#388E3C",
            command=self._start_generation
        )
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkButton(
            action_frame, text="📁 Output", height=45, width=100,
            fg_color="#2196F3", hover_color="#1976D2",
            command=lambda: os.startfile("output") if os.path.exists("output") else None
        ).pack(side="left")
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(parent, height=8, fg_color="#1e1e2e",
                                                progress_color="#4CAF50")
        self.progress_bar.pack(fill="x", pady=(10, 0))
        self.progress_bar.set(0)
        
        # Log area
        log_frame = ctk.CTkFrame(parent, fg_color="#1e1e2e", corner_radius=10, height=150)
        log_frame.pack(fill="x", pady=(10, 0))
        log_frame.pack_propagate(False)
        
        ctk.CTkLabel(log_frame, text="📋 Log:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.log_text = ctk.CTkTextbox(log_frame, fg_color="#0d1117", text_color="#00ff00",
                                        font=ctk.CTkFont(family="Consolas", size=10), height=100)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Add initial rows
        for _ in range(3):
            self._add_row()
    
    def _create_flow_table_area(self, parent):
        """Create table area for Google Flow tab."""
        # Header
        header_frame = ctk.CTkFrame(parent, fg_color="#1a2a3a", corner_radius=10)
        header_frame.pack(fill="x", pady=(0, 10))
        
        header_inner = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_inner.pack(fill="x", padx=10, pady=8)
        
        ctk.CTkLabel(header_inner, text="🌊 Google Flow Prompts", 
                     font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
        
        # Buttons
        ctk.CTkButton(header_inner, text="➕ Thêm", width=60,
                      fg_color="#FF5722", hover_color="#E64A19",
                      command=self._add_flow_row).pack(side="right", padx=3)
        
        ctk.CTkButton(header_inner, text="➕5", width=40,
                      fg_color="#03A9F4", hover_color="#0288D1",
                      command=lambda: [self._add_flow_row() for _ in range(5)]).pack(side="right", padx=3)
        
        ctk.CTkButton(header_inner, text="📄 Import", width=80,
                      fg_color="#FF9800", hover_color="#F57C00",
                      command=self._import_flow_txt).pack(side="right", padx=3)
        
        ctk.CTkButton(header_inner, text="🗑️", width=40,
                      fg_color="#f44336", hover_color="#d32f2f",
                      command=self._clear_flow_all).pack(side="right", padx=3)
        
        # Table header
        table_header = ctk.CTkFrame(parent, fg_color="#0d1a2a", corner_radius=5, height=35)
        table_header.pack(fill="x", pady=(0, 5))
        table_header.pack_propagate(False)
        
        headers = [("STT", 30), ("Ảnh", 35), ("Model", 120), ("Tỉ lệ", 60), ("SL", 45), ("Prompt", 0), ("TT", 30), ("KQ", 35), ("📋", 35), ("Xóa", 35)]
        for text, width in headers:
            if width == 0:
                lbl = ctk.CTkLabel(table_header, text=text, font=ctk.CTkFont(size=10, weight="bold"))
                lbl.pack(side="left", fill="x", expand=True, padx=3)
            else:
                lbl = ctk.CTkLabel(table_header, text=text, width=width,
                                   font=ctk.CTkFont(size=10, weight="bold"))
                lbl.pack(side="left", padx=3)
        
        # Scrollable table
        self.flow_table_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.flow_table_scroll.pack(fill="both", expand=True)
        
        # Action buttons
        action_frame = ctk.CTkFrame(parent, fg_color="transparent")
        action_frame.pack(fill="x", pady=(10, 0))
        
        self.flow_start_btn = ctk.CTkButton(
            action_frame, text="🌊 TẠO ẢNH VỚI FLOW", height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#FF5722", hover_color="#E64A19",
            command=self._start_flow_generation
        )
        self.flow_start_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkButton(
            action_frame, text="📂 Import Cookie", height=45, width=120,
            fg_color="#607D8B", hover_color="#455A64",
            command=self._import_flow_cookie
        ).pack(side="left")
        
        # Flow progress bar
        self.flow_progress_bar = ctk.CTkProgressBar(parent, height=8, fg_color="#1a2a3a",
                                                progress_color="#FF5722")
        self.flow_progress_bar.pack(fill="x", pady=(10, 0))
        self.flow_progress_bar.set(0)
        
        # Flow Log area
        flow_log_frame = ctk.CTkFrame(parent, fg_color="#1a2a3a", corner_radius=10, height=120)
        flow_log_frame.pack(fill="x", pady=(10, 0))
        flow_log_frame.pack_propagate(False)
        
        ctk.CTkLabel(flow_log_frame, text="📋 Flow Log:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.flow_log_text = ctk.CTkTextbox(flow_log_frame, fg_color="#0d1520", text_color="#FF9800",
                                            font=ctk.CTkFont(family="Consolas", size=10), height=80)
        self.flow_log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Add initial Flow rows
        for _ in range(3):
            self._add_flow_row()
    
    def _create_bing_settings(self, parent):
        """Create Bing-specific settings panel."""
        self.bing_settings_frame = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        
        # Title
        ctk.CTkLabel(self.bing_settings_frame, text="⚙️ Bing Cài đặt", 
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=15)
        
        # Cookie Import Section
        ctk.CTkLabel(self.bing_settings_frame, text="🔑 Cookie:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        
        cookie_frame = ctk.CTkFrame(self.bing_settings_frame, fg_color="transparent")
        cookie_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkButton(cookie_frame, text="📂 Import Cookie", width=120,
                      fg_color="#4CAF50", hover_color="#388E3C",
                      command=self._import_cookie).pack(side="left")
        
        ctk.CTkButton(cookie_frame, text="❓", width=30,
                      fg_color="#607D8B", hover_color="#455A64",
                      command=self._show_cookie_help).pack(side="left", padx=5)
        
        self.cookie_status = ctk.CTkLabel(self.bing_settings_frame, text="❌ Chưa có cookie", 
                                          text_color="#f44336", font=ctk.CTkFont(size=10))
        self.cookie_status.pack(anchor="w", padx=15)
        
        # Check if cookie file exists
        if os.path.exists("cookies.json"):
            self.cookie_status.configure(text="✅ cookies.json đã load", text_color="#4CAF50")
        
        # Model selection
        ctk.CTkLabel(self.bing_settings_frame, text="🤖 Mô hình:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.model_var = ctk.StringVar(value="DALL-E 3")
        for model in ["DALL-E 3", "MAI Image 1", "GPT-4o"]:
            ctk.CTkRadioButton(self.bing_settings_frame, text=model, variable=self.model_var, value=model,
                               fg_color="#4CAF50").pack(anchor="w", padx=25, pady=2)
        
        # Aspect ratio
        ctk.CTkLabel(self.bing_settings_frame, text="📐 Tỷ lệ:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 0))
        self.ratio_var = ctk.StringVar(value="1:1 (Vuông)")
        for ratio in ["1:1 (Vuông)", "7:4 (Ngang)", "4:7 (Dọc)"]:
            ctk.CTkRadioButton(self.bing_settings_frame, text=ratio, variable=self.ratio_var, value=ratio,
                               fg_color="#2196F3").pack(anchor="w", padx=25, pady=2)
        
        # Options
        ctk.CTkLabel(self.bing_settings_frame, text="🔧 Tùy chọn:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 5))
        
        self.headless_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.bing_settings_frame, text="Ẩn Browser", variable=self.headless_var,
                        fg_color="#4CAF50").pack(anchor="w", padx=25)
        
        self.multithread_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.bing_settings_frame, text="Đa luồng (5x)", variable=self.multithread_var,
                        fg_color="#2196F3").pack(anchor="w", padx=25, pady=5)
        
        # Default reference image
        ctk.CTkLabel(self.bing_settings_frame, text="🖼️ Ảnh mặc định:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 5))
        
        self.default_image_path = ctk.StringVar(value="")
        
        img_frame = ctk.CTkFrame(self.bing_settings_frame, fg_color="transparent")
        img_frame.pack(fill="x", padx=15)
        
        ctk.CTkButton(img_frame, text="📂 Chọn", width=60,
                      fg_color="#9C27B0", hover_color="#7B1FA2",
                      command=self._select_default_image).pack(side="left")
        
        ctk.CTkButton(img_frame, text="❌", width=40,
                      fg_color="#f44336", hover_color="#d32f2f",
                      command=lambda: self.default_image_path.set("")).pack(side="left", padx=5)
        
        self.default_img_label = ctk.CTkLabel(self.bing_settings_frame, text="Không có", text_color="#888888",
                                               font=ctk.CTkFont(size=10))
        self.default_img_label.pack(anchor="w", padx=15)
        
        # Sync settings to all rows button
        ctk.CTkButton(self.bing_settings_frame, text="🔄 Đồng bộ tất cả", width=150, height=35,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color="#9C27B0", hover_color="#7B1FA2",
                      command=self._sync_settings_to_all).pack(pady=(20, 10))
        
        # Save button
        ctk.CTkButton(self.bing_settings_frame, text="💾 Lưu Cookie", width=120,
                      fg_color="#FF9800", hover_color="#F57C00",
                      command=self._save_config).pack(pady=10)
        
        # Save/Load Session buttons
        session_frame = ctk.CTkFrame(self.bing_settings_frame, fg_color="transparent")
        session_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkButton(session_frame, text="📥 Lưu Session", width=90,
                      fg_color="#607D8B", hover_color="#455A64",
                      command=self._save_session).pack(side="left", padx=2)
        
        ctk.CTkButton(session_frame, text="📤 Load", width=70,
                      fg_color="#607D8B", hover_color="#455A64",
                      command=self._load_session).pack(side="left", padx=2)
        
        # History button
        ctk.CTkButton(self.bing_settings_frame, text="📜 Lịch sử Prompt", width=150,
                      fg_color="#795548", hover_color="#5D4037",
                      command=self._show_history).pack(pady=10)
    
    def _create_flow_settings(self, parent):
        """Create Flow-specific settings panel."""
        self.flow_settings_frame = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        
        # Title
        ctk.CTkLabel(self.flow_settings_frame, text="🌊 Flow Cài đặt", 
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=15)
        
        # Flow Cookie Import Section
        ctk.CTkLabel(self.flow_settings_frame, text="🔑 Flow Cookie:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        
        flow_cookie_frame = ctk.CTkFrame(self.flow_settings_frame, fg_color="transparent")
        flow_cookie_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkButton(flow_cookie_frame, text="📂 Import Cookie", width=120,
                      fg_color="#FF5722", hover_color="#E64A19",
                      command=self._import_flow_cookie).pack(side="left")
        
        self.flow_cookie_status = ctk.CTkLabel(self.flow_settings_frame, text="❌ Chưa có cookie", 
                                          text_color="#f44336", font=ctk.CTkFont(size=10))
        self.flow_cookie_status.pack(anchor="w", padx=15)
        
        # Check if Flow cookie file exists
        if os.path.exists("flow_cookies.json"):
            self.flow_cookie_status.configure(text="✅ flow_cookies.json đã load", text_color="#4CAF50")
        
        # Flow Model selection
        ctk.CTkLabel(self.flow_settings_frame, text="🤖 Flow Model:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 0))
        self.flow_model_var = ctk.StringVar(value="Imagen 4")
        for model in ["Imagen 4", "Nano Banana", "Nano Banana Pro"]:
            ctk.CTkRadioButton(self.flow_settings_frame, text=model, variable=self.flow_model_var, value=model,
                               fg_color="#FF5722").pack(anchor="w", padx=25, pady=2)
        
        # Flow Aspect ratio
        ctk.CTkLabel(self.flow_settings_frame, text="📐 Tỷ lệ:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 0))
        self.flow_ratio_var = ctk.StringVar(value="16:9 (Ngang)")
        for ratio in ["16:9 (Ngang)", "9:16 (Dọc)"]:
            ctk.CTkRadioButton(self.flow_settings_frame, text=ratio, variable=self.flow_ratio_var, value=ratio,
                               fg_color="#03A9F4").pack(anchor="w", padx=25, pady=2)
        
        # Image count
        ctk.CTkLabel(self.flow_settings_frame, text="🎯 Số ảnh/prompt:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 0))
        self.flow_count_var = ctk.StringVar(value="1")
        count_frame = ctk.CTkFrame(self.flow_settings_frame, fg_color="transparent")
        count_frame.pack(fill="x", padx=15, pady=5)
        for count in ["1", "2", "3", "4"]:
            ctk.CTkRadioButton(count_frame, text=count, variable=self.flow_count_var, value=count,
                               fg_color="#9C27B0", width=50).pack(side="left", padx=5)
        
        # Options
        ctk.CTkLabel(self.flow_settings_frame, text="🔧 Tùy chọn:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(15, 5))
        
        ctk.CTkCheckBox(self.flow_settings_frame, text="Ẩn Browser", variable=self.headless_var,
                        fg_color="#FF5722").pack(anchor="w", padx=25)
        
        # Sync Flow settings to all rows
        ctk.CTkButton(self.flow_settings_frame, text="🔄 Đồng bộ Flow Rows", width=150, height=35,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color="#FF5722", hover_color="#E64A19",
                      command=self._sync_flow_settings_to_all).pack(pady=(20, 10))
    
    def _sync_flow_settings_to_all(self):
        """Sync Flow settings to all Flow rows."""
        if not self.flow_rows:
            messagebox.showwarning("Cảnh báo", "Không có Flow row nào!")
            return
        
        model = self.flow_model_var.get()
        ratio = self.flow_ratio_var.get().split(" ")[0]  # Get "16:9" from "16:9 (Ngang)"
        count = self.flow_count_var.get()
        
        for row in self.flow_rows:
            row.model_var.set(model)
            row.ratio_var.set(ratio)
            row.count_var.set(count)
        
        self._flow_log(f"🔄 Đồng bộ {len(self.flow_rows)} Flow rows: {model} | {ratio} | x{count}")
        messagebox.showinfo("Thành công", f"Đã đồng bộ {len(self.flow_rows)} Flow prompts!")

    
    def _add_row(self, prompt_text="", model="DALL-E 3", ratio="1:1", ref_image=None):
        idx = len(self.rows) + 1
        row = PromptRow(self.table_scroll, idx, self._delete_row, self._select_row_image, 
                        on_duplicate=self._duplicate_row, default_model=model, default_ratio=ratio)
        self.rows.append(row)
        
        if prompt_text:
            row.prompt_entry.insert(0, prompt_text)
        if ref_image:
            row.set_reference_image(ref_image)
        
        self._update_indices()
        return row
    
    def _duplicate_row(self, row):
        """Duplicate a prompt row with same settings."""
        prompt = row.get_prompt()
        model = row.model_var.get()
        ratio = row.ratio_var.get()
        ref_image = row.reference_image
        
        new_row = self._add_row(prompt_text=prompt, model=model, ratio=ratio, ref_image=ref_image)
        self._log(f"📋 Nhân đôi row {row.index}: {prompt[:30]}...")
    
    def _delete_row(self, row):
        if row in self.rows:
            self.rows.remove(row)
            row.destroy()
            self._update_indices()
    
    def _clear_all(self):
        for row in self.rows[:]:
            row.destroy()
        self.rows.clear()
    
    def _update_indices(self):
        for i, row in enumerate(self.rows, 1):
            row.index = i
            row.idx_label.configure(text=f"{i}")
    
    # ==================== FLOW METHODS ====================
    
    def _add_flow_row(self, prompt_text=""):
        idx = len(self.flow_rows) + 1
        row = FlowPromptRow(self.flow_table_scroll, idx, self._delete_flow_row, 
                            self._select_flow_row_image, on_duplicate=self._duplicate_flow_row)
        self.flow_rows.append(row)
        
        if prompt_text:
            row.prompt_entry.insert(0, prompt_text)
        
        self._update_flow_indices()
        return row
    
    def _delete_flow_row(self, row):
        if row in self.flow_rows:
            self.flow_rows.remove(row)
            row.destroy()
            self._update_flow_indices()
    
    def _clear_flow_all(self):
        for row in self.flow_rows[:]:
            row.destroy()
        self.flow_rows.clear()
    
    def _update_flow_indices(self):
        for i, row in enumerate(self.flow_rows, 1):
            row.index = i
            row.idx_label.configure(text=f"{i}")
    
    def _duplicate_flow_row(self, row):
        prompt = row.get_prompt()
        new_row = self._add_flow_row(prompt_text=prompt)
        new_row.model_var.set(row.model_var.get())
        new_row.ratio_var.set(row.ratio_var.get())
        new_row.count_var.set(row.count_var.get())
        if row.reference_image:
            new_row.set_reference_image(row.reference_image)
        self._flow_log(f"📋 Nhân đôi Flow row {row.index}: {prompt[:30]}...")
    
    def _select_flow_row_image(self, row):
        ref_folder = os.path.join(os.path.dirname(__file__) or ".", "reference_images")
        os.makedirs(ref_folder, exist_ok=True)
        
        file_path = filedialog.askopenfilename(
            initialdir=ref_folder,
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp"), ("All files", "*.*")],
            title="Chọn ảnh tham chiếu cho Flow"
        )
        if file_path:
            row.set_reference_image(file_path)
            self._flow_log(f"📷 Flow Row {row.index}: {os.path.basename(file_path)}")
    
    def _import_flow_txt(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            prompts = [line.strip() for line in lines if line.strip()]
            
            if not prompts:
                messagebox.showwarning("Cảnh báo", "File không có prompt!")
                return
            
            self._clear_flow_all()
            
            for prompt_text in prompts:
                self._add_flow_row(prompt_text=prompt_text)
            
            self._flow_log(f"📄 Imported {len(prompts)} Flow prompts from {os.path.basename(file_path)}")
            messagebox.showinfo("Thành công", f"Đã import {len(prompts)} prompts cho Flow!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")
    
    def _import_flow_cookie(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Import Flow Cookie File"
        )
        if not file_path:
            return
        
        try:
            import shutil
            shutil.copy(file_path, "flow_cookies.json")
            self._flow_log(f"🔑 Imported Flow cookies from {os.path.basename(file_path)}")
            messagebox.showinfo("Thành công", "Đã import cookie cho Flow!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể import cookie: {e}")
    
    def _start_flow_generation(self):
        if self.is_running:
            self.is_running = False
            self.flow_start_btn.configure(text="🌊 TẠO ẢNH VỚI FLOW", fg_color="#FF5722")
            return
        
        if not os.path.exists("flow_cookies.json"):
            messagebox.showerror("Lỗi", "Vui lòng Import Cookie cho Flow trước!")
            return
        
        valid_rows = [r for r in self.flow_rows if r.get_prompt()]
        if not valid_rows:
            messagebox.showerror("Lỗi", "Vui lòng nhập ít nhất 1 prompt!")
            return
        
        self.is_running = True
        self.flow_start_btn.configure(text="⏹️ DỪNG", fg_color="#f44336")
        self.flow_progress_bar.set(0)
        
        threading.Thread(target=self._flow_worker, args=(valid_rows,), daemon=True).start()
    
    def _flow_worker(self, rows):
        """Flow worker using FlowImageCreator with browser automation."""
        headless = self.headless_var.get()
        
        current_date = date.today().strftime("%Y-%m-%d")
        save_folder = os.path.join("output", "flow", current_date)
        os.makedirs(save_folder, exist_ok=True)
        
        self._flow_log(f"🌊 Flow - Thư mục: {save_folder}")
        
        for i, row in enumerate(rows, 1):
            if not self.is_running:
                break
            
            prompt = row.get_prompt()
            model = row.get_model()
            ratio = row.get_ratio()
            count = row.get_count()
            ref_image = row.reference_image
            
            self.after(0, lambda r=row: r.set_status("running"))
            self._flow_log(f"[{i}/{len(rows)}] Flow | {model} | x{count} | {prompt[:30]}...")
            self.after(0, lambda p=i/len(rows): self.flow_progress_bar.set(p))
            
            try:
                creator = FlowImageCreator(
                    prompts=prompt,
                    cookies_file="flow_cookies.json",
                    save_folder=save_folder,
                    headless=headless,
                    model=model,
                    aspect_ratio=ratio,
                    image_count=count,
                    reference_image=ref_image
                )
                creator.run()
                
                row.result_folder = creator.last_output_folder
                self.after(0, lambda r=row: r.set_status("done"))
                self._flow_log(f"✅ Flow xong: {prompt[:30]}...")
                
            except Exception as e:
                self.after(0, lambda r=row: r.set_status("error"))
                self._flow_log(f"❌ Flow lỗi: {str(e)[:50]}")
        
        self.is_running = False
        self.after(0, lambda: self.flow_start_btn.configure(text="🌊 TẠO ẢNH VỚI FLOW", fg_color="#FF5722"))
        self.after(0, lambda: self.flow_progress_bar.set(1.0))
        self._flow_log("🏁 Flow hoàn thành!")
        
        self._play_completion_sound()
        self.after(500, lambda: os.startfile(save_folder) if os.path.exists(save_folder) else None)
    
    def _flow_log(self, message):
        """Log message to Flow log area."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {message}\n"
        self.after(0, lambda: self._append_flow_log(log_msg))
    
    def _append_flow_log(self, msg):
        self.flow_log_text.insert("end", msg)
        self.flow_log_text.see("end")
    
    # ==================== END FLOW METHODS ====================

    
    def _sync_settings_to_all(self):
        """Sync global model/ratio settings to all rows."""
        if not self.rows:
            messagebox.showinfo("Thông báo", "Không có prompt nào để đồng bộ!")
            return
        
        # Get global settings
        model = self.model_var.get()
        ratio_full = self.ratio_var.get()
        # Map full ratio to short format
        ratio_map = {"1:1 (Vuông)": "1:1", "7:4 (Ngang)": "7:4", "4:7 (Dọc)": "4:7"}
        ratio = ratio_map.get(ratio_full, "1:1")
        
        # Apply to all rows
        for row in self.rows:
            row.model_var.set(model)
            row.ratio_var.set(ratio)
        
        self._log(f"🔄 Đồng bộ {len(self.rows)} rows: {model} | {ratio}")
        messagebox.showinfo("Thành công", f"Đã đồng bộ {len(self.rows)} prompts!\n\nModel: {model}\nRatio: {ratio}")
    
    def _select_row_image(self, row):
        # Create reference_images folder if not exists
        ref_folder = os.path.join(os.path.dirname(__file__) or ".", "reference_images")
        os.makedirs(ref_folder, exist_ok=True)
        
        file_path = filedialog.askopenfilename(
            initialdir=ref_folder,
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp"), ("All files", "*.*")],
            title="Chọn ảnh tham chiếu"
        )
        if file_path:
            row.set_reference_image(file_path)
            self._log(f"📷 Row {row.index}: {os.path.basename(file_path)}")
    
    def _import_txt(self):
        """Import prompts from a txt file, one per line."""
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Filter empty lines
            prompts = [line.strip() for line in lines if line.strip()]
            
            if not prompts:
                messagebox.showwarning("Cảnh báo", "File không có prompt!")
                return
            
            # Clear existing rows and add new ones
            self._clear_all()
            
            for prompt_text in prompts:
                self._add_row(prompt_text=prompt_text)
            
            self._log(f"📄 Imported {len(prompts)} prompts from {os.path.basename(file_path)}")
            messagebox.showinfo("Thành công", f"Đã import {len(prompts)} prompts!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")
    
    def _import_cookie(self):
        """Import cookie from JSON file exported from browser extension."""
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Import Cookie File"
        )
        if not file_path:
            return
        
        try:
            # Copy file to cookies.json in program directory
            import shutil
            shutil.copy(file_path, "cookies.json")
            
            # Reload cookies list
            self.cookies_list = self._load_cookies_list()
            
            self.cookie_status.configure(text="✅ cookies.json đã load", text_color="#4CAF50")
            self._log(f"🔑 Imported cookies from {os.path.basename(file_path)}")
            messagebox.showinfo("Thành công", "Đã import cookie!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể import cookie: {e}")
    
    def _show_cookie_help(self):
        """Show instructions for exporting cookies."""
        help_text = """📝 HƯỚNG DẪN EXPORT COOKIE:

1️⃣ Cài extension "Cookie-Editor" trên Chrome/Edge

2️⃣ Truy cập https://www.bing.com/images/create và đăng nhập Microsoft

3️⃣ Click icon Cookie-Editor → Export → JSON

4️⃣ Lưu file JSON

5️⃣ Click "📂 Import Cookie" và chọn file vừa lưu

⚠️ LƯU Ý:
- Cookie có thể hết hạn sau vài ngày
- Cần đăng nhập lại nếu gặp lỗi"""
        
        messagebox.showinfo("Hướng dẫn Import Cookie", help_text)
    
    def _select_default_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp"), ("All files", "*.*")]
        )
        if file_path:
            self.default_image_path.set(file_path)
            self.default_img_label.configure(text=os.path.basename(file_path)[:20], text_color="#4CAF50")
    
    def _select_reference_from_folder(self, row):
        """Open a folder picker for reference images."""
        # Create folder if not exists
        ref_folder = os.path.join(os.path.dirname(__file__), "reference_images")
        os.makedirs(ref_folder, exist_ok=True)
        
        # Open file dialog starting from reference_images folder
        file_path = filedialog.askopenfilename(
            initialdir=ref_folder,
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp"), ("All files", "*.*")],
            title="Chọn ảnh tham chiếu"
        )
        if file_path:
            row.set_reference_image(file_path)
            self._log(f"📷 Row {row.index}: {os.path.basename(file_path)}")
    
    def _save_config(self):
        config = {
            'output_folder': 'output',
            'headless': self.headless_var.get()
        }
        with open("config.yaml", 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False)
        messagebox.showinfo("Thành công", "Đã lưu cấu hình!")
    
    def _save_session(self):
        """Save current prompts to a session file."""
        if not self.rows:
            messagebox.showwarning("Cảnh báo", "Không có prompt để lưu!")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile="session.json"
        )
        if not file_path:
            return
        
        session_data = []
        for row in self.rows:
            session_data.append({
                "prompt": row.get_prompt(),
                "model": row.model_var.get(),
                "ratio": row.ratio_var.get(),
                "reference_image": row.reference_image
            })
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
        
        self._log(f"💾 Saved session: {len(session_data)} prompts")
        messagebox.showinfo("Thành công", f"Đã lưu {len(session_data)} prompts!")
    
    def _load_session(self):
        """Load prompts from a session file."""
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
            
            self._clear_all()
            
            for item in session_data:
                self._add_row(
                    prompt_text=item.get("prompt", ""),
                    model=item.get("model", "DALL-E 3"),
                    ratio=item.get("ratio", "1:1"),
                    ref_image=item.get("reference_image")
                )
            
            self._log(f"📂 Loaded session: {len(session_data)} prompts")
            messagebox.showinfo("Thành công", f"Đã load {len(session_data)} prompts!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể load: {e}")
    
    def _save_to_history(self, prompt, model, style, success):
        """Auto-save prompt to history after generation."""
        history_file = "prompt_history.json"
        from datetime import datetime
        
        # Load existing history
        history = []
        if os.path.exists(history_file):
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except:
                history = []
        
        # Add new entry
        history.insert(0, {
            "prompt": prompt,
            "model": model,
            "style": style,
            "success": success,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        
        # Keep only last 100 entries
        history = history[:100]
        
        # Save
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    
    def _show_history(self):
        """Show prompt history dialog."""
        history_file = "prompt_history.json"
        
        if not os.path.exists(history_file):
            messagebox.showinfo("Lịch sử", "Chưa có lịch sử prompt nào!")
            return
        
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        except:
            messagebox.showerror("Lỗi", "Không thể đọc file lịch sử!")
            return
        
        if not history:
            messagebox.showinfo("Lịch sử", "Chưa có lịch sử prompt nào!")
            return
        
        # Create history dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("📜 Lịch sử Prompt")
        dialog.geometry("600x400")
        dialog.transient(self)
        dialog.grab_set()
        
        # History list
        list_frame = ctk.CTkScrollableFrame(dialog, fg_color="#1e1e2e")
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        for i, item in enumerate(history[:50]):  # Show last 50
            status = "✅" if item.get("success", True) else "❌"
            prompt_text = item.get("prompt", "")[:50]
            model = item.get("model", "")
            timestamp = item.get("timestamp", "")
            
            row_frame = ctk.CTkFrame(list_frame, fg_color="#2d2d44", corner_radius=5)
            row_frame.pack(fill="x", pady=2)
            
            ctk.CTkLabel(row_frame, text=f"{status} {timestamp}", width=120,
                        font=ctk.CTkFont(size=10)).pack(side="left", padx=5)
            
            ctk.CTkLabel(row_frame, text=f"{model}", width=80,
                        font=ctk.CTkFont(size=10), text_color="#4CAF50").pack(side="left", padx=5)
            
            ctk.CTkLabel(row_frame, text=prompt_text, 
                        font=ctk.CTkFont(size=10)).pack(side="left", fill="x", expand=True, padx=5)
            
            # Reuse button
            ctk.CTkButton(row_frame, text="📋", width=30, height=25,
                         fg_color="#2196F3", hover_color="#1976D2",
                         command=lambda p=item.get("prompt", ""): self._reuse_prompt(p, dialog)).pack(side="right", padx=5, pady=3)
    
    def _reuse_prompt(self, prompt, dialog):
        """Add prompt from history to a new row."""
        self._add_row(prompt_text=prompt)
        self._log(f"📋 Reused from history: {prompt[:30]}...")
        dialog.destroy()
    
    def _log(self, message):
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
    
    def _start_generation(self):
        if self.is_running:
            self.is_running = False
            self.start_btn.configure(text="🚀 BẮT ĐẦU TẠO ẢNH", fg_color="#4CAF50")
            return
        
        # Check if cookies file exists
        if not os.path.exists("cookies.json"):
            messagebox.showerror("Lỗi", "Vui lòng Import Cookie trước!")
            return
        
        # Get valid rows
        valid_rows = [r for r in self.rows if r.get_prompt()]
        if not valid_rows:
            messagebox.showerror("Lỗi", "Vui lòng nhập ít nhất 1 prompt!")
            return
        
        self.is_running = True
        self.start_btn.configure(text="⏹️ DỪNG", fg_color="#f44336")
        self.progress_bar.set(0)
        
        # Start worker thread (cookie=None since we use cookies_file)
        if self.multithread_var.get():
            threading.Thread(target=self._worker_multithreaded, args=(valid_rows, None), daemon=True).start()
        else:
            threading.Thread(target=self._worker, args=(valid_rows, None), daemon=True).start()
    
    def _worker(self, rows, cookie):
        """Single-threaded worker."""
        headless = self.headless_var.get()
        default_img = self.default_image_path.get() or None
        
        current_date = date.today().strftime("%Y-%m-%d")
        save_folder = os.path.join("output", current_date)
        os.makedirs(save_folder, exist_ok=True)
        
        cookies_file = "cookies.json" if os.path.exists("cookies.json") else None
        
        self._log(f"📁 Thư mục: {save_folder}")
        
        for i, row in enumerate(rows, 1):
            if not self.is_running:
                break
            
            prompt = row.get_full_prompt()  # Includes style suffix
            model = row.get_model()  # Per-row model
            ratio = row.get_ratio()  # Per-row ratio
            ref_image = row.reference_image or default_img
            
            self.after(0, lambda r=row: r.set_status("running"))
            self._log(f"[{i}/{len(rows)}] {model} | {prompt[:30]}...")
            self.after(0, lambda p=i/len(rows): self.progress_bar.set(p))
            
            try:
                creator = BingImageCreator(
                    prompts=prompt,
                    cookie_value=cookie,
                    cookies_file=cookies_file,
                    save_folder=save_folder,
                    headless=headless,
                    model=model,
                    aspect_ratio=ratio,
                    reference_image=ref_image
                )
                creator.run()
                
                # Use actual output folder from creator
                row.result_folder = creator.last_output_folder
                
                self.after(0, lambda r=row: r.set_status("done"))
                self._log(f"✅ Xong: {prompt[:30]}...")
                
                # Save to history
                self._save_to_history(row.get_prompt(), model, row.get_style(), True)
                
            except Exception as e:
                self.after(0, lambda r=row: r.set_status("error"))
                self._save_to_history(row.get_prompt(), model, row.get_style(), False)
                self._log(f"❌ Lỗi: {str(e)[:40]}")
        
        self.is_running = False
        self.after(0, lambda: self.start_btn.configure(text="🚀 BẮT ĐẦU TẠO ẢNH", fg_color="#4CAF50"))
        self.after(0, lambda: self.progress_bar.set(1.0))
        self._log("🏁 Hoàn thành!")
        
        # Play completion sound
        self._play_completion_sound()
        
        # Open output folder
        self.after(500, lambda: os.startfile(save_folder) if os.path.exists(save_folder) else None)
    
    def _worker_multithreaded(self, rows, cookie, max_workers=5):
        """Multi-threaded worker."""
        headless = self.headless_var.get()
        default_img = self.default_image_path.get() or None
        
        current_date = date.today().strftime("%Y-%m-%d")
        save_folder = os.path.join("output", current_date)
        os.makedirs(save_folder, exist_ok=True)
        
        cookies_file = "cookies.json" if os.path.exists("cookies.json") else None
        
        self._log(f"📁 Thư mục: {save_folder}")
        self._log(f"🚀 Đa luồng: {max_workers} prompts cùng lúc")
        
        def process_row(row):
            prompt = row.get_full_prompt()  # Includes style suffix
            model = row.get_model()  # Per-row model
            ratio = row.get_ratio()  # Per-row ratio
            ref_image = row.reference_image or default_img
            
            self.after(0, lambda r=row: r.set_status("running"))
            
            try:
                creator = BingImageCreator(
                    prompts=prompt,
                    cookie_value=cookie,
                    cookies_file=cookies_file,
                    save_folder=save_folder,
                    headless=headless,
                    model=model,
                    aspect_ratio=ratio,
                    reference_image=ref_image
                )
                creator.run()
                
                # Use actual output folder from creator
                row.result_folder = creator.last_output_folder
                
                # Update status and load thumbnails
                def update_row(r):
                    r.set_status("done")
                self.after(0, lambda r=row: update_row(r))
                
                return (row, True, None)
            except Exception as e:
                self.after(0, lambda r=row: r.set_status("error"))
                return (row, False, str(e))
        
        completed = 0
        total = len(rows)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(process_row, row): row for row in rows}
            
            for future in as_completed(futures):
                if not self.is_running:
                    break
                
                row, success, error = future.result()
                completed += 1
                
                self.after(0, lambda p=completed/total: self.progress_bar.set(p))
                
                if success:
                    self._log(f"✅ [{completed}/{total}] {row.get_prompt()[:30]}...")
                else:
                    self._log(f"❌ [{completed}/{total}] Lỗi: {error[:30]}...")
        
        self.is_running = False
        self.after(0, lambda: self.start_btn.configure(text="🚀 BẮT ĐẦU TẠO ẢNH", fg_color="#4CAF50"))
        self.after(0, lambda: self.progress_bar.set(1.0))
        self._log("🏁 Hoàn thành!")
        
        # Play completion sound
        self._play_completion_sound()
        
        # Open output folder
        self.after(500, lambda: os.startfile(save_folder) if os.path.exists(save_folder) else None)
    
    def _play_completion_sound(self):
        """Play a sound when generation completes."""
        try:
            winsound.MessageBeep(winsound.MB_OK)
        except:
            pass  # Ignore if sound fails


if __name__ == "__main__":
    app = TableGUI()
    app.mainloop()

import asyncio
import logging
from typing import Dict, Any, Optional, Callable
import tkinter as tk
from tkinter import ttk, font
import threading

logger = logging.getLogger(__name__)

class OmnideskOverlay:
    """UI overlay for Omnidesk AI"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.root = None
        self.is_visible = False
        self.current_status = "ready"
        self.last_command = ""
        self.last_response = ""
        self.ui_thread = None
        self.on_command_submit: Optional[Callable] = None
        
    def start(self):
        """Start the overlay UI in a separate thread"""
        if self.ui_thread and self.ui_thread.is_alive():
            return
        
        self.ui_thread = threading.Thread(target=self._run_ui, daemon=True)
        self.ui_thread.start()
        logger.info("UI overlay started")
    
    def _run_ui(self):
        """Run the Tkinter UI"""
        try:
            self.root = tk.Tk()
            self.root.title("Omnidesk AI")
            
            # Make window always on top and transparent
            self.root.attributes('-topmost', True)
            self.root.attributes('-alpha', 0.9)
            
            # Remove window decorations
            self.root.overrideredirect(True)
            
            # Set window position based on config
            position = self.config.get('ui', {}).get('position', 'top-right')
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            
            window_width = 300
            window_height = 180  # Increased for input field
            
            if position == 'top-right':
                x = screen_width - window_width - 20
                y = 20
            elif position == 'top-left':
                x = 20
                y = 20
            elif position == 'bottom-right':
                x = screen_width - window_width - 20
                y = screen_height - window_height - 40
            elif position == 'bottom-left':
                x = 20
                y = screen_height - window_height - 40
            else:  # center
                x = (screen_width - window_width) // 2
                y = (screen_height - window_height) // 2
            
            self.root.geometry(f'{window_width}x{window_height}+{x}+{y}')
            
            # Configure styles
            style = ttk.Style()
            style.theme_use('clam')
            
            # Configure colors based on theme
            theme = self.config.get('ui', {}).get('theme', 'dark')
            if theme == 'dark':
                bg_color = '#1e1e1e'
                fg_color = '#ffffff'
                accent_color = '#007acc'
            else:
                bg_color = '#ffffff'
                fg_color = '#000000'
                accent_color = '#007acc'
            
            self.root.configure(bg=bg_color)
            
            # Create UI elements
            self._create_widgets(bg_color, fg_color, accent_color)
            
            # Start UI loop
            self.root.mainloop()
            
        except Exception as e:
            logger.error(f"UI error: {e}")
            
    def _on_input_submit(self, event):
        """Handle manual command submission from UI"""
        command = self.input_entry.get()
        if command.strip() and self.on_command_submit:
            # Clear entry
            self.input_entry.delete(0, tk.END)
            # Trigger callback
            asyncio.run_coroutine_threadsafe(
                self.on_command_submit(command),
                asyncio.get_event_loop()
            )
    
    def _create_widgets(self, bg_color: str, fg_color: str, accent_color: str):
        """Create UI widgets"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Status indicator
        self.status_canvas = tk.Canvas(main_frame, width=20, height=20, bg=bg_color, 
                                      highlightthickness=0)
        self.status_canvas.grid(row=0, column=0, padx=(0, 10), pady=0, sticky=tk.W)
        self._draw_status_indicator("ready")
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Ready", font=('Arial', 10, 'bold'),
                                     foreground=fg_color, background=bg_color)
        self.status_label.grid(row=0, column=1, sticky=tk.W)
        
        # Command display
        command_frame = ttk.Frame(main_frame)
        command_frame.grid(row=2, column=0, columnspan=2, pady=(5, 5), sticky=(tk.W, tk.E))
        
        ttk.Label(command_frame, text="Command:", font=('Arial', 9),
                 foreground=fg_color, background=bg_color).grid(row=0, column=0, sticky=tk.W)
        
        self.command_text = tk.Text(command_frame, height=2, width=30, wrap=tk.WORD,
                                   bg=bg_color, fg=fg_color, relief=tk.FLAT,
                                   font=('Arial', 9))
        self.command_text.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        self.command_text.insert('1.0', "Say 'omnidesk' to start...")
        self.command_text.config(state=tk.DISABLED)
        
        # Response display
        response_frame = ttk.Frame(main_frame)
        response_frame.grid(row=3, column=0, columnspan=2, pady=(0, 5), sticky=(tk.W, tk.E))
        
        ttk.Label(response_frame, text="Response:", font=('Arial', 9),
                 foreground=fg_color, background=bg_color).grid(row=0, column=0, sticky=tk.W)
        
        self.response_text = tk.Text(response_frame, height=2, width=30, wrap=tk.WORD,
                                    bg=bg_color, fg=fg_color, relief=tk.FLAT,
                                    font=('Arial', 9))
        self.response_text.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        self.response_text.insert('1.0', "Waiting...")
        self.response_text.config(state=tk.DISABLED)
        
        # Manual Input Field
        input_frame = ttk.Frame(main_frame)
        input_frame.grid(row=4, column=0, columnspan=2, pady=(5, 0), sticky=(tk.W, tk.E))
        
        ttk.Label(input_frame, text="Type command:", font=('Arial', 8),
                 foreground=fg_color, background=bg_color).grid(row=0, column=0, sticky=tk.W)
                 
        self.input_entry = ttk.Entry(input_frame, font=('Arial', 9))
        self.input_entry.grid(row=1, column=0, sticky=(tk.W, tk.E))
        input_frame.columnconfigure(0, weight=1)
        
        # Bind Enter key
        self.input_entry.bind('<Return>', self._on_input_submit)
        
        # Close button
        close_button = ttk.Button(main_frame, text="✕", width=3,
                                 command=self.hide, style="Close.TButton")
        close_button.grid(row=0, column=2, sticky=tk.E)
        
        # Configure style
        style = ttk.Style()
        style.configure("Close.TButton", padding=0, font=('Arial', 8))
    
    def _draw_status_indicator(self, status: str):
        """Draw status indicator circle"""
        self.status_canvas.delete("all")
        
        colors = {
            "ready": "#4CAF50",      # Green
            "listening": "#FFC107",  # Yellow
            "processing": "#2196F3", # Blue
            "speaking": "#9C27B0",   # Purple
            "error": "#F44336"       # Red
        }
        
        color = colors.get(status, "#757575")
        self.status_canvas.create_oval(2, 2, 18, 18, fill=color, outline="")
        
        if status in ["listening", "speaking"]:
            self._animate_pulse()
    
    def _animate_pulse(self):
        """Animate pulsing effect"""
        def pulse():
            if not self.root: return
            for i in range(5, 15, 2):
                if not self.root: break
                self.status_canvas.delete("pulse")
                self.status_canvas.create_oval(10-i, 10-i, 10+i, 10+i, 
                                              outline=self.status_canvas.itemcget(1, "fill"),
                                              width=1, tags="pulse")
                self.root.update()
                self.root.after(50)
        threading.Thread(target=pulse, daemon=True).start()
    
    def update_status(self, status: str, command: str = "", response: str = ""):
        """Update UI status"""
        if not self.root:
            return
        self.root.after(0, self._update_ui, status, command, response)
    
    def _update_ui(self, status: str, command: str, response: str):
        """Update UI elements (called in main thread)"""
        try:
            self.current_status = status
            self.status_label.config(text=status.capitalize())
            self._draw_status_indicator(status)
            
            if command:
                self.last_command = command
                self.command_text.config(state=tk.NORMAL)
                self.command_text.delete('1.0', tk.END)
                self.command_text.insert('1.0', command)
                self.command_text.config(state=tk.DISABLED)
            
            if response:
                self.last_response = response
                self.response_text.config(state=tk.NORMAL)
                self.response_text.delete('1.0', tk.END)
                self.response_text.insert('1.0', response)
                self.response_text.config(state=tk.DISABLED)
            
        except Exception as e:
            logger.error(f"UI update failed: {e}")
    
    def show(self):
        """Show the overlay"""
        if self.root:
            self.root.deiconify()
            self.is_visible = True
    
    def hide(self):
        """Hide the overlay"""
        if self.root:
            self.root.withdraw()
            self.is_visible = False
    
    def toggle(self):
        """Toggle overlay visibility"""
        if self.is_visible:
            self.hide()
        else:
            self.show()
    
    def shutdown(self):
        """Shutdown the overlay"""
        if self.root:
            try:
                self.root.quit()
                self.root.destroy()
            except:
                pass
        logger.info("UI overlay shutdown")
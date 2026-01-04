import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import logging
from typing import Dict, Any
import yaml

logger = logging.getLogger(__name__)

class SettingsPanel:
    """Settings panel for Omnidesk AI"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.root = None
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('omnidesk', {})
        except FileNotFoundError:
            return {}
        except yaml.YAMLError as e:
            logger.error(f"Error loading config: {e}")
            return {}
    
    def _save_config(self):
        """Save configuration to file"""
        try:
            full_config = {'omnidesk': self.config}
            with open(self.config_path, 'w') as f:
                yaml.dump(full_config, f, default_flow_style=False)
            logger.info(f"Configuration saved to {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving config: {e}")
            messagebox.showerror("Error", f"Failed to save configuration: {e}")
            return False
    
    def show(self):
        """Show the settings panel"""
        if self.root and self.root.winfo_exists():
            self.root.deiconify()
            return
        
        self.root = tk.Toplevel()
        self.root.title("Omnidesk AI Settings")
        self.root.geometry("600x500")
        
        # Create notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Voice settings tab
        voice_tab = ttk.Frame(notebook)
        self._create_voice_tab(voice_tab)
        notebook.add(voice_tab, text="Voice")
        
        # LLM settings tab
        llm_tab = ttk.Frame(notebook)
        self._create_llm_tab(llm_tab)
        notebook.add(llm_tab, text="LLM")
        
        # System settings tab
        system_tab = ttk.Frame(notebook)
        self._create_system_tab(system_tab)
        notebook.add(system_tab, text="System")
        
        # Security settings tab
        security_tab = ttk.Frame(notebook)
        self._create_security_tab(security_tab)
        notebook.add(security_tab, text="Security")
        
        # Plugins settings tab
        plugins_tab = ttk.Frame(notebook)
        self._create_plugins_tab(plugins_tab)
        notebook.add(plugins_tab, text="Plugins")
        
        # Buttons frame
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        ttk.Button(button_frame, text="Save", command=self._save_config).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.root.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Defaults", command=self._restore_defaults).pack(side=tk.LEFT, padx=5)
    
    def _create_voice_tab(self, parent):
        """Create voice settings tab"""
        frame = ttk.Frame(parent, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        
        # Wake word
        ttk.Label(frame, text="Wake Word:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wake_word_var = tk.StringVar(value=self.config.get('voice', {}).get('wake_word', 'omnidesk'))
        ttk.Entry(frame, textvariable=self.wake_word_var, width=20).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Language
        ttk.Label(frame, text="Language:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.language_var = tk.StringVar(value=self.config.get('voice', {}).get('language', 'en'))
        language_combo = ttk.Combobox(frame, textvariable=self.language_var, width=20, 
                                     values=['en', 'es', 'fr', 'de', 'zh', 'ja'])
        language_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Energy threshold
        ttk.Label(frame, text="Energy Threshold:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.energy_var = tk.IntVar(value=self.config.get('voice', {}).get('energy_threshold', 300))
        ttk.Scale(frame, from_=100, to=1000, variable=self.energy_var, 
                 orient=tk.HORIZONTAL, length=200).grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.energy_var).grid(row=row, column=2, sticky=tk.W, pady=5)
        row += 1
        
        # STT Engine
        ttk.Label(frame, text="Speech-to-Text Engine:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.stt_engine_var = tk.StringVar(value=self.config.get('voice', {}).get('stt_engine', 'whisper'))
        stt_combo = ttk.Combobox(frame, textvariable=self.stt_engine_var, width=20,
                                values=['whisper', 'vosk', 'google'])
        stt_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # TTS Engine
        ttk.Label(frame, text="Text-to-Speech Engine:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.tts_engine_var = tk.StringVar(value=self.config.get('voice', {}).get('tts_engine', 'pyttsx3'))
        tts_combo = ttk.Combobox(frame, textvariable=self.tts_engine_var, width=20,
                                values=['pyttsx3', 'piper', 'coqui'])
        tts_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
    
    def _create_llm_tab(self, parent):
        """Create LLM settings tab"""
        frame = ttk.Frame(parent, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        
        # Model path
        ttk.Label(frame, text="Model Path:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.model_path_var = tk.StringVar(value=self.config.get('llm', {}).get('model_path', 
                                                    'models/llama/phi-2.Q4_K_M.gguf'))
        
        path_frame = ttk.Frame(frame)
        path_frame.grid(row=row, column=1, columnspan=2, sticky=tk.W+tk.E, pady=5)
        
        ttk.Entry(path_frame, textvariable=self.model_path_var, width=30).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(path_frame, text="Browse", command=self._browse_model_path).pack(side=tk.RIGHT, padx=(5, 0))
        row += 1
        
        # Context size
        ttk.Label(frame, text="Context Size:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.context_size_var = tk.IntVar(value=self.config.get('llm', {}).get('context_size', 2048))
        ttk.Entry(frame, textvariable=self.context_size_var, width=10).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Temperature
        ttk.Label(frame, text="Temperature:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.temperature_var = tk.DoubleVar(value=self.config.get('llm', {}).get('temperature', 0.1))
        ttk.Scale(frame, from_=0.0, to=1.0, variable=self.temperature_var, 
                 orient=tk.HORIZONTAL, length=200).grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.temperature_var).grid(row=row, column=2, sticky=tk.W, pady=5)
        row += 1
        
        # Max tokens
        ttk.Label(frame, text="Max Tokens:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.max_tokens_var = tk.IntVar(value=self.config.get('llm', {}).get('max_tokens', 500))
        ttk.Entry(frame, textvariable=self.max_tokens_var, width=10).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Thread count
        ttk.Label(frame, text="Threads:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.threads_var = tk.IntVar(value=self.config.get('llm', {}).get('n_threads', 4))
        ttk.Scale(frame, from_=1, to=16, variable=self.threads_var, 
                 orient=tk.HORIZONTAL, length=200).grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.threads_var).grid(row=row, column=2, sticky=tk.W, pady=5)
        row += 1
    
    def _create_system_tab(self, parent):
        """Create system settings tab"""
        frame = ttk.Frame(parent, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        
        # Auto update
        self.auto_update_var = tk.BooleanVar(value=self.config.get('system', {}).get('auto_update', False))
        ttk.Checkbutton(frame, text="Enable auto-update", 
                       variable=self.auto_update_var).grid(row=row, column=0, columnspan=2, 
                                                          sticky=tk.W, pady=5)
        row += 1
        
        # Check interval
        ttk.Label(frame, text="Check Interval (seconds):").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.check_interval_var = tk.IntVar(value=self.config.get('system', {}).get('check_interval', 5))
        ttk.Entry(frame, textvariable=self.check_interval_var, width=10).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Log level
        ttk.Label(frame, text="Log Level:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.log_level_var = tk.StringVar(value=self.config.get('system', {}).get('log_level', 'INFO'))
        log_combo = ttk.Combobox(frame, textvariable=self.log_level_var, width=15,
                                values=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'])
        log_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
        
        # Emergency timeout
        ttk.Label(frame, text="Emergency Timeout (seconds):").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.emergency_timeout_var = tk.IntVar(value=self.config.get('system', {}).get('emergency_timeout', 10))
        ttk.Entry(frame, textvariable=self.emergency_timeout_var, width=10).grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1
    
    def _create_security_tab(self, parent):
        """Create security settings tab"""
        frame = ttk.Frame(parent, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        
        # Require confirmation
        self.require_confirmation_var = tk.BooleanVar(
            value=self.config.get('security', {}).get('require_confirmation', True))
        ttk.Checkbutton(frame, text="Require confirmation for dangerous actions",
                       variable=self.require_confirmation_var).grid(row=row, column=0, columnspan=2,
                                                                   sticky=tk.W, pady=5)
        row += 1
        
        # Default permission level
        ttk.Label(frame, text="Default Permission Level:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.permission_level_var = tk.IntVar(value=self.config.get('security', {}).get('default_permission_level', 2))
        level_frame = ttk.Frame(frame)
        level_frame.grid(row=row, column=1, columnspan=2, sticky=tk.W, pady=5)
        
        levels = [("Public (0)", 0), ("Basic (1)", 1), ("User (2)", 2), 
                 ("System (3)", 3), ("Dangerous (4)", 4), ("Root (5)", 5)]
        
        for text, value in levels:
            ttk.Radiobutton(level_frame, text=text, variable=self.permission_level_var, 
                          value=value).pack(side=tk.LEFT, padx=5)
        row += 1
        
        # Audit logging
        self.audit_logging_var = tk.BooleanVar(value=self.config.get('security', {}).get('audit_logging', True))
        ttk.Checkbutton(frame, text="Enable audit logging",
                       variable=self.audit_logging_var).grid(row=row, column=0, columnspan=2,
                                                            sticky=tk.W, pady=5)
        row += 1
        
        # Encrypt storage
        self.encrypt_storage_var = tk.BooleanVar(value=self.config.get('security', {}).get('encrypt_storage', True))
        ttk.Checkbutton(frame, text="Encrypt local storage",
                       variable=self.encrypt_storage_var).grid(row=row, column=0, columnspan=2,
                                                              sticky=tk.W, pady=5)
        row += 1
    
    def _create_plugins_tab(self, parent):
        """Create plugins settings tab"""
        frame = ttk.Frame(parent, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        
        # Auto load plugins
        self.auto_load_var = tk.BooleanVar(value=self.config.get('plugins', {}).get('auto_load', True))
        ttk.Checkbutton(frame, text="Auto-load plugins",
                       variable=self.auto_load_var).grid(row=row, column=0, columnspan=2,
                                                        sticky=tk.W, pady=5)
        row += 1
        
        # Plugin list
        ttk.Label(frame, text="Enabled Plugins:").grid(row=row, column=0, sticky=tk.NW, pady=5)
        row += 1
        
        plugin_frame = ttk.Frame(frame)
        plugin_frame.grid(row=row, column=0, columnspan=2, sticky=tk.W+tk.E, pady=5)
        
        # Create checkboxes for known plugins
        self.plugin_vars = {}
        plugins = self.config.get('plugins', {}).get('enabled', [])
        
        common_plugins = ['file_manager', 'process_manager', 'developer_tools', 
                         'web_browser', 'email_client', 'calendar']
        
        for i, plugin in enumerate(common_plugins):
            var = tk.BooleanVar(value=plugin in plugins)
            self.plugin_vars[plugin] = var
            
            ttk.Checkbutton(plugin_frame, text=plugin.replace('_', ' ').title(),
                          variable=var).grid(row=i//2, column=i%2, sticky=tk.W, padx=10, pady=2)
        row += 1
    
    def _browse_model_path(self):
        """Browse for model file"""
        filename = filedialog.askopenfilename(
            title="Select LLM Model",
            filetypes=[("GGUF files", "*.gguf"), ("All files", "*.*")]
        )
        if filename:
            self.model_path_var.set(filename)
    
    def _restore_defaults(self):
        """Restore default settings"""
        if messagebox.askyesno("Confirm", "Restore default settings? This will overwrite all current settings."):
            default_config = {
                'voice': {
                    'wake_word': 'omnidesk',
                    'language': 'en',
                    'energy_threshold': 300,
                    'stt_engine': 'whisper',
                    'tts_engine': 'pyttsx3'
                },
                'llm': {
                    'model_path': 'models/llama/phi-2.Q4_K_M.gguf',
                    'context_size': 2048,
                    'temperature': 0.1,
                    'max_tokens': 500,
                    'n_threads': 4
                },
                'system': {
                    'auto_update': False,
                    'check_interval': 5,
                    'log_level': 'INFO',
                    'emergency_timeout': 10
                },
                'security': {
                    'require_confirmation': True,
                    'default_permission_level': 2,
                    'audit_logging': True,
                    'encrypt_storage': True
                },
                'plugins': {
                    'enabled': ['file_manager', 'process_manager', 'developer_tools'],
                    'auto_load': True
                }
            }
            
            self.config = default_config
            messagebox.showinfo("Defaults Restored", "Default settings have been restored.")
    
    def _save_config(self):
        """Save current settings to config"""
        # Update config from UI variables
        self.config['voice'] = {
            'wake_word': self.wake_word_var.get(),
            'language': self.language_var.get(),
            'energy_threshold': self.energy_var.get(),
            'stt_engine': self.stt_engine_var.get(),
            'tts_engine': self.tts_engine_var.get()
        }
        
        self.config['llm'] = {
            'model_path': self.model_path_var.get(),
            'context_size': self.context_size_var.get(),
            'temperature': self.temperature_var.get(),
            'max_tokens': self.max_tokens_var.get(),
            'n_threads': self.threads_var.get()
        }
        
        self.config['system'] = {
            'auto_update': self.auto_update_var.get(),
            'check_interval': self.check_interval_var.get(),
            'log_level': self.log_level_var.get(),
            'emergency_timeout': self.emergency_timeout_var.get()
        }
        
        self.config['security'] = {
            'require_confirmation': self.require_confirmation_var.get(),
            'default_permission_level': self.permission_level_var.get(),
            'audit_logging': self.audit_logging_var.get(),
            'encrypt_storage': self.encrypt_storage_var.get()
        }
        
        # Get enabled plugins from checkboxes
        enabled_plugins = []
        for plugin, var in self.plugin_vars.items():
            if var.get():
                enabled_plugins.append(plugin)
        
        self.config['plugins'] = {
            'enabled': enabled_plugins,
            'auto_load': self.auto_load_var.get()
        }
        
        if self._save_config():
            messagebox.showinfo("Success", "Settings saved successfully.")
            self.root.destroy()
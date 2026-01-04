# 🎤 Omnidesk AI - Voice Assistant

**Your Ambient Intelligence Layer**

A powerful, privacy-first AI voice assistant with local LLM processing, full system access, and cross-application workflows.

---

## ✨ Features

- **Local Voice Recognition** - Whisper-based STT with Google fallback
- **LLM-Powered Reasoning** - Local Phi-2/Llama or OpenAI GPT
- **Full System Access** - File operations, process management, screenshots
- **Cross-Application Workflows** - Multi-step task automation
- **Privacy-First Design** - All processing happens locally
- **Plugin Architecture** - Extensible with custom plugins

---

## 🚀 Quick Start

### 1. Install Dependencies

```powershell
# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 2. Configure Environment

```powershell
# Copy environment template
copy .env.example .env

# Edit .env to add your API keys (optional)
notepad .env
```

### 3. Run the Assistant

```powershell
python main.py
```

---

## 📁 Project Structure

```
voice_assistant/
├── main.py                 # Entry point
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables
│
├── core/                   # Core system modules
│   ├── omnidesk.py         # Main orchestrator
│   ├── voice_engine/       # Audio capture & processing
│   ├── llm_engine/         # LLM integration
│   ├── command_processor/  # Intent parsing & execution
│   ├── context_manager/    # System state & memory
│   └── security/           # Permissions & audit logging
│
├── plugins/                # Extensible plugins
│   ├── file_manager/       # File operations
│   ├── process_manager/    # Process control
│   └── developer_tools/    # Developer utilities
│
├── platforms/              # OS-specific implementations
│   ├── windows/
│   ├── macos/
│   └── linux/
│
├── ui/                     # User interface components
│   ├── overlay.py          # Status overlay
│   └── settings_panel.py   # Settings GUI
│
├── workflows/              # Predefined workflows
├── tests/                  # Test suite
└── models/                 # LLM model files (download separately)
```

---

## 🔧 Configuration

### LLM Options

**Option 1: OpenAI API (Easiest)**
```env
OPENAI_API_KEY=sk-your-api-key-here
```

**Option 2: Local LLM (Privacy-First)**
1. Download a GGUF model (e.g., Phi-2)
2. Place it in `models/llama/phi-2.Q4_K_M.gguf`

**Option 3: Mock Mode (Testing)**
- No API key or model needed
- Uses intelligent pattern matching

### Voice Configuration

Edit `config.yaml`:
```yaml
omnidesk:
  voice:
    wake_word: "omnidesk"      # Wake word to activate
    stt_engine: "whisper"      # whisper or google
    tts_engine: "pyttsx3"      # Text-to-speech engine
    energy_threshold: 300      # Mic sensitivity
```

---

## 🎤 Voice Commands (Examples)

| Say This | What Happens |
|----------|--------------|
| "Omnidesk, what time is it?" | Gets current time |
| "Omnidesk, take a screenshot" | Captures screen |
| "Omnidesk, open notepad" | Launches application |
| "Omnidesk, show running processes" | Lists top processes |
| "Omnidesk, search for PDF files" | Finds PDF files |

---

## 🔌 Plugins

### Available Plugins

| Plugin | Actions | Description |
|--------|---------|-------------|
| **file_manager** | 9 actions | File read/write/search/copy/move |
| **process_manager** | 7 actions | List/kill/monitor processes |
| **developer_tools** | 8 actions | Shell commands, Python execution |

### Creating a Custom Plugin

```python
# plugins/my_plugin/__init__.py
from ..base_plugin import Plugin

class MyPlugin(Plugin):
    def __init__(self):
        super().__init__("my_plugin", "1.0.0")
        self.register_action("my_action", self.my_action)
    
    async def initialize(self, config):
        return True
    
    async def my_action(self, params):
        return {"success": True, "result": "Hello!"}
```

---

## 🔐 Security

- **Permission Levels**: 6 levels (PUBLIC → ROOT)
- **Action Confirmation**: High-risk actions require approval
- **Audit Logging**: All commands are logged
- **Emergency Lockdown**: Quick shutdown with data clearing

---

## 🧪 Testing

```powershell
# Run tests
python main.py --test

# Run with debug logging
python main.py --debug

# Run headless (no UI)
python main.py --headless
```

---

## 📋 Command Line Options

```
python main.py [OPTIONS]

Options:
  -c, --config PATH   Config file path (default: config.yaml)
  -d, --debug         Enable debug logging
  -t, --test          Run tests
  -s, --settings      Open settings panel
  --headless          Run without UI overlay
  -v, --version       Show version
```

---

## 🛠️ Troubleshooting

### No audio input detected
- Check microphone permissions
- Verify microphone is set as default input device
- Increase `energy_threshold` in config

### Whisper not loading
- Install: `pip install openai-whisper`
- Falls back to Google Speech Recognition

### LLM not responding
- Set `OPENAI_API_KEY` in `.env`, OR
- Download a local GGUF model
- System will use intelligent mock as fallback

---

## 📄 License

MIT License - See LICENSE file for details.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

---

**Built with ❤️ for privacy-conscious voice computing**

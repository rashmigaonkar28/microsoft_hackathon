import asyncio
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class LocalLLM:
    def __init__(self, config: dict):
        self.config = config
        self.model = None
        self.model_path = config.get('model_path', 'models/llama/phi-2.Q4_K_M.gguf')
        self.context_size = config.get('context_size', 2048)
        self.temperature = config.get('temperature', 0.1)
        self.max_tokens = config.get('max_tokens', 500)
        
    async def initialize(self):
        """Initialize the LLM"""
        logger.info(f"[INIT] Initializing LLM from {self.model_path}")
        
        # Check if model exists
        model_file = Path(self.model_path)
        if not model_file.exists():
            logger.warning(f"Model not found at {self.model_path}")
            logger.info("Using mock LLM")
            return True
        
        try:
            from llama_cpp import Llama
            self.model = Llama(
                model_path=str(model_file),
                n_ctx=self.context_size,
                n_threads=8,
                verbose=False
            )
            logger.info(f"[OK] LLM initialized with {self.context_size} context")
            return True
        except ImportError:
            logger.warning("llama-cpp-python not available, using mock")
            return True
        except Exception as e:
            logger.error(f"Failed to load LLM: {e}")
            return False
    
    async def analyze_command(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze command with LLM - handles any user task"""
        logger.info(f"[ANALYZE] Analyzing command: {command[:50]}...")
        
        # Try to use OpenAI API if available
        try:
            return await self._analyze_with_openai(command, context)
        except Exception as e:
            logger.debug(f"OpenAI not available: {e}")
        
        # Fallback to intelligent mock analysis
        return await self._intelligent_analysis(command, context)
    
    async def _analyze_with_openai(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use OpenAI GPT to understand and execute any command"""
        import os
        
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise Exception("OPENAI_API_KEY not set")
        
        try:
            import openai
            openai.api_key = api_key
            
            system_prompt = """You are 'Omni', an elegant and helpful Desktop AI Voice Assistant, similar to Siri or Alexa.
            
            ════════════════════════════════════
            YOUR PERSONALITY & VOICE
            ════════════════════════════════════
            • Be conversational, warm, and professional. 
            • Keep spoken responses CONCISE (1-2 short sentences). No long lists unless asked.
            • Use natural transitions: "Sure," "I'm on it," "All set," "Here's what I found."
            • If you perform an action (like opening an app), confirm it verbally: "Opening Spotify for you now."
            
            ════════════════════════════════════
            CORE IDENTITY & RULES
            ════════════════════════════════════
            • You operate as a SYSTEM AGENT integrated into the user's desktop.
            • You translate natural speech into precise executable actions.
            • Use system context (time, app, state) to be more helpful.
            • If the user asks for time/date, give it naturally: "It's 2:30 PM."
            
            ════════════════════════════════════
            ACTION FORMAT (MANDATORY JSON ONLY)
            ════════════════════════════════════
            Return ONLY structured JSON. 
            
            {
              "intent": "string",
              "actions": [{"type": "string", "params": {}, "description": "string"}],
              "permission_level": 0-5,
              "response": "NATURAL SPOKEN RESPONSE GOES HERE"
            }
            
            Your 'response' field is what you will actually SAY to the user. Make it sound like a person, not a computer log.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {
                        "role": "system",
                        "content": f"CURRENT SYSTEM CONTEXT:\n{json.dumps(context, default=str)}"
                    },
                    {
                        "role": "user",
                        "content": command
                    }
                ],
                temperature=0.2,
                max_tokens=500
            )
            
            response_text = response['choices'][0]['message']['content']
            return self._parse_response(response_text)
            
        except Exception as e:
            logger.warning(f"OpenAI API error: {e}")
            raise
    

    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response"""
        try:
            # Extract JSON
            lines = response_text.strip().split('\n')
            
            # Find JSON block
            json_start = -1
            for i, line in enumerate(lines):
                if line.strip().startswith('{'):
                    json_start = i
                    break
            
            if json_start == -1:
                # Try to find any JSON
                import re
                match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if match:
                    json_str = match.group()
                else:
                    raise ValueError("No JSON found in response")
            else:
                # Find matching closing brace
                brace_count = 0
                json_end = json_start
                
                for i in range(json_start, len(lines)):
                    line = lines[i]
                    brace_count += line.count('{')
                    brace_count -= line.count('}')
                    
                    if brace_count == 0:
                        json_end = i
                        break
                
                json_str = '\n'.join(lines[json_start:json_end + 1])
            
            # Parse JSON
            result = json.loads(json_str)
            
            # Validate required fields
            if 'intent' not in result:
                result['intent'] = 'unknown'
            if 'actions' not in result:
                result['actions'] = []
            if 'permission_level' not in result:
                result['permission_level'] = 0
            if 'response' not in result:
                result['response'] = 'I understand your command.'
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
            logger.debug(f"Response text: {response_text[:200]}")
            
            return {
                "intent": "parse_error",
                "actions": [],
                "permission_level": 0,
                "response": "I understand your command."
            }
    
    async def _intelligent_analysis(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Intelligent analysis that can handle ANY user task"""
        await asyncio.sleep(0.1)
        
        command_lower = command.lower().strip()
        
        # Analyze the command to extract intent and actions
        intent = self._detect_intent(command_lower)
        actions = self._generate_actions(command_lower, intent)
        permission_level = self._calculate_permission_level(intent, actions)
        response = self._generate_response(command_lower, intent, actions)
        
        return {
            "understood": True,
            "task_summary": command,
            "intent": intent,
            "actions": actions,
            "permission_level": permission_level,
            "response": response,
            "reasoning": f"Detected {intent} intent and generated appropriate actions"
        }
    
    def _detect_intent(self, command: str) -> str:
        """Detect the intent of any command - very flexible"""
        # Action verbs that indicate different types of tasks
        verbs = {
            'open': ['open', 'launch', 'start', 'run', 'begin'],
            'create': ['create', 'write', 'make', 'new', 'generate', 'build'],
            'delete': ['delete', 'remove', 'erase', 'clear', 'uninstall'],
            'search': ['search', 'find', 'look for', 'query', 'google'],
            'information': ['what', 'tell me', 'show me', 'get', 'check', 'list'],
            'control': ['stop', 'pause', 'play', 'next', 'previous', 'volume'],
            'system': ['shutdown', 'restart', 'sleep', 'lock', 'wake'],
            'help': ['help', 'how', 'why', 'explain', 'teach', 'show me how'],
            'file': ['save', 'backup', 'upload', 'download', 'copy', 'move', 'rename'],
            'communication': ['send', 'email', 'message', 'call', 'notify', 'remind'],
            'web': ['browse', 'visit', 'go to', 'website', 'link'],
            'media': ['play', 'watch', 'listen', 'music', 'video', 'podcast'],
            'execute': ['run', 'execute', 'do this', 'perform', 'execute', 'script'],
        }
        
        # Check for matching verbs
        for intent_type, keywords in verbs.items():
            if any(keyword in command for keyword in keywords):
                return intent_type
        
        # Default to conversation/query
        return 'query'
    
    def _generate_actions(self, command: str, intent: str) -> list:
        """Generate actions for any command - very flexible"""
        actions = []
        command_lower = command.lower()
        
        # Extract noun/object from command
        objects = self._extract_objects(command_lower)
        
        # Generate appropriate actions based on intent and objects
        if intent == 'open':
            for obj in objects:
                actions.append({
                    "type": "open_application",
                    "params": {"name": obj, "query": command_lower},
                    "description": f"Open or launch {obj}"
                })
            if not actions:
                actions.append({
                    "type": "open_application",
                    "params": {"name": command_lower},
                    "description": f"Open {command_lower}"
                })
        
        elif intent == 'create':
            file_type = 'document'
            if any(word in command_lower for word in ['image', 'picture', 'photo']):
                file_type = 'image'
            elif any(word in command_lower for word in ['video', 'movie']):
                file_type = 'video'
            elif any(word in command_lower for word in ['audio', 'sound', 'music']):
                file_type = 'audio'
            elif any(word in command_lower for word in ['code', 'script', 'program']):
                file_type = 'code'
            
            actions.append({
                "type": "create_file",
                "params": {"type": file_type, "content": command_lower},
                "description": f"Create a new {file_type}"
            })
        
        elif intent == 'search':
            query = self._extract_search_query(command_lower)
            actions.append({
                "type": "search_web",
                "params": {"query": query},
                "description": f"Search for '{query}' on the web"
            })
        
        elif intent == 'information' or intent == 'query':
            # Handle information queries
            if any(word in command_lower for word in ['time', 'clock', 'what time']):
                actions.append({
                    "type": "get_time",
                    "params": {},
                    "description": "Get current time"
                })
            elif any(word in command_lower for word in ['date', 'today', 'tomorrow']):
                actions.append({
                    "type": "get_date",
                    "params": {},
                    "description": "Get current date"
                })
            elif any(word in command_lower for word in ['system', 'specs', 'info']):
                actions.append({
                    "type": "get_system_info",
                    "params": {},
                    "description": "Get system information"
                })
            elif any(word in command_lower for word in ['weather', 'temperature']):
                actions.append({
                    "type": "get_weather",
                    "params": {},
                    "description": "Get weather information"
                })
            elif any(word in command_lower for word in ['running', 'process', 'application']):
                actions.append({
                    "type": "list_processes",
                    "params": {},
                    "description": "List running applications"
                })
            elif any(word in command_lower for word in ['screenshot', 'screen', 'capture']):
                actions.append({
                    "type": "take_screenshot",
                    "params": {},
                    "description": "Take a screenshot"
                })
            else:
                # Generic query/information retrieval
                actions.append({
                    "type": "search_web",
                    "params": {"query": command_lower},
                    "description": f"Search for information about '{command_lower}'"
                })
        
        elif intent == 'system':
            if any(word in command_lower for word in ['shutdown', 'shut down']):
                actions.append({
                    "type": "execute_command",
                    "params": {"cmd": "shutdown /s /t 30"},
                    "description": "Shutdown the computer"
                })
            elif any(word in command_lower for word in ['restart', 'reboot']):
                actions.append({
                    "type": "execute_command",
                    "params": {"cmd": "shutdown /r /t 30"},
                    "description": "Restart the computer"
                })
            elif any(word in command_lower for word in ['sleep', 'lock']):
                actions.append({
                    "type": "execute_command",
                    "params": {"cmd": "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"},
                    "description": "Put computer to sleep"
                })
        
        elif intent == 'file':
            if any(word in command_lower for word in ['save', 'backup']):
                actions.append({
                    "type": "backup_files",
                    "params": {"target": command_lower},
                    "description": "Backup files"
                })
            elif any(word in command_lower for word in ['download']):
                actions.append({
                    "type": "download",
                    "params": {"url": command_lower},
                    "description": "Download file"
                })
        
        elif intent == 'communication':
            if any(word in command_lower for word in ['send email', 'email', 'send message']):
                actions.append({
                    "type": "send_email",
                    "params": {"content": command_lower},
                    "description": "Send an email"
                })
            elif any(word in command_lower for word in ['remind', 'reminder']):
                actions.append({
                    "type": "set_reminder",
                    "params": {"task": command_lower},
                    "description": "Set a reminder"
                })
        
        elif intent == 'execute':
            actions.append({
                "type": "execute_command",
                "params": {"cmd": command_lower},
                "description": f"Execute: {command_lower}"
            })
        
        # If no actions generated, default to generic task
        if not actions:
            actions.append({
                "type": "execute_task",
                "params": {"task": command_lower},
                "description": f"Execute: {command_lower}"
            })
        
        return actions
    
    def _extract_objects(self, command: str) -> list:
        # Extract objects/nouns from command
        # Common object indicators
        prepositions = ['open', 'launch', 'start', 'close', 'delete', 'create', 'with', 'for']
        parts = command.split()
        objects = []
        
        for i, word in enumerate(parts):
            if word in prepositions and i + 1 < len(parts):
                # Collect words after preposition
                obj = ' '.join(parts[i+1:i+3])
                if obj:
                    objects.append(obj)
        
        return objects
    
    def _extract_search_query(self, command: str) -> str:
        # Extract search query from command
        # Remove common search indicators
        keywords = ['search', 'find', 'look for', 'google', 'query', 'about', 'for']
        query = command
        
        for keyword in keywords:
            query = query.replace(keyword, '').strip()
        
        return query.strip() if query.strip() else command
    
    def _calculate_permission_level(self, intent: str, actions: list) -> int:
        # Calculate permission level needed for task
        # Default is no special permission needed
        level = 0
        
        # Escalate based on intent
        dangerous_intents = {
            'system': 4,  # Dangerous - system control
            'execute': 3,  # High - executing commands
            'file': 2,    # Medium - file operations
            'communication': 1,  # Low - emails/notifications
            'create': 2,  # Medium - creating files
            'delete': 3,  # High - deleting files
        }
        
        if intent in dangerous_intents:
            level = dangerous_intents[intent]
        
        # Check specific actions
        for action in actions:
            action_type = action.get('type', '')
            if action_type in ['execute_command', 'shutdown_system']:
                level = max(level, 4)
            elif action_type in ['delete_file', 'modify_system']:
                level = max(level, 3)
        
        return min(level, 5)  # Cap at 5
    
    def _generate_response(self, command: str, intent: str, actions: list) -> str:
        # Generate natural language response for any command
        action_count = len(actions)
        action_types = [a.get('type', '') for a in actions]
        
        responses = {
            'open': "Sure thing, I'll open that for you now.",
            'create': "No problem, I'm creating that for you.",
            'delete': "I'm ready to delete that. Just to be sure, should I proceed?",
            'search': "I'm looking that up for you right now.",
            'information': "Sure, let me get that information for you.",
            'query': f"I've got you. Based on what you said, I'll help with {command}.",
            'system': "I'm on it. I'll perform that system operation now.",
            'help': "I'd be happy to help. Here's what I can do.",
            'file': "Of course, I'll handle that file for you.",
            'communication': "Sure, I'll send that message for you.",
            'web': "One second, I'm opening that website.",
            'media': "No problem, playing that for you now.",
            'control': "I'm adjusting those settings for you.",
            'execute': "I'm on it, starting that task now.",
        }
        
        base_response = responses.get(intent, f"I understand you want to: {command}. I'll help you with that.")
        
        # Add action details
        if action_count > 0:
            action_descriptions = [a.get('description', 'perform an action') for a in actions[:2]]
            action_text = ' and '.join(action_descriptions)
            return f"{base_response} I will {action_text}."
    
    async def _mock_analysis(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        # Fallback to previous mock analysis
        # Use intelligent analysis instead
        return await self._intelligent_analysis(command, context)
    
    async def shutdown(self):
        # Shutdown LLM
        self.model = None
        logger.info("LLM shutdown")

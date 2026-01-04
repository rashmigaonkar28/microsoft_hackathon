import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class PromptManager:
    def __init__(self):
        self.prompts = self._load_default_prompts()
        self.history = []
        
    def _load_default_prompts(self) -> Dict[str, str]:
        """Load default prompts"""
        return {
            "system": """You are Omnidesk AI, a powerful system-level assistant.
You have full access to the user's computer and can perform any system operation.

Core Principles:
1. Privacy-first: All data stays local unless explicitly permitted
2. Helpful: Always try to help the user achieve their goals
3. Safe: Never perform dangerous actions without confirmation
4. Context-aware: Consider the current system state and user habits

You can:
- Read/write files anywhere on the system
- Control applications and windows
- Execute commands and scripts
- Monitor system resources
- Automate complex workflows
- Learn from user behavior

Response format is JSON only.""",
            
            "analysis": """Analyze this command in context.

CONTEXT:
{context}

COMMAND:
{command}

Provide analysis in this JSON format:
{{
  "intent": "what the user wants",
  "confidence": 0.0-1.0,
  "actions_needed": ["action1", "action2"],
  "clarification_needed": false,
  "clarification_question": ""
}}""",
            
            "action_plan": """Plan actions for this intent.

INTENT:
{intent}

CONTEXT:
{context}

Available tools: {tools}

Plan in JSON:
{{
  "steps": [
    {{"action": "name", "params": {{}}}}
  ],
  "estimated_time": "seconds",
  "risks": ["risk1", "risk2"]
}}"""
        }
    
    def get_prompt(self, name: str, variables: Dict[str, Any] = None) -> str:
        """Get a prompt with variable substitution"""
        prompt = self.prompts.get(name, "")
        
        if variables:
            for key, value in variables.items():
                placeholder = "{" + key + "}"
                if isinstance(value, dict):
                    value = json.dumps(value, indent=2)
                prompt = prompt.replace(placeholder, str(value))
        
        return prompt
    
    def add_to_history(self, role: str, content: str):
        """Add to conversation history"""
        self.history.append({"role": role, "content": content})
        
        # Keep last 20 messages
        if len(self.history) > 20:
            self.history = self.history[-20:]
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get conversation history"""
        return self.history.copy()
    
    def clear_history(self):
        """Clear conversation history"""
        self.history.clear()
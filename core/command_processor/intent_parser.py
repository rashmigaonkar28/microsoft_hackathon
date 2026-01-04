import re
import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)

class IntentParser:
    """Parse user intent from commands"""
    
    def __init__(self):
        self.intent_patterns = self._load_intent_patterns()
        
    def _load_intent_patterns(self) -> Dict[str, dict]:
        """Load intent recognition patterns"""
        return {
            'time_query': {
                'patterns': [
                    r'(what.*time|current time|time now)',
                    r'(what.*date|today.*date|current date)',
                    r'(time.*it|clock)'
                ],
                'entities': ['time', 'date'],
                'confidence': 0.9
            },
            'screenshot': {
                'patterns': [
                    r'(take|capture).*screenshot',
                    r'screenshot.*(please|now)',
                    r'capture.*screen'
                ],
                'entities': ['region', 'full'],
                'confidence': 0.8
            },
            'process_management': {
                'patterns': [
                    r'(show|list).*process',
                    r'(what.*running|running.*process)',
                    r'(kill|stop).*process',
                    r'(start|launch).*process'
                ],
                'entities': ['list', 'kill', 'start'],
                'confidence': 0.7
            },
            'file_operations': {
                'patterns': [
                    r'(open|show).*(file|document|folder)',
                    r'(create|make).*(file|document|folder)',
                    r'(delete|remove).*(file|document)',
                    r'(search|find).*(file|document)'
                ],
                'entities': ['open', 'create', 'delete', 'search'],
                'confidence': 0.7
            },
            'application_control': {
                'patterns': [
                    r'(open|launch|start).*(app|application|program)',
                    r'(close|quit|exit).*(app|application|program)',
                    r'(switch|change).*(app|application|window)'
                ],
                'entities': ['open', 'close', 'switch'],
                'confidence': 0.8
            },
            'system_info': {
                'patterns': [
                    r'(system.*info|computer.*info)',
                    r'(how much.*memory|memory.*usage)',
                    r'(cpu.*usage|processor.*load)',
                    r'(disk.*space|storage.*available)'
                ],
                'entities': ['memory', 'cpu', 'disk', 'network'],
                'confidence': 0.9
            },
            'developer_tools': {
                'patterns': [
                    r'(developer.*mode|enable.*developer)',
                    r'(run.*command|execute.*script)',
                    r'(debug.*mode|show.*logs)',
                    r'(terminal|shell|command.*line)'
                ],
                'entities': ['mode', 'command', 'logs', 'terminal'],
                'confidence': 0.6
            }
        }
    
    async def parse(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse command into intent and entities"""
        logger.info(f"Parsing intent from: {command}")
        
        command_lower = command.lower().strip()
        
        # Check each intent pattern
        matched_intents = []
        
        for intent_name, intent_config in self.intent_patterns.items():
            for pattern in intent_config['patterns']:
                if re.search(pattern, command_lower, re.IGNORECASE):
                    confidence = intent_config['confidence']
                    
                    # Extract entities
                    entities = self._extract_entities(command_lower, intent_config['entities'])
                    
                    matched_intents.append({
                        'intent': intent_name,
                        'confidence': confidence,
                        'entities': entities,
                        'raw_command': command
                    })
                    break  # Found a match for this intent
        
        # Sort by confidence
        matched_intents.sort(key=lambda x: x['confidence'], reverse=True)
        
        if matched_intents:
            # Return highest confidence intent
            result = matched_intents[0]
            
            # Add context awareness
            result = self._apply_context_awareness(result, context)
            
            logger.info(f"Parsed intent: {result['intent']} (confidence: {result['confidence']:.2f})")
            return result
        
        # Default intent
        return {
            'intent': 'conversation',
            'confidence': 0.3,
            'entities': {},
            'raw_command': command
        }
    
    def _extract_entities(self, command: str, entity_types: list) -> Dict[str, Any]:
        """Extract entities from command"""
        entities = {}
        
        # Time entities
        if 'time' in entity_types:
            time_match = re.search(r'(\d{1,2}):?(\d{2})?\s*(am|pm)?', command, re.IGNORECASE)
            if time_match:
                entities['time'] = time_match.group(0)
        
        # Date entities
        if 'date' in entity_types:
            date_match = re.search(r'(today|tomorrow|yesterday|next week|last week)', command, re.IGNORECASE)
            if date_match:
                entities['date'] = date_match.group(0)
        
        # File entities
        if any(e in entity_types for e in ['open', 'create', 'delete', 'search']):
            # Look for file extensions
            file_match = re.search(r'\.(txt|pdf|docx?|xlsx?|pptx?|jpg|png|gif)', command, re.IGNORECASE)
            if file_match:
                entities['file_type'] = file_match.group(1)
            
            # Look for common file names
            file_words = ['document', 'file', 'folder', 'directory', 'image', 'photo']
            for word in file_words:
                if word in command:
                    entities['file_reference'] = word
                    break
        
        # Application entities
        if any(e in entity_types for e in ['open', 'close', 'switch']):
            app_names = ['chrome', 'firefox', 'terminal', 'notepad', 'calculator', 
                        'word', 'excel', 'photoshop', 'vscode', 'sublime']
            
            for app in app_names:
                if app in command:
                    entities['application'] = app
                    break
        
        # Process entities
        if 'kill' in entity_types or 'start' in entity_types:
            pid_match = re.search(r'pid\s*(\d+)', command, re.IGNORECASE)
            if pid_match:
                entities['process_id'] = pid_match.group(1)
        
        return entities
    
    def _apply_context_awareness(self, intent_result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Apply context awareness to intent parsing"""
        
        # Add context to entities
        intent_result['context'] = {
            'time_of_day': context.get('time', '').split('T')[1][:5] if 'time' in context else '',
            'active_window': context.get('active_window', ''),
            'platform': context.get('platform', '')
        }
        
        # Resolve ambiguous references
        if 'this' in intent_result['raw_command'].lower() or 'that' in intent_result['raw_command'].lower():
            # Try to resolve based on context
            if context.get('active_window'):
                intent_result['entities']['context_reference'] = context['active_window']
            elif context.get('last_action'):
                intent_result['entities']['context_reference'] = context['last_action']
        
        # Add temporal context
        if 'yesterday' in intent_result['raw_command'].lower():
            intent_result['entities']['time_offset'] = '-1d'
        elif 'tomorrow' in intent_result['raw_command'].lower():
            intent_result['entities']['time_offset'] = '+1d'
        elif 'last week' in intent_result['raw_command'].lower():
            intent_result['entities']['time_offset'] = '-7d'
        elif 'next week' in intent_result['raw_command'].lower():
            intent_result['entities']['time_offset'] = '+7d'
        
        return intent_result
    
    def validate_intent(self, intent: str, entities: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate if intent has required entities"""
        # Define required entities for each intent
        requirements = {
            'file_operations': ['file_reference'],
            'application_control': ['application'],
            'process_management': ['process_id']  # for kill/start operations
        }
        
        if intent in requirements:
            required = requirements[intent]
            missing = [req for req in required if req not in entities]
            
            if missing:
                return False, f"Missing entities: {', '.join(missing)}"
        
        return True, "Valid"
import asyncio
import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class WorkflowOrchestrator:
    """Orchestrate multi-step workflows"""
    
    def __init__(self):
        self.workflows = self._load_workflow_templates()
        self.active_workflows = {}
        self.workflow_history = []
        
    def _load_workflow_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load predefined workflow templates"""
        return {
            "screenshot_and_email": {
                "description": "Take screenshot and email it",
                "steps": [
                    {
                        "action": "take_screenshot",
                        "params": {},
                        "description": "Capture screen"
                    },
                    {
                        "action": "compose_email",
                        "params": {
                            "subject": "Screenshot",
                            "body": "Here's the screenshot you requested."
                        },
                        "description": "Create email with attachment"
                    }
                ],
                "requires": ["screenshot", "email"]
            },
            "file_backup": {
                "description": "Backup files to another location",
                "steps": [
                    {
                        "action": "search_files",
                        "params": {"pattern": "*.docx"},
                        "description": "Find documents"
                    },
                    {
                        "action": "copy_files",
                        "params": {"destination": "backup/"},
                        "description": "Copy to backup location"
                    },
                    {
                        "action": "compress_files",
                        "params": {"format": "zip"},
                        "description": "Create compressed archive"
                    }
                ],
                "requires": ["file_operations"]
            },
            "system_cleanup": {
                "description": "Clean up system temporary files",
                "steps": [
                    {
                        "action": "find_temp_files",
                        "params": {},
                        "description": "Find temporary files"
                    },
                    {
                        "action": "delete_files",
                        "params": {"confirm": True},
                        "description": "Delete temporary files"
                    },
                    {
                        "action": "empty_trash",
                        "params": {},
                        "description": "Empty recycle bin/trash"
                    }
                ],
                "requires": ["file_operations", "system_access"]
            },
            "meeting_prep": {
                "description": "Prepare for a meeting",
                "steps": [
                    {
                        "action": "open_application",
                        "params": {"name": "calendar"},
                        "description": "Open calendar"
                    },
                    {
                        "action": "open_application",
                        "params": {"name": "notes"},
                        "description": "Open notes app"
                    },
                    {
                        "action": "mute_notifications",
                        "params": {"duration": 60},
                        "description": "Mute notifications for 1 hour"
                    },
                    {
                        "action": "start_recording",
                        "params": {},
                        "description": "Start meeting recording"
                    }
                ],
                "requires": ["app_control", "system_settings"]
            }
        }
    
    async def create_workflow(self, name: str, steps: List[Dict[str, Any]], 
                            description: str = "") -> str:
        """Create a new workflow"""
        workflow_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{name}"
        
        self.workflows[workflow_id] = {
            "name": name,
            "description": description,
            "steps": steps,
            "created": datetime.now().isoformat(),
            "last_run": None,
            "run_count": 0
        }
        
        logger.info(f"Created workflow: {workflow_id} - {name}")
        return workflow_id
    
    async def execute_workflow(self, workflow_id: str, context: Dict[str, Any], 
                             action_executor) -> Dict[str, Any]:
        """Execute a workflow"""
        if workflow_id not in self.workflows:
            return {"success": False, "error": f"Workflow {workflow_id} not found"}
        
        workflow = self.workflows[workflow_id]
        logger.info(f"Executing workflow: {workflow['name']}")
        
        # Start tracking
        execution_id = f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.active_workflows[execution_id] = {
            "workflow_id": workflow_id,
            "started": datetime.now().isoformat(),
            "status": "running",
            "current_step": 0,
            "results": []
        }
        
        results = []
        all_successful = True
        
        try:
            # Execute each step
            for i, step in enumerate(workflow["steps"]):
                logger.info(f"Executing step {i+1}/{len(workflow['steps'])}: {step['description']}")
                
                # Update current step
                self.active_workflows[execution_id]["current_step"] = i + 1
                
                # Execute action
                step_result = await action_executor.execute([{
                    "type": step["action"],
                    "params": step["params"],
                    "description": step["description"]
                }], context)
                
                # Check if step was successful
                step_success = step_result[0]["success"] if step_result else False
                
                results.append({
                    "step": i + 1,
                    "action": step["action"],
                    "success": step_success,
                    "result": step_result[0] if step_result else None,
                    "timestamp": datetime.now().isoformat()
                })
                
                if not step_success:
                    all_successful = False
                    logger.warning(f"Step {i+1} failed: {step['action']}")
                    # Optionally continue or break based on workflow design
                
                # Small delay between steps
                await asyncio.sleep(0.5)
            
            # Update workflow stats
            workflow["last_run"] = datetime.now().isoformat()
            workflow["run_count"] = workflow.get("run_count", 0) + 1
            
            # Complete execution
            self.active_workflows[execution_id]["status"] = "completed" if all_successful else "failed"
            self.active_workflows[execution_id]["completed"] = datetime.now().isoformat()
            self.active_workflows[execution_id]["results"] = results
            
            # Add to history
            self.workflow_history.append({
                "execution_id": execution_id,
                "workflow_id": workflow_id,
                "started": self.active_workflows[execution_id]["started"],
                "completed": self.active_workflows[execution_id]["completed"],
                "status": self.active_workflows[execution_id]["status"],
                "steps_executed": len(results),
                "steps_successful": sum(1 for r in results if r["success"])
            })
            
            # Keep history manageable
            if len(self.workflow_history) > 100:
                self.workflow_history = self.workflow_history[-100:]
            
            return {
                "success": all_successful,
                "execution_id": execution_id,
                "workflow_name": workflow["name"],
                "steps": len(workflow["steps"]),
                "completed_steps": len(results),
                "successful_steps": sum(1 for r in results if r["success"]),
                "results": results,
                "duration": (datetime.now() - datetime.fromisoformat(
                    self.active_workflows[execution_id]["started"]
                )).total_seconds()
            }
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            self.active_workflows[execution_id]["status"] = "error"
            self.active_workflows[execution_id]["error"] = str(e)
            
            return {
                "success": False,
                "error": str(e),
                "execution_id": execution_id,
                "steps_completed": len(results)
            }
    
    async def analyze_for_workflow(self, command: str, context: Dict[str, Any]) -> Optional[str]:
        """Analyze if command matches a workflow"""
        command_lower = command.lower()
        
        # Check for workflow keywords
        workflow_triggers = {
            "screenshot and email": "screenshot_and_email",
            "backup my files": "file_backup",
            "clean up system": "system_cleanup",
            "prepare for meeting": "meeting_prep",
            "set up meeting": "meeting_prep"
        }
        
        for trigger, workflow_id in workflow_triggers.items():
            if trigger in command_lower:
                return workflow_id
        
        # More complex pattern matching could go here
        return None
    
    def get_workflow_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a workflow execution"""
        return self.active_workflows.get(execution_id)
    
    def get_available_workflows(self) -> List[Dict[str, Any]]:
        """Get list of available workflows"""
        return [
            {
                "id": workflow_id,
                "name": details.get("name", workflow_id),
                "description": details.get("description", ""),
                "steps": len(details.get("steps", [])),
                "last_run": details.get("last_run"),
                "run_count": details.get("run_count", 0)
            }
            for workflow_id, details in self.workflows.items()
        ]
    
    async def stop_workflow(self, execution_id: str) -> bool:
        """Stop a running workflow"""
        if execution_id in self.active_workflows:
            self.active_workflows[execution_id]["status"] = "stopped"
            self.active_workflows[execution_id]["stopped"] = datetime.now().isoformat()
            logger.info(f"Stopped workflow: {execution_id}")
            return True
        return False
    
    def get_workflow_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get workflow execution history"""
        return self.workflow_history[-limit:] if self.workflow_history else []
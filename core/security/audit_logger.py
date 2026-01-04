import logging
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class AuditLogger:
    """Log all system activities for security audit"""
    
    def __init__(self):
        self.db_path = Path("data/audit.db")
        self.connection = None
        
    def initialize(self):
        """Initialize audit logger"""
        # Create data directory
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Initialize database
        self.connection = sqlite3.connect(self.db_path)
        self._create_tables()
        
        logger.info("Audit logger initialized")
        return True
    
    def _create_tables(self):
        """Create audit tables"""
        cursor = self.connection.cursor()
        
        # Commands table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            command TEXT NOT NULL,
            user_context TEXT,
            system_context TEXT,
            source TEXT DEFAULT 'voice'
        )
        """)
        
        # Actions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            command_id INTEGER,
            action_type TEXT NOT NULL,
            action_params TEXT,
            permission_level INTEGER,
            success BOOLEAN,
            result TEXT,
            FOREIGN KEY (command_id) REFERENCES commands(id)
        )
        """)
        
        # Errors table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            command_id INTEGER,
            error_type TEXT NOT NULL,
            error_message TEXT,
            stack_trace TEXT,
            resolved BOOLEAN DEFAULT 0,
            FOREIGN KEY (command_id) REFERENCES commands(id)
        )
        """)
        
        # Access table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_path TEXT,
            operation TEXT NOT NULL,
            permission_level INTEGER,
            user TEXT,
            success BOOLEAN
        )
        """)
        
        self.connection.commit()
    
    def log_command(self, command: str, context: Dict[str, Any] = None, source: str = "voice"):
        """Log a command"""
        if not self.connection:
            return None
        
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        INSERT INTO commands (timestamp, command, user_context, system_context, source)
        VALUES (?, ?, ?, ?, ?)
        """, (
            timestamp,
            command,
            json.dumps(context.get('user', {})) if context else '{}',
            json.dumps(context.get('system', {})) if context else '{}',
            source
        ))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def log_action(self, command_id: int, action_type: str, params: Dict[str, Any], 
                   permission_level: int, success: bool, result: str = ""):
        """Log an action execution"""
        if not self.connection:
            return
        
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        INSERT INTO actions (timestamp, command_id, action_type, action_params, 
                           permission_level, success, result)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            command_id,
            action_type,
            json.dumps(params),
            permission_level,
            1 if success else 0,
            result
        ))
        
        self.connection.commit()
    
    def log_completion(self, analysis: Dict[str, Any]):
        """Log command completion"""
        logger.info(f"Command completed: {analysis.get('intent', 'unknown')}")
    
    def log_error(self, error: Exception, command: str = None):
        """Log an error"""
        import traceback
        
        timestamp = datetime.now().isoformat()
        error_type = error.__class__.__name__
        error_message = str(error)
        stack_trace = traceback.format_exc()
        
        logger.error(f"Error logged: {error_type} - {error_message}")
        
        if self.connection:
            cursor = self.connection.cursor()
            cursor.execute("""
            INSERT INTO errors (timestamp, error_type, error_message, stack_trace)
            VALUES (?, ?, ?, ?)
            """, (timestamp, error_type, error_message, stack_trace))
            self.connection.commit()
    
    def log_access(self, resource_type: str, resource_path: str, operation: str, 
                   permission_level: int, user: str = None, success: bool = True):
        """Log resource access"""
        if not self.connection:
            return
        
        timestamp = datetime.now().isoformat()
        
        cursor = self.connection.cursor()
        cursor.execute("""
        INSERT INTO access_log (timestamp, resource_type, resource_path, 
                              operation, permission_level, user, success)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            resource_type,
            resource_path,
            operation,
            permission_level,
            user or 'system',
            1 if success else 0
        ))
        
        self.connection.commit()
    
    def get_recent_commands(self, limit: int = 20) -> list:
        """Get recent commands"""
        if not self.connection:
            return []
        
        cursor = self.connection.cursor()
        cursor.execute("""
        SELECT id, timestamp, command, source 
        FROM commands 
        ORDER BY timestamp DESC 
        LIMIT ?
        """, (limit,))
        
        return cursor.fetchall()
    
    def get_command_details(self, command_id: int) -> Optional[Dict[str, Any]]:
        """Get details for a specific command"""
        if not self.connection:
            return None
        
        cursor = self.connection.cursor()
        
        # Get command
        cursor.execute("SELECT * FROM commands WHERE id = ?", (command_id,))
        command = cursor.fetchone()
        
        if not command:
            return None
        
        # Get actions for this command
        cursor.execute("SELECT * FROM actions WHERE command_id = ?", (command_id,))
        actions = cursor.fetchall()
        
        # Get errors for this command
        cursor.execute("SELECT * FROM errors WHERE command_id = ?", (command_id,))
        errors = cursor.fetchall()
        
        return {
            'command': command,
            'actions': actions,
            'errors': errors
        }
    
    def generate_report(self, start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """Generate audit report"""
        if not self.connection:
            return {}
        
        cursor = self.connection.cursor()
        
        # Base query
        where_clause = ""
        params = []
        
        if start_date:
            where_clause += " WHERE timestamp >= ?"
            params.append(start_date)
        
        if end_date:
            if where_clause:
                where_clause += " AND timestamp <= ?"
            else:
                where_clause += " WHERE timestamp <= ?"
            params.append(end_date)
        
        # Get stats
        cursor.execute(f"SELECT COUNT(*) FROM commands{where_clause}", params)
        total_commands = cursor.fetchone()[0]
        
        cursor.execute(f"SELECT COUNT(*) FROM actions WHERE success = 1{where_clause.replace('commands', 'actions')}", params)
        successful_actions = cursor.fetchone()[0]
        
        cursor.execute(f"SELECT COUNT(*) FROM actions WHERE success = 0{where_clause.replace('commands', 'actions')}", params)
        failed_actions = cursor.fetchone()[0]
        
        cursor.execute(f"SELECT COUNT(*) FROM errors{where_clause.replace('commands', 'errors')}", params)
        total_errors = cursor.fetchone()[0]
        
        # Get most common commands
        cursor.execute(f"""
        SELECT command, COUNT(*) as count 
        FROM commands 
        {where_clause}
        GROUP BY command 
        ORDER BY count DESC 
        LIMIT 10
        """, params)
        top_commands = cursor.fetchall()
        
        return {
            'period': {
                'start': start_date or 'beginning',
                'end': end_date or 'now'
            },
            'stats': {
                'total_commands': total_commands,
                'successful_actions': successful_actions,
                'failed_actions': failed_actions,
                'total_errors': total_errors,
                'success_rate': successful_actions / max(total_commands, 1) * 100
            },
            'top_commands': top_commands
        }
    
    def cleanup_old_logs(self, days: int = 30):
        """Clean up logs older than specified days"""
        if not self.connection:
            return
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        cursor = self.connection.cursor()
        
        # Delete old records
        tables = ['commands', 'actions', 'errors', 'access_log']
        for table in tables:
            cursor.execute(f"DELETE FROM {table} WHERE timestamp < ?", (cutoff_date,))
            logger.info(f"Cleaned up {cursor.rowcount} records from {table}")
        
        self.connection.commit()
    
    def shutdown(self):
        """Shutdown audit logger"""
        if self.connection:
            self.connection.close()
        logger.info("Audit logger shutdown")
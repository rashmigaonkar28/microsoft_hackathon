"""
Basic tests for Omnidesk AI
"""
import asyncio
import pytest
from core.omnidesk import OmnideskCore
from core.context_manager.system_state import SystemState

async def test_system_state():
    """Test system state monitoring"""
    state_monitor = SystemState()
    state = await state_monitor.update()
    
    assert 'timestamp' in state
    assert 'platform' in state
    assert 'processes' in state
    assert isinstance(state['processes'], list)
    
    print("✅ System state test passed")

async def test_permissions():
    """Test permission system"""
    from core.security.permissions import PermissionManager, PermissionLevel
    
    pm = PermissionManager()
    
    # Check default level
    assert pm.get_current_level() == PermissionLevel.USER
    
    # Test permission checks
    assert pm.check(PermissionLevel.BASIC) == True
    assert pm.check(PermissionLevel.ROOT) == False
    
    # Test elevation
    assert pm.elevate(PermissionLevel.SYSTEM, "Test") == True
    assert pm.get_current_level() == PermissionLevel.SYSTEM
    
    print("✅ Permission system test passed")

async def test_mock_llm():
    """Test mock LLM functionality"""
    from core.llm_engine.local_llm import LocalLLM
    
    llm = LocalLLM({"model_path": "test.gguf"})
    await llm.initialize()
    
    # Test command analysis
    context = {"time": "12:00 PM", "platform": "Test"}
    result = await llm.analyze_command("What time is it?", context)
    
    assert 'intent' in result
    assert 'actions' in result
    assert 'response' in result
    
    print("✅ Mock LLM test passed")

def run_tests():
    """Run all basic tests"""
    print("🧪 Running Omnidesk AI tests...")
    
    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    tests = [
        test_system_state(),
        test_permissions(),
        test_mock_llm()
    ]
    
    for test in tests:
        loop.run_until_complete(test)
    
    loop.close()
    
    print("🎉 All basic tests passed!")

if __name__ == "__main__":
    run_tests()
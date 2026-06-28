import queue
from typing import Dict, Any, Optional

class MissionManager:
    """
    Decoupled mission queue manager.
    Decouples the frontend/VLM gateway from the Autopilot Planner.
    """
    def __init__(self):
        self._queue = queue.Queue()
        self._current_mission: Optional[Dict[str, Any]] = None

    def push_mission(self, mission: Dict[str, Any]):
        """Push a new mission/intent from FastAPI or other gateways"""
        self._queue.put(mission)

    def get_next_mission(self) -> Optional[Dict[str, Any]]:
        """Get the next mission in the queue, or None if empty"""
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    @property
    def current_mission(self) -> Optional[Dict[str, Any]]:
        return self._current_mission

    @current_mission.setter
    def current_mission(self, value: Optional[Dict[str, Any]]):
        self._current_mission = value

_mission_managers_registry = {}

def get_active_mission_manager() -> MissionManager:
    from src.core.robot_state import thread_context
    ns = getattr(thread_context, "robot_namespace", None)
    if ns is None:
        ns = "smb_arl_1"
    if ns not in _mission_managers_registry:
        _mission_managers_registry[ns] = MissionManager()
    return _mission_managers_registry[ns]

class MissionManagerProxy:
    def push_mission(self, mission: Dict[str, Any]):
        get_active_mission_manager().push_mission(mission)

    def get_next_mission(self) -> Optional[Dict[str, Any]]:
        return get_active_mission_manager().get_next_mission()

    @property
    def current_mission(self) -> Optional[Dict[str, Any]]:
        return get_active_mission_manager().current_mission
    @current_mission.setter
    def current_mission(self, value: Optional[Dict[str, Any]]):
        get_active_mission_manager().current_mission = value

# Shared proxy instance
shared_mission_manager = MissionManagerProxy()

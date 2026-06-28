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

# Shared singleton instance
shared_mission_manager = MissionManager()

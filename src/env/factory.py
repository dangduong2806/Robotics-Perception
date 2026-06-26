import yaml

from .ai2thor_env import AI2ThorEnv
from .rosnav_hospital_env import RosnavHospitalEnv


def load_env_config(config):
    if isinstance(config, str):
        with open(config, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return config or {}


def create_environment(config):
    env_config = load_env_config(config)
    backend = env_config.get("backend") or env_config.get("simulator") or "ai2thor"
    backend = backend.lower()

    if backend in {"ai2thor", "thor"}:
        return AI2ThorEnv(env_config)
    if backend in {"rosnav_hospital", "rosnav", "gazebo", "hospital"}:
        return RosnavHospitalEnv(env_config)

    raise ValueError(f"Unsupported environment backend: {backend}")

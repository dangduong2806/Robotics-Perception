from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

import yaml


@dataclass(frozen=True)
class HospitalObjectSpec:
    """Semantic contract for one editable object class in the hospital scene."""

    label: str
    category: str = "object"
    aliases: List[str] = field(default_factory=list)
    semantic_cost: float = 1.0
    safety_radius_m: float = 0.8
    movable: bool = False
    pose: Optional[Dict[str, float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "HospitalObjectSpec":
        label = str(data.get("label", "")).strip()
        if not label:
            raise ValueError("Hospital object spec requires a non-empty 'label'.")

        known_keys = {
            "label",
            "category",
            "aliases",
            "semantic_cost",
            "safety_radius_m",
            "movable",
            "pose",
        }
        aliases = data.get("aliases") or []
        if isinstance(aliases, str):
            aliases = [aliases]

        pose = data.get("pose")
        if pose is not None:
            pose = {key: float(value) for key, value in dict(pose).items()}

        return cls(
            label=label,
            category=str(data.get("category", "object")),
            aliases=[str(alias).strip() for alias in aliases if str(alias).strip()],
            semantic_cost=float(data.get("semantic_cost", 1.0)),
            safety_radius_m=float(data.get("safety_radius_m", 0.8)),
            movable=bool(data.get("movable", False)),
            pose=pose,
            metadata={key: value for key, value in data.items() if key not in known_keys},
        )


@dataclass(frozen=True)
class HospitalSceneSpec:
    """Validated, module-friendly scene semantics loaded from YAML."""

    objects: List[HospitalObjectSpec] = field(default_factory=list)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "HospitalSceneSpec":
        raw_objects = data.get("objects") or []
        if not isinstance(raw_objects, Iterable) or isinstance(raw_objects, (str, bytes)):
            raise ValueError("'objects' must be a list of hospital object specs.")
        return cls(objects=[HospitalObjectSpec.from_mapping(item) for item in raw_objects])

    def semantic_costs(self) -> Dict[str, float]:
        costs: Dict[str, float] = {}
        for obj in self.objects:
            costs[obj.label.lower()] = obj.semantic_cost
            for alias in obj.aliases:
                costs[alias.lower()] = obj.semantic_cost
        return costs

    def object_catalog(self) -> Dict[str, Dict[str, Any]]:
        return {
            obj.label: {
                "category": obj.category,
                "aliases": list(obj.aliases),
                "semantic_cost": obj.semantic_cost,
                "safety_radius_m": obj.safety_radius_m,
                "movable": obj.movable,
                "pose": obj.pose,
                **obj.metadata,
            }
            for obj in self.objects
        }


def load_hospital_scene_spec(config: Mapping[str, Any]) -> HospitalSceneSpec:
    scene_path = config.get("scene_objects_file")
    if not scene_path:
        return HospitalSceneSpec()

    path = Path(scene_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    with path.open("r", encoding="utf-8") as f:
        return HospitalSceneSpec.from_mapping(yaml.safe_load(f) or {})

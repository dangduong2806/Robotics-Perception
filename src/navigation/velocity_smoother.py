from dataclasses import dataclass


@dataclass
class VelocitySmootherConfig:
    enabled: bool = True
    max_linear_accel: float = 0.8
    max_linear_decel: float = 1.0
    max_angular_accel: float = 1.2
    max_angular_decel: float = 1.6
    min_dt: float = 0.001
    epsilon: float = 1e-3


@dataclass
class SmoothedVelocity:
    linear_x: float
    angular_z: float
    linear_delta: float
    angular_delta: float
    reached_target: bool


class VelocitySmoother:
    """
    Slew-rate limiter for cmd_vel.

    This intentionally lives outside the ROS bridge so future controllers
    can reuse the same smoothing stage before publishing velocity commands.
    """

    def __init__(self, config=None):
        self.config = config or VelocitySmootherConfig()
        self.current_linear_x = 0.0
        self.current_angular_z = 0.0

    def reset(self, linear_x=0.0, angular_z=0.0):
        self.current_linear_x = float(linear_x)
        self.current_angular_z = float(angular_z)

    def step(self, target_linear_x, target_angular_z, dt):
        dt = max(float(dt), float(self.config.min_dt))
        next_linear = self._slew(
            current=self.current_linear_x,
            target=float(target_linear_x),
            dt=dt,
            accel=float(self.config.max_linear_accel),
            decel=float(self.config.max_linear_decel),
        )
        next_angular = self._slew(
            current=self.current_angular_z,
            target=float(target_angular_z),
            dt=dt,
            accel=float(self.config.max_angular_accel),
            decel=float(self.config.max_angular_decel),
        )

        linear_delta = next_linear - self.current_linear_x
        angular_delta = next_angular - self.current_angular_z
        self.current_linear_x = next_linear
        self.current_angular_z = next_angular
        reached = (
            abs(self.current_linear_x - float(target_linear_x)) <= self.config.epsilon
            and abs(self.current_angular_z - float(target_angular_z)) <= self.config.epsilon
        )
        return SmoothedVelocity(
            linear_x=self.current_linear_x,
            angular_z=self.current_angular_z,
            linear_delta=linear_delta,
            angular_delta=angular_delta,
            reached_target=reached,
        )

    def time_to_target(self, target_linear_x, target_angular_z):
        linear_limit = self._limit_for_change(
            self.current_linear_x,
            float(target_linear_x),
            float(self.config.max_linear_accel),
            float(self.config.max_linear_decel),
        )
        angular_limit = self._limit_for_change(
            self.current_angular_z,
            float(target_angular_z),
            float(self.config.max_angular_accel),
            float(self.config.max_angular_decel),
        )
        linear_time = abs(float(target_linear_x) - self.current_linear_x) / max(linear_limit, self.config.epsilon)
        angular_time = abs(float(target_angular_z) - self.current_angular_z) / max(angular_limit, self.config.epsilon)
        return max(linear_time, angular_time)

    def metadata(self):
        return {
            "enabled": bool(self.config.enabled),
            "current_linear_x": round(float(self.current_linear_x), 4),
            "current_angular_z": round(float(self.current_angular_z), 4),
            "max_linear_accel": float(self.config.max_linear_accel),
            "max_linear_decel": float(self.config.max_linear_decel),
            "max_angular_accel": float(self.config.max_angular_accel),
            "max_angular_decel": float(self.config.max_angular_decel),
        }

    def _slew(self, current, target, dt, accel, decel):
        delta = target - current
        if abs(delta) <= self.config.epsilon:
            return target

        limit = self._limit_for_change(current, target, accel, decel)
        max_delta = max(0.0, limit) * dt
        if abs(delta) <= max_delta:
            return target
        return current + (max_delta if delta > 0.0 else -max_delta)

    def _limit_for_change(self, current, target, accel, decel):
        if abs(target) < abs(current) or (current * target) < 0.0:
            return max(float(decel), self.config.epsilon)
        return max(float(accel), self.config.epsilon)

__all__ = ["PipelineRunner", "AutonomyWorkflowRunner"]


def __getattr__(name):
    if name == "PipelineRunner":
        from .runner import PipelineRunner

        return PipelineRunner
    if name == "AutonomyWorkflowRunner":
        from .autonomy_workflow import AutonomyWorkflowRunner

        return AutonomyWorkflowRunner
    raise AttributeError(f"module 'src.pipeline' has no attribute {name!r}")

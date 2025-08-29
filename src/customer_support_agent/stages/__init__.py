"""
Stage implementations for the customer support workflow
"""

from .intake import IntakeStage
from .understand import UnderstandStage
from .prepare import PrepareStage
from .ask import AskStage
from .wait import WaitStage
from .retrieve import RetrieveStage
from .decide import DecideStage
from .update import UpdateStage
from .create import CreateStage
from .do import DoStage
from .complete import CompleteStage

# Import the stage registry and register our implemented stages
from ..core.stages import stage_registry

# Register implemented stages
stage_registry.register("INTAKE", IntakeStage)
stage_registry.register("UNDERSTAND", UnderstandStage)
stage_registry.register("PREPARE", PrepareStage)
stage_registry.register("ASK", AskStage)
stage_registry.register("WAIT", WaitStage)
stage_registry.register("RETRIEVE", RetrieveStage)
stage_registry.register("DECIDE", DecideStage)
stage_registry.register("UPDATE", UpdateStage)
stage_registry.register("CREATE", CreateStage)
stage_registry.register("DO", DoStage)
stage_registry.register("COMPLETE", CompleteStage)

__all__ = [
    "IntakeStage",
    "UnderstandStage", 
    "PrepareStage",
    "AskStage",
    "WaitStage",
    "RetrieveStage",
    "DecideStage",
    "UpdateStage",
    "CreateStage",
    "DoStage",
    "CompleteStage",
]

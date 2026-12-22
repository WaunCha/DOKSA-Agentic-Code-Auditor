"""Data shapes shared by every stage of the auditor."""
from pydantic import BaseModel


class Step(BaseModel):
    """One hop of a data flow: where the tainted value is at this point."""
    file: str
    line: int
    method: str
    code: str

class Flow(BaseModel):
    """A path from a source (user input) to a sink (dangerous call)."""
    steps: list[Step]

    @property
    def source(self) -> Step:
        return self.steps[0]

    @property
    def sink(self) -> Step:
        return self.steps[-1]

    @property
    def key(self) -> str:
        """Used to group duplicate paths that hit the same sink."""
        return f"{self.sink.file}:{self.sink.line}"



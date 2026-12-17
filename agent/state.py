from dataclasses import dataclass, field


@dataclass
class AgentState:
    goal: str
    step: int = 0
    llm_calls: int = 0
    finished: bool = False
    stop_reason: str = ""
    final_answer: str | None = None
    observations: list[str] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
from dataclasses import dataclass, field


@dataclass
class Challenge:
    text: str
    category: str = "unknown"
    source: str = "cli"


@dataclass
class Solution:
    method: str
    answer: str
    explanation: str
    score: float = 0.0
    verified: bool = False
    evidence: str = ""


@dataclass
class Result:
    challenge: Challenge
    solutions: list = field(default_factory=list)

    @property
    def best(self):
        return max(self.solutions, key=lambda s: (s.verified, s.score), default=None)

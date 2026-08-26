"""Stage 3 score and kill accounting."""


class ScoreSystem:
    def __init__(self) -> None:
        self.score = 0
        self.kills = 0

    def register_kill(self, score_value: int) -> None:
        self.score += max(0, score_value)
        self.kills += 1

    def reset(self) -> None:
        self.score = 0
        self.kills = 0

"""
Temporal Presence Verifier.
Prevents single-frame flicker false positives/negatives by requiring consecutive
confirmed frames before flipping presence state.
"""
from collections import deque

class TemporalPresenceVerifier:
    def __init__(self, window_size: int = 5, required_hits: int = 3):
        self.history = deque(maxlen=window_size)
        self.required_hits = required_hits

    def update(self, frame_present: bool) -> bool:
        self.history.append(1 if frame_present else 0)
        return sum(self.history) >= self.required_hits

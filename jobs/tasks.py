"""What the worker executes. It imports this module, not the application."""
import random
import time


def roll_dice(count: int) -> list[int]:
    result = []
    for _ in range(count):
        time.sleep(1)  # Something slow.
        result.append(random.randint(1, 6))
    return result

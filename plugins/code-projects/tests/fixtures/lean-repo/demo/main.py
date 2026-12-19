"""Synthetic demo: draws a seeded scatter of points and prints a digest."""
import hashlib
import os
import random

if __name__ == '__main__':
    rng = random.Random(int(os.environ['DEMO_SEED']))
    points = [(rng.random(), rng.random()) for _ in range(64)]
    print(hashlib.sha256(repr(points).encode()).hexdigest()[:12])

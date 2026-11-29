"""Literal Mission47 pool and26 initial voice timeline, without Windows/audio.

This models only initialization. Actual actor readiness can shift cue times and
extend the duration during26:055f. Callers supply original PCM lengths and retain
pool/random state between episodes; constructing a new pool for every camera
would consume the wrong sequence of random draws.
"""
from admission import random_step


class MissionRandom:
    def __init__(self, seed):
        self.seed = seed & 0xffffffff

    def draw(self):
        self.seed, value = random_step(self.seed)
        return value

    def scaled(self, count):
        return self.draw() * count // 32768

    def interval(self, bound):
        #27:0014 differs from the scaled choice above.
        return (self.draw() << 16) % bound if bound > 0 else 0


class MissionPool:
    def __init__(self, random, slots, weights=None, initial_history=0):
        weights = weights if weights is not None else [1] * len(slots)
        if len(slots) != len(weights) or any(not isinstance(n, int) or n < 0 for n in weights):
            raise ValueError('A source pool requires corresponding unsigned weights')
        self.values = [slot for slot, weight in zip(slots, weights) for _ in range(weight)]
        if not 1 <= len(self.values) <= 32:
            raise ValueError('A bounded source pool contains1..32 weighted entries')
        self.random = random
        self.history = initial_history
        self.shuffle()
        #47:0099 writes these only AFTER the first shuffle. The private
        #original-code probe uses zeroed memory before that initialization.
        self.index = 0
        self.history = -1

    def shuffle(self):
        for _ in range(100):
            for i in range(len(self.values) - 1):
                #Literal47:01b6: there is no +i in this index calculation.
                j = self.random.scaled(len(self.values) - i)
                self.values[i], self.values[j] = self.values[j], self.values[i]
            if (self.history == -1 or self.values[0] != self.history) and all(
                    a != b for a, b in zip(self.values, self.values[1:])):
                break
        self.history = self.values[0]

    def next(self):
        value = self.values[self.index]
        self.index += 1
        if self.index >= len(self.values):
            self.shuffle()
            self.index = 0
        return value


def initial_timeline(random, pool, slot_cues, lengths, forced_return=False, sound_device=True):
    """26:081b initializes cues; lengths are truncated original PCM milliseconds."""
    if not sound_device:
        return dict(cues=[], initialCueTimesMilliseconds=[],
                    initialDurationMilliseconds=5000 + random.interval(10000))
    count = random.scaled(2) + 1
    slots = [pool.next() for _ in range(count)]
    times = [random.interval(15000) for _ in range(count)]
    if count == 2 and times[0] > times[1]:
        times.reverse()
        slots.reverse()
    if forced_return:
        slots.append(32)
        times.append(times[-1] + random.interval(15000 - times[-1]) + 750)
    cues = [slot_cues[slot & 0x3fff] for slot in slots]
    next_start = 0
    for i, cue in enumerate(cues):
        times[i] = max(times[i], next_start)
        next_start = times[i] + lengths[cue] + 750
    duration = max(5000, times[-1] + lengths[cues[-1]] + random.scaled(5000) + 1000)
    return dict(cues=cues, initialCueTimesMilliseconds=times,
                initialDurationMilliseconds=duration)

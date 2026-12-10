"""
Every setting of the producer-consumer simulator, in ONE place.
Change a number here (or pass it on the command line of a step script) without touching
the core logic in common.py.
"""

PRODUCERS = 3              # producer tasks (threads standing in for RTOS tasks)
CONSUMERS = 3              # consumer tasks
BUFFER_CAPACITY = 5        # slots in the bounded buffer
TOTAL_ITEMS = 3000         # items the producers make in one run (split evenly between them)

# Work done outside the locks, to imitate real producing/consuming (seconds, uniform random).
PRODUCE_TIME = (0.0, 0.0005)
CONSUME_TIME = (0.0, 0.0005)

# Watchdog: report a deadlock if the produced-item count has not changed for this long.
WATCHDOG_PERIOD = 0.1      # how often the watchdog checks (s)
WATCHDOG_STALL = 1.0       # no progress for this long = deadlock (s)

SEED = 42

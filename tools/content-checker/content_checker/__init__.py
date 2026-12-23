"""Checks the game content: every product can be made, no dead ends, hours per stage."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # the estimates already run side by side

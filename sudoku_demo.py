"""
Console demo and benchmark (no GUI).   Run:  python sudoku_demo.py
1) solves the puzzle of the assignment sheet and prints the arc consistency tree
2) compares Easy / Medium / Hard puzzles
"""

import random
import time

from sudoku_logic import SAMPLE_PUZZLE
from sudoku_logic import make_puzzle
from sudoku_logic import solve_backtracking
from sudoku_logic import solve_with_ac
from sudoku_logic import validate_puzzle


def print_board(board):
    for row in range(9):
        if row % 3 == 0 and row != 0:
            print("------+-------+------")
        text = ""
        for col in range(9):
            if col % 3 == 0 and col != 0:
                text = text + "| "
            if board[row][col] == 0:
                text = text + ". "
            else:
                text = text + str(board[row][col]) + " "
        print(text)


def demo_sample():
    print("SAMPLE PUZZLE")
    print_board(SAMPLE_PUZZLE)
    ok, message, solution = validate_puzzle(SAMPLE_PUZZLE)
    print(message)
    info = solve_with_ac(SAMPLE_PUZZLE)
    print("")
    print("ARC CONSISTENCY TREE")
    for line in info["tree"]:
        print(line)
    print("")
    print("SOLUTION")
    print_board(info["solution"])
    print("time = " + str(round(info["time"] * 1000, 2)) + " ms")


def benchmark(runs):
    print("")
    print("BENCHMARK: average of " + str(runs) + " random puzzles per level")
    print("level   AC3 ms   arcs    removed  guesses  backtracks | backtracking ms  nodes")
    for level in ["Easy", "Medium", "Hard"]:
        ac_time = 0
        arcs = 0
        removed = 0
        guesses = 0
        backtracks = 0
        bt_time = 0
        nodes = 0
        for run in range(runs):
            puzzle, solution = make_puzzle(level)
            info = solve_with_ac(puzzle)
            ac_time += info["time"]
            arcs += info["arcs"]
            removed += info["removed"]
            guesses += info["guesses"]
            backtracks += info["backtracks"]
            start = time.perf_counter()
            answer, tried = solve_backtracking(puzzle)
            bt_time += time.perf_counter() - start
            nodes += tried
        line = level.ljust(8)
        line = line + str(round(ac_time / runs * 1000, 1)).ljust(9)
        line = line + str(round(arcs / runs)).ljust(8)
        line = line + str(round(removed / runs)).ljust(9)
        line = line + str(round(guesses / runs, 1)).ljust(9)
        line = line + str(round(backtracks / runs, 1)).ljust(13)
        line = line + str(round(bt_time / runs * 1000, 1)).ljust(16)
        line = line + str(round(nodes / runs))
        print(line)


random.seed(7)
demo_sample()
benchmark(30)

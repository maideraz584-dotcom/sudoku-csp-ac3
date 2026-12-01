"""
Sudoku as a Constraint Satisfaction Problem (CSP)
Alexandria University - Faculty of Engineering - Artificial Intelligence
Assignment 2 - Part B

This file has NO graphics. It contains:
    1) Basic helpers
    2) Backtracking  (validate the input + generate random puzzles)
    3) Arc consistency AC-3 + search  (the AI agent)

A board is a list of 9 rows. board[row][col] is 1..9, or 0 if the cell is empty.
A cell is a pair (row, col).
"""

import random
import time
from collections import deque

DIGITS = [1, 2, 3, 4, 5, 6, 7, 8, 9]

# How many given numbers we try to keep for each level
GIVENS_PER_LEVEL = {"Easy": 40, "Medium": 32, "Hard": 25}

# The puzzle of the assignment sheet
SAMPLE_PUZZLE = [
    [7, 9, 0, 0, 1, 3, 6, 0, 0],
    [4, 0, 0, 0, 7, 0, 3, 0, 0],
    [1, 0, 0, 2, 4, 0, 9, 7, 5],
    [5, 0, 0, 6, 0, 0, 2, 0, 7],
    [0, 7, 0, 0, 0, 1, 8, 0, 0],
    [8, 0, 6, 9, 2, 0, 5, 0, 0],
    [6, 0, 1, 0, 0, 2, 0, 5, 3],
    [3, 0, 0, 0, 0, 0, 4, 0, 9],
    [0, 2, 4, 0, 3, 5, 0, 0, 0],
]


# ======================================================================
# 1) BASIC HELPERS
# ======================================================================

def cell_name(cell):
    """(0, 2) -> 'R1C3'"""
    row, col = cell
    return "R" + str(row + 1) + "C" + str(col + 1)


def empty_board():
    board = []
    for row in range(9):
        board.append([0] * 9)
    return board


def copy_board(board):
    new_board = []
    for row in board:
        new_board.append(list(row))
    return new_board


def is_full(board):
    for row in board:
        if 0 in row:
            return False
    return True


# All 81 cells
ALL_CELLS = []
for r in range(9):
    for c in range(9):
        ALL_CELLS.append((r, c))


def same_group(cell1, cell2):
    """True if two different cells share a row, a column or a 3x3 box."""
    row1, col1 = cell1
    row2, col2 = cell2
    same_row = (row1 == row2)
    same_col = (col1 == col2)
    same_box = (row1 // 3 == row2 // 3) and (col1 // 3 == col2 // 3)
    return same_row or same_col or same_box


# NEIGHBORS[cell] = the 20 cells that must hold a different number
NEIGHBORS = {}
for cell1 in ALL_CELLS:
    NEIGHBORS[cell1] = []
    for cell2 in ALL_CELLS:
        if cell1 != cell2 and same_group(cell1, cell2):
            NEIGHBORS[cell1].append(cell2)

# ALL_ARCS = every arc (Xi, Xj). 81 cells * 20 neighbours = 1620 arcs
ALL_ARCS = []
for xi in ALL_CELLS:
    for xj in NEIGHBORS[xi]:
        ALL_ARCS.append((xi, xj))


def find_conflict_cells(board):
    """Cells whose number is repeated in their row, column or box."""
    bad_cells = set()
    for cell in ALL_CELLS:
        value = board[cell[0]][cell[1]]
        if value == 0:
            continue
        for other in NEIGHBORS[cell]:
            if board[other[0]][other[1]] == value:
                bad_cells.add(cell)
    return bad_cells


def explain_conflict(board, row, col, value):
    """Why can't 'value' go in (row, col)?  Returns "" if it can."""
    for other in NEIGHBORS[(row, col)]:
        other_row, other_col = other
        if board[other_row][other_col] == value:
            if other_row == row:
                return str(value) + " is already in row " + str(row + 1)
            if other_col == col:
                return str(value) + " is already in column " + str(col + 1)
            return str(value) + " is already in this 3x3 box"
    return ""


# ======================================================================
# 2) BACKTRACKING
# ======================================================================

def candidates(board, cell):
    """Numbers that can be written in this cell without breaking a rule."""
    used = set()
    for other in NEIGHBORS[cell]:
        used.add(board[other[0]][other[1]])
    result = []
    for value in DIGITS:
        if value not in used:
            result.append(value)
    return result


def find_best_empty(board):
    """The empty cell with the fewest candidates (None if the board is full)."""
    best_cell = None
    best_options = None
    for cell in ALL_CELLS:
        if board[cell[0]][cell[1]] != 0:
            continue
        options = candidates(board, cell)
        if best_options is None or len(options) < len(best_options):
            best_cell = cell
            best_options = options
    return best_cell, best_options


def backtracking(board, counter, randomize):
    """
    Fill the board in place. Returns True if the board was completed.
    counter["nodes"] counts the tried numbers.
    randomize=True tries the numbers in random order (used by the generator).
    """
    cell, options = find_best_empty(board)
    if cell is None:
        return True
    row, col = cell
    if randomize:
        random.shuffle(options)
    for value in options:
        board[row][col] = value
        counter["nodes"] += 1
        if backtracking(board, counter, randomize):
            return True
        board[row][col] = 0
    return False


def solve_backtracking(puzzle):
    """Returns (solution or None, number of tried numbers). The puzzle is not changed."""
    board = copy_board(puzzle)
    counter = {"nodes": 0}
    if find_conflict_cells(board):
        return None, 0
    if backtracking(board, counter, False):
        return board, counter["nodes"]
    return None, counter["nodes"]


def count_solutions(board, limit):
    """Number of solutions, but stop counting at 'limit'. The board is left unchanged."""
    cell, options = find_best_empty(board)
    if cell is None:
        return 1
    row, col = cell
    total = 0
    for value in options:
        board[row][col] = value
        total = total + count_solutions(board, limit)
        board[row][col] = 0
        if total >= limit:
            break
    return total


def validate_puzzle(puzzle):
    """Check an input puzzle. Returns (ok, message, solution)."""
    if find_conflict_cells(puzzle):
        return False, "Invalid: some numbers repeat in a row, column or box.", None
    solution, nodes = solve_backtracking(puzzle)
    if solution is None:
        return False, "Not solvable: backtracking tried everything and found no solution.", None
    if count_solutions(copy_board(puzzle), 2) == 1:
        return True, "Solvable with a UNIQUE solution (checked by backtracking).", solution
    return True, "Solvable (more than one solution exists).", solution


def make_puzzle(level):
    """
    Generate a random solvable puzzle. Returns (puzzle, solution).
    1) a full random board is built with backtracking (so it is solvable)
    2) numbers are erased in random order, keeping the erase only if the
       puzzle still has exactly one solution
    """
    solution = empty_board()
    backtracking(solution, {"nodes": 0}, True)
    puzzle = copy_board(solution)

    cells = list(ALL_CELLS)
    random.shuffle(cells)
    givens = 81
    for row, col in cells:
        if givens <= GIVENS_PER_LEVEL[level]:
            break
        old_value = puzzle[row][col]
        puzzle[row][col] = 0
        if count_solutions(puzzle, 2) == 1:
            givens = givens - 1
        else:
            puzzle[row][col] = old_value
    return puzzle, solution


# ======================================================================
# 3) CSP + ARC CONSISTENCY (AC-3)
#    Variables   : the 81 cells
#    Domains     : the numbers each cell can still take (a set)
#    Constraints : cells in the same row / column / box must differ
# ======================================================================

def make_domains(board):
    """Given cell -> {its number}.  Empty cell -> {1,...,9}."""
    domains = {}
    for cell in ALL_CELLS:
        value = board[cell[0]][cell[1]]
        if value == 0:
            domains[cell] = set(DIGITS)
        else:
            domains[cell] = set([value])
    return domains


def copy_domains(domains):
    new_domains = {}
    for cell in domains:
        new_domains[cell] = set(domains[cell])
    return new_domains


def new_info():
    """Everything we record while solving: counters, tree text, GUI events."""
    return {"arcs": 0, "removed": 0, "guesses": 0, "backtracks": 0, "tree": [], "events": []}


def revise(domains, xi, xj):
    """
    Remove from D(Xi) every value that has no support in D(Xj)
    (a support is a different value y != x). Returns the removed values.
    """
    removed = []
    for x in domains[xi]:
        has_support = False
        for y in domains[xj]:
            if y != x:
                has_support = True
        if not has_support:
            removed.append(x)
    for x in removed:
        domains[xi].discard(x)
    return removed


def ac3(domains, info):
    """Revise arcs until nothing changes. Returns False if a domain becomes empty."""
    queue = deque(ALL_ARCS)
    while len(queue) > 0:
        xi, xj = queue.popleft()
        info["arcs"] += 1
        removed = revise(domains, xi, xj)
        for value in removed:
            info["removed"] += 1
            info["events"].append(("remove", xi, value, xj))
        if len(removed) > 0:
            if len(domains[xi]) == 0:
                return False
            # D(Xi) changed, so the arcs (Xk, Xi) must be checked again
            for xk in NEIGHBORS[xi]:
                if xk != xj:
                    queue.append((xk, xi))
    return True


def assign_singletons(domains, board, info):
    """Fill every empty cell that has only one value left. Returns the filled cells."""
    filled = []
    for cell in ALL_CELLS:
        row, col = cell
        if board[row][col] == 0 and len(domains[cell]) == 1:
            value = list(domains[cell])[0]
            board[row][col] = value
            filled.append(cell)
            info["events"].append(("assign", cell, value, None))
    return filled


def pick_cell(domains):
    """The unsolved cell with the smallest domain."""
    best_cell = None
    for cell in ALL_CELLS:
        size = len(domains[cell])
        if size > 1 and (best_cell is None or size < len(domains[best_cell])):
            best_cell = cell
    return best_cell


def domain_text(values):
    """[3, 8] -> '{3, 8}'"""
    text = ""
    for value in values:
        if text != "":
            text = text + ", "
        text = text + str(value)
    return "{" + text + "}"


def add_tree(info, depth, text):
    info["tree"].append("    " * depth + text)


def search(domains, board, info, depth):
    """
    One node of the solving tree:
      1) AC-3  2) fill the single-value cells  3) if not finished, guess a value
      for the cell with the smallest domain and go deeper (backtrack on failure).
    Returns the solved board, or None.
    """
    arcs_before = info["arcs"]
    removed_before = info["removed"]

    ok = ac3(domains, info)
    text = "AC-3: " + str(info["arcs"] - arcs_before) + " arcs revised, "
    text = text + str(info["removed"] - removed_before) + " values removed"
    if not ok:
        add_tree(info, depth, text + " -> EMPTY DOMAIN (dead end)")
        return None

    filled = assign_singletons(domains, board, info)
    add_tree(info, depth, text + ", " + str(len(filled)) + " cells filled")
    if is_full(board):
        add_tree(info, depth, "Board complete -> SOLUTION FOUND")
        return board

    cell = pick_cell(domains)
    options = sorted(domains[cell])
    for value in options:
        info["guesses"] += 1
        info["events"].append(("guess", cell, value, None))
        add_tree(info, depth, "|-- Guess " + cell_name(cell) + " = " + str(value) + "   (domain " + domain_text(options) + ")")

        # the guess is tried on COPIES, so a failed guess changes nothing
        child_domains = copy_domains(domains)
        child_domains[cell] = set([value])
        result = search(child_domains, copy_board(board), info, depth + 1)
        if result is not None:
            return result

        info["backtracks"] += 1
        add_tree(info, depth, "|   guess failed -> backtrack")
        info["events"].append(("restore", None, None, (copy_domains(domains), copy_board(board))))
    return None


def solve_with_ac(puzzle):
    """
    The AI agent. Returns 'info' with the extra keys "solution" and "time".
    """
    info = new_info()
    board = copy_board(puzzle)
    givens = 0
    for row in board:
        givens = givens + 9 - row.count(0)
    add_tree(info, 0, "START: " + str(givens) + " givens, " + str(81 - givens) + " empty cells")

    start_time = time.perf_counter()
    info["solution"] = search(make_domains(board), board, info, 1)
    info["time"] = time.perf_counter() - start_time
    return info

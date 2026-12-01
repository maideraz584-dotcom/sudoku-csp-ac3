"""
Sudoku CSP Solver - GUI
Alexandria University - Faculty of Engineering - Artificial Intelligence
Assignment 2 - Part B

Run:   python sudoku_gui.py        (needs sudoku_logic.py in the same folder)

Modes
    Mode 1 : the program generates a random solvable puzzle and the AI solves it
             (you can watch the arc consistency removing values from the domains)
    Mode 2 : you type your own puzzle, the program validates it with
             backtracking, then the AI solves it
    Mode 3 : (bonus) you play: every number you type is checked at once against
             the row / column / box rules.  Hint and Check buttons help you.

All the thinking is done in sudoku_logic.py, this file only draws things.
"""

import time
import tkinter as tk

from sudoku_logic import ALL_CELLS
from sudoku_logic import ac3
from sudoku_logic import cell_name
from sudoku_logic import copy_board
from sudoku_logic import copy_domains
from sudoku_logic import empty_board
from sudoku_logic import explain_conflict
from sudoku_logic import find_conflict_cells
from sudoku_logic import is_full
from sudoku_logic import make_domains
from sudoku_logic import make_puzzle
from sudoku_logic import new_info
from sudoku_logic import solve_backtracking
from sudoku_logic import solve_with_ac
from sudoku_logic import validate_puzzle


# ----------------------------------------------------------------------
# Colours and sizes
# ----------------------------------------------------------------------
BG = "#0e1126"
PANEL = "#171b3a"
DIM = "#2a3060"
BOX_A = "#161b3b"
BOX_B = "#1e2449"
THIN_LINE = "#2f3870"
THICK_LINE = "#00e5ff"
RELATED_FILL = "#262f5f"
SAME_FILL = "#35427f"
SELECT_FILL = "#5a46b8"

GIVEN_COLOR = "#ffffff"
USER_COLOR = "#4cc9f0"
AI_COLOR = "#9bf06b"
BAD_COLOR = "#ff4d6d"
MUTED = "#8c96c8"
ORANGE = "#ffb703"
PINK = "#ff4d8d"
GREEN = "#2ec4b6"
PURPLE = "#7b5cff"

RAINBOW = ["#ff4d6d", "#ffb703", "#9bf06b", "#2ec4b6", "#4cc9f0", "#7b5cff"]

CELL = 58
MARGIN = 14
BOARD_SIZE = CELL * 9 + MARGIN * 2

FONT = "Segoe UI"


# ----------------------------------------------------------------------
# A flat coloured button (a Label that behaves like a button, so the
# colours look the same on Windows, Linux and macOS)
# ----------------------------------------------------------------------
class FlatButton(tk.Label):

    def __init__(self, parent, text, command, color, size=10):
        tk.Label.__init__(self, parent, text=text, bg=color, fg="white")
        self.configure(font=(FONT, size, "bold"))
        self.configure(padx=10, pady=7, cursor="hand2")
        self.command = command
        self.color = color
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def on_click(self, event):
        self.command()

    def on_enter(self, event):
        self.configure(fg="#ffe66d")

    def on_leave(self, event):
        self.configure(fg="white")

    def set_active(self, active):
        if active:
            self.configure(bg=self.color)
        else:
            self.configure(bg=DIM)


# ----------------------------------------------------------------------
# The application
# ----------------------------------------------------------------------
class SudokuApp:

    def __init__(self, root):
        self.root = root
        root.title("Sudoku CSP Solver  -  AC-3 + Backtracking")
        root.configure(bg=BG)
        root.resizable(False, False)

        # ---- game state ----
        self.board = empty_board()
        self.kind = self.empty_kinds()      # "", "given", "user" or "ai" for every cell
        self.solution = None
        self.mode = 1
        self.level = "Medium"
        self.selected = None
        self.wrong = set()                  # cells marked wrong by the Check button
        self.border_color = THICK_LINE

        # ---- animation state ----
        self.view_domains = None            # domains drawn as small candidates
        self.hot = None                     # (Xi, Xj) arc that is being revised
        self.events = []
        self.event_index = 0
        self.animating = False
        self.after_id = None
        self.tree_lines = []
        self.final_time = 0

        self.build_widgets()
        root.bind("<Key>", self.on_key)
        self.set_mode(1)

    # ==================================================================
    # Building the window
    # ==================================================================
    def build_widgets(self):
        left = tk.Frame(self.root, bg=BG)
        left.grid(row=0, column=0, padx=(18, 8), pady=14)

        right = tk.Frame(self.root, bg=PANEL)
        right.grid(row=0, column=1, padx=(8, 18), pady=14, sticky="ns")

        self.build_title(left)

        self.canvas = tk.Canvas(left, width=BOARD_SIZE, height=BOARD_SIZE)
        self.canvas.configure(bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)

        self.status = tk.Label(left, text="", bg=BG, fg=MUTED)
        self.status.configure(font=(FONT, 11), wraplength=BOARD_SIZE, height=2)
        self.status.pack(pady=(8, 0))

        self.build_right_panel(right)

    def build_title(self, parent):
        title = tk.Canvas(parent, width=BOARD_SIZE, height=70)
        title.configure(bg=BG, highlightthickness=0)
        title.pack()
        letters = "SUDOKU"
        for i in range(len(letters)):
            x = 70 + i * 44
            title.create_text(x, 30, text=letters[i], fill=RAINBOW[i], font=(FONT, 30, "bold"))
        title.create_text(BOARD_SIZE - 120, 30, text="CSP  .  AC-3  .  Backtracking", fill=MUTED, font=(FONT, 10))
        title.create_text(BOARD_SIZE - 120, 50, text="Artificial Intelligence - Assignment 2B", fill=DIM, font=(FONT, 9))

    def section_label(self, parent, text):
        label = tk.Label(parent, text=text, bg=PANEL, fg=MUTED, font=(FONT, 9, "bold"))
        label.pack(anchor="w", padx=14, pady=(10, 2))

    def build_right_panel(self, right):
        # ---- mode buttons ----
        self.section_label(right, "MODE")
        mode_row = tk.Frame(right, bg=PANEL)
        mode_row.pack(fill="x", padx=12)
        self.mode_buttons = {}
        mode_names = {1: "1  AI Solves", 2: "2  My Puzzle", 3: "3  Play"}
        mode_colors = {1: PURPLE, 2: GREEN, 3: ORANGE}
        for number in [1, 2, 3]:
            button = FlatButton(mode_row, mode_names[number], self.make_mode_command(number), mode_colors[number])
            button.pack(side="left", expand=True, fill="x", padx=2)
            self.mode_buttons[number] = button

        # ---- difficulty buttons ----
        self.section_label(right, "DIFFICULTY")
        level_row = tk.Frame(right, bg=PANEL)
        level_row.pack(fill="x", padx=12)
        self.level_buttons = {}
        level_colors = {"Easy": GREEN, "Medium": ORANGE, "Hard": BAD_COLOR}
        for name in ["Easy", "Medium", "Hard"]:
            button = FlatButton(level_row, name, self.make_level_command(name), level_colors[name])
            button.pack(side="left", expand=True, fill="x", padx=2)
            self.level_buttons[name] = button

        # ---- action buttons ----
        self.section_label(right, "ACTIONS")
        row_a = tk.Frame(right, bg=PANEL)
        row_a.pack(fill="x", padx=12, pady=2)
        FlatButton(row_a, "New Puzzle", self.new_puzzle, PURPLE).pack(side="left", expand=True, fill="x", padx=2)
        FlatButton(row_a, "Solve with AI", self.start_ai, "#e63977").pack(side="left", expand=True, fill="x", padx=2)
        FlatButton(row_a, "Stop", self.stop_animation, "#555c8a").pack(side="left", expand=True, fill="x", padx=2)

        row_b = tk.Frame(right, bg=PANEL)
        row_b.pack(fill="x", padx=12, pady=2)
        FlatButton(row_b, "Validate", self.validate_clicked, GREEN).pack(side="left", expand=True, fill="x", padx=2)
        FlatButton(row_b, "Check", self.check_clicked, "#3a86ff").pack(side="left", expand=True, fill="x", padx=2)
        FlatButton(row_b, "Hint", self.give_hint, ORANGE).pack(side="left", expand=True, fill="x", padx=2)
        FlatButton(row_b, "Clear", self.clear_all, "#555c8a").pack(side="left", expand=True, fill="x", padx=2)

        # ---- speed and candidates ----
        self.section_label(right, "ANIMATION SPEED  (events per tick)")
        self.speed = tk.IntVar(value=6)
        scale = tk.Scale(right, from_=1, to=60, orient="horizontal", variable=self.speed)
        scale.configure(bg=PANEL, fg=MUTED, troughcolor=DIM, highlightthickness=0, bd=0, showvalue=True)
        scale.pack(fill="x", padx=14)

        self.show_domains = tk.BooleanVar(value=True)
        check = tk.Checkbutton(right, text="Show candidates (domains)", variable=self.show_domains)
        check.configure(command=self.candidates_toggled, bg=PANEL, fg="white", selectcolor=DIM)
        check.configure(activebackground=PANEL, activeforeground="white", font=(FONT, 10))
        check.pack(anchor="w", padx=12, pady=(6, 0))

        # ---- number pad ----
        self.section_label(right, "NUMBER PAD")
        pad = tk.Frame(right, bg=PANEL)
        pad.pack(padx=12)
        for value in range(1, 10):
            button = FlatButton(pad, str(value), self.make_number_command(value), PURPLE, 11)
            button.grid(row=(value - 1) // 5, column=(value - 1) % 5, padx=2, pady=2, sticky="ew")
        FlatButton(pad, "X", self.make_number_command(0), "#555c8a", 11).grid(row=1, column=4, padx=2, pady=2, sticky="ew")

        # ---- statistics ----
        self.section_label(right, "SOLVER STATISTICS")
        self.stats = tk.Label(right, text="-", bg=PANEL, fg="white", justify="left", anchor="w")
        self.stats.configure(font=("Consolas", 9))
        self.stats.pack(fill="x", padx=14)

        # ---- log ----
        self.section_label(right, "ARC CONSISTENCY LOG")
        log_frame = tk.Frame(right, bg=PANEL)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log_box = tk.Text(log_frame, width=46, height=9, bg="#0a0d1f", fg=MUTED, bd=0)
        self.log_box.configure(font=("Consolas", 9), highlightthickness=0, wrap="none")
        scroll = tk.Scrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log_box.pack(side="left", fill="both", expand=True)
        self.log_box.tag_configure("head", foreground=THICK_LINE)
        self.log_box.tag_configure("remove", foreground=MUTED)
        self.log_box.tag_configure("assign", foreground=AI_COLOR)
        self.log_box.tag_configure("guess", foreground=ORANGE)
        self.log_box.tag_configure("back", foreground=BAD_COLOR)

    # Small helpers that create button commands (no lambdas needed)
    def make_mode_command(self, number):
        def command():
            self.set_mode(number)
        return command

    def make_level_command(self, name):
        def command():
            self.set_level(name)
        return command

    def make_number_command(self, value):
        def command():
            self.enter_value(value)
        return command

    # ==================================================================
    # Small utilities
    # ==================================================================
    def empty_kinds(self):
        kinds = []
        for row in range(9):
            kinds.append([""] * 9)
        return kinds

    def set_status(self, text, color=MUTED):
        self.status.configure(text=text, fg=color)

    def log(self, text, tag):
        self.log_box.insert("end", text + "\n", tag)
        self.log_box.see("end")

    def clear_log(self):
        self.log_box.delete("1.0", "end")

    def givens_board(self):
        """A board that contains only the given numbers."""
        board = empty_board()
        for cell in ALL_CELLS:
            row, col = cell
            if self.kind[row][col] == "given":
                board[row][col] = self.board[row][col]
        return board

    def reset_to_givens(self):
        """Erase everything that is not a given number."""
        for cell in ALL_CELLS:
            row, col = cell
            if self.kind[row][col] != "given":
                self.board[row][col] = 0
                self.kind[row][col] = ""
        self.wrong = set()

    # ==================================================================
    # Modes, levels, new puzzle, clear
    # ==================================================================
    def set_mode(self, number):
        self.stop_animation()
        self.mode = number
        for key in self.mode_buttons:
            self.mode_buttons[key].set_active(key == number)
        for name in self.level_buttons:
            self.level_buttons[name].set_active(name == self.level)
        self.clear_log()
        self.stats.configure(text="-")
        if number == 2:
            self.clear_all()
            self.set_status("Mode 2: click a cell and type your puzzle, then press Validate and Solve with AI.", GREEN)
        else:
            self.new_puzzle()

    def set_level(self, name):
        self.level = name
        for key in self.level_buttons:
            self.level_buttons[key].set_active(key == name)
        if self.mode != 2:
            self.new_puzzle()

    def clear_all(self):
        self.stop_animation()
        self.board = empty_board()
        self.kind = self.empty_kinds()
        self.solution = None
        self.selected = None
        self.wrong = set()
        self.view_domains = None
        self.hot = None
        self.refresh_candidates()
        self.draw()

    def new_puzzle(self):
        if self.mode == 2:
            self.clear_all()
            return
        self.stop_animation()
        self.set_status("Generating a random solvable puzzle with backtracking...", ORANGE)
        self.root.update_idletasks()
        puzzle, solution = make_puzzle(self.level)
        self.board = copy_board(puzzle)
        self.solution = solution
        self.kind = self.empty_kinds()
        for cell in ALL_CELLS:
            row, col = cell
            if puzzle[row][col] != 0:
                self.kind[row][col] = "given"
        self.selected = None
        self.wrong = set()
        self.hot = None
        self.clear_log()
        self.refresh_candidates()
        self.draw()
        if self.mode == 1:
            self.set_status("New " + self.level + " puzzle. Press 'Solve with AI' and watch the domains shrink.", MUTED)
        else:
            self.set_status("New " + self.level + " puzzle. Click a cell and type a number (1-9).", MUTED)

    # ==================================================================
    # Drawing
    # ==================================================================
    def cell_box(self, row, col):
        x1 = MARGIN + col * CELL
        y1 = MARGIN + row * CELL
        return x1, y1, x1 + CELL, y1 + CELL

    def cell_fill(self, row, col):
        box_index = (row // 3 + col // 3) % 2
        if box_index == 0:
            fill = BOX_A
        else:
            fill = BOX_B
        if self.selected is None:
            return fill
        sel_row, sel_col = self.selected
        same_row = (sel_row == row)
        same_col = (sel_col == col)
        same_box = (sel_row // 3 == row // 3) and (sel_col // 3 == col // 3)
        if same_row or same_col or same_box:
            fill = RELATED_FILL
        selected_value = self.board[sel_row][sel_col]
        if selected_value != 0 and self.board[row][col] == selected_value:
            fill = SAME_FILL
        if (sel_row, sel_col) == (row, col):
            fill = SELECT_FILL
        return fill

    def digit_color(self, cell):
        row, col = cell
        if cell in self.conflicts:
            return BAD_COLOR
        if cell in self.wrong:
            return BAD_COLOR
        kind = self.kind[row][col]
        if kind == "given":
            return GIVEN_COLOR
        if kind == "user":
            return USER_COLOR
        return AI_COLOR

    def draw(self):
        self.canvas.delete("all")
        self.conflicts = find_conflict_cells(self.board)
        for cell in ALL_CELLS:
            self.draw_cell(cell)
        self.draw_lines()
        self.draw_arc()

    def draw_cell(self, cell):
        row, col = cell
        x1, y1, x2, y2 = self.cell_box(row, col)
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=self.cell_fill(row, col), outline="")
        value = self.board[row][col]
        if value != 0:
            font = (FONT, 26, "bold")
            if self.kind[row][col] != "given":
                font = (FONT, 26)
            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(value), fill=self.digit_color(cell), font=font)
            return
        if self.show_domains.get() and self.view_domains is not None:
            self.draw_candidates(cell, x1, y1)

    def draw_candidates(self, cell, x1, y1):
        """Draw the domain of an empty cell as 9 tiny numbers (like pencil marks)."""
        for value in sorted(self.view_domains[cell]):
            index = value - 1
            small_col = index % 3
            small_row = index // 3
            x = x1 + CELL / 6 + small_col * CELL / 3
            y = y1 + CELL / 6 + small_row * CELL / 3
            self.canvas.create_text(x, y, text=str(value), fill=MUTED, font=(FONT, 8))

    def draw_lines(self):
        for i in range(10):
            position = MARGIN + i * CELL
            end = MARGIN + 9 * CELL
            if i % 3 == 0:
                self.canvas.create_line(position, MARGIN, position, end, fill=self.border_color, width=3)
                self.canvas.create_line(MARGIN, position, end, position, fill=self.border_color, width=3)
            else:
                self.canvas.create_line(position, MARGIN, position, end, fill=THIN_LINE, width=1)
                self.canvas.create_line(MARGIN, position, end, position, fill=THIN_LINE, width=1)

    def draw_arc(self):
        """Highlight the arc (Xi, Xj) that AC-3 is revising right now."""
        if self.hot is None:
            return
        xi, xj = self.hot
        xi_box = self.cell_box(xi[0], xi[1])
        xj_box = self.cell_box(xj[0], xj[1])
        center_i = ((xi_box[0] + xi_box[2]) / 2, (xi_box[1] + xi_box[3]) / 2)
        center_j = ((xj_box[0] + xj_box[2]) / 2, (xj_box[1] + xj_box[3]) / 2)
        self.canvas.create_line(center_i[0], center_i[1], center_j[0], center_j[1], fill=ORANGE, width=2, dash=(4, 3), arrow="last")
        self.canvas.create_rectangle(xj_box[0] + 2, xj_box[1] + 2, xj_box[2] - 2, xj_box[3] - 2, outline=PINK, width=3)
        self.canvas.create_rectangle(xi_box[0] + 2, xi_box[1] + 2, xi_box[2] - 2, xi_box[3] - 2, outline=ORANGE, width=3)

    # ==================================================================
    # Mouse and keyboard
    # ==================================================================
    def on_click(self, event):
        col = (event.x - MARGIN) // CELL
        row = (event.y - MARGIN) // CELL
        if 0 <= row < 9 and 0 <= col < 9:
            self.selected = (row, col)
            self.draw()

    def on_key(self, event):
        if self.selected is None:
            return
        row, col = self.selected
        key = event.keysym
        if key == "Up":
            row = max(0, row - 1)
        elif key == "Down":
            row = min(8, row + 1)
        elif key == "Left":
            col = max(0, col - 1)
        elif key == "Right":
            col = min(8, col + 1)
        elif key in ("BackSpace", "Delete", "0"):
            self.enter_value(0)
            return
        elif len(event.char) == 1 and event.char in "123456789":
            self.enter_value(int(event.char))
            return
        self.selected = (row, col)
        self.draw()

    # ==================================================================
    # Bonus: the user types numbers and every number is checked
    # ==================================================================
    def enter_value(self, value):
        if self.animating:
            self.set_status("Wait for the AI to finish (or press Stop).", ORANGE)
            return
        if self.selected is None:
            self.set_status("Click a cell first.", ORANGE)
            return
        if self.mode == 1:
            self.set_status("Mode 1 is for watching the AI. Use mode 2 or 3 to type numbers.", ORANGE)
            return
        row, col = self.selected
        if self.mode == 3 and self.kind[row][col] == "given":
            self.set_status("This number is part of the puzzle, you cannot change it.", ORANGE)
            return

        self.wrong.discard((row, col))
        if self.mode == 2:
            self.solution = None

        if value == 0:
            self.board[row][col] = 0
            self.kind[row][col] = ""
            self.set_status(cell_name((row, col)) + " cleared.", MUTED)
        else:
            problem = explain_conflict(self.board, row, col, value)
            self.board[row][col] = value
            if self.mode == 2:
                self.kind[row][col] = "given"
            else:
                self.kind[row][col] = "user"
            if problem == "":
                self.set_status(cell_name((row, col)) + " = " + str(value) + "  OK, no rule is broken.", GREEN)
            else:
                self.set_status(cell_name((row, col)) + " = " + str(value) + "  breaks a rule: " + problem + ".", BAD_COLOR)

        self.refresh_candidates()
        self.draw()
        self.check_if_won()

    def check_if_won(self):
        if self.mode != 3:
            return
        if is_full(self.board) and len(find_conflict_cells(self.board)) == 0:
            self.set_status("Congratulations! You solved the puzzle.", AI_COLOR)
            self.celebrate(0)

    def celebrate(self, step):
        """Rainbow border flash."""
        if step >= 18:
            self.border_color = THICK_LINE
            self.draw()
            return
        self.border_color = RAINBOW[step % len(RAINBOW)]
        self.draw()
        self.root.after(90, self.celebrate, step + 1)

    def check_clicked(self):
        """Check button: rule violations + (when known) wrong numbers."""
        if self.animating:
            return
        bad_cells = find_conflict_cells(self.board)
        self.wrong = set()
        if self.solution is not None:
            for cell in ALL_CELLS:
                row, col = cell
                value = self.board[row][col]
                if value != 0 and value != self.solution[row][col]:
                    self.wrong.add(cell)
        self.draw()
        if len(bad_cells) > 0:
            self.set_status(str(len(bad_cells)) + " cells break the row / column / box rules (shown in red).", BAD_COLOR)
        elif len(self.wrong) > 0:
            self.set_status(str(len(self.wrong)) + " numbers do not match the solution (shown in red).", BAD_COLOR)
        else:
            self.set_status("Everything is correct so far. Keep going!", GREEN)

    def give_hint(self):
        """Fill one cell with the correct number."""
        if self.animating:
            return
        solution = self.get_solution()
        if solution is None:
            return
        target = None
        if self.selected is not None:
            row, col = self.selected
            if self.kind[row][col] != "given":
                target = self.selected
        if target is None:
            for cell in ALL_CELLS:
                row, col = cell
                if self.board[row][col] != solution[row][col]:
                    target = cell
                    break
        if target is None:
            self.set_status("The board is already complete.", GREEN)
            return
        row, col = target
        self.board[row][col] = solution[row][col]
        self.kind[row][col] = "ai"
        self.wrong.discard(target)
        self.selected = target
        self.refresh_candidates()
        self.draw()
        self.set_status("Hint: " + cell_name(target) + " = " + str(solution[row][col]), ORANGE)
        self.check_if_won()

    def get_solution(self):
        """Solution of the current puzzle (found with backtracking if needed)."""
        if self.solution is not None:
            return self.solution
        ok, message, solution = validate_puzzle(self.givens_board())
        if not ok:
            self.set_status(message, BAD_COLOR)
            return None
        self.solution = solution
        return solution

    # ==================================================================
    # Validate (backtracking)
    # ==================================================================
    def validate_clicked(self):
        if self.animating:
            return
        self.validate()

    def validate(self):
        ok, message, solution = validate_puzzle(self.givens_board())
        if ok:
            self.solution = solution
            self.set_status(message, GREEN)
        else:
            self.set_status(message, BAD_COLOR)
        self.draw()
        return ok

    # ==================================================================
    # Candidates (the domains) shown inside the empty cells
    # ==================================================================
    def candidates_toggled(self):
        self.refresh_candidates()
        self.draw()

    def refresh_candidates(self):
        """Domains after arc consistency for the numbers that are on the board now."""
        if self.animating:
            return
        if not self.show_domains.get():
            self.view_domains = None
            return
        domains = make_domains(self.board)
        info = new_info()
        ok = ac3(domains, info)
        if ok:
            self.view_domains = domains
        else:
            self.view_domains = None

    # ==================================================================
    # The AI solves the puzzle (animation of the recorded events)
    # ==================================================================
    def start_ai(self):
        if self.animating:
            return
        self.reset_to_givens()
        if not self.validate():
            return
        puzzle = copy_board(self.board)

        info = solve_with_ac(puzzle)
        self.show_stats(info, puzzle)

        self.clear_log()
        self.log("START  " + info["tree"][0], "head")
        self.events = info["events"]
        self.event_index = 0
        self.tree_lines = info["tree"]
        self.view_domains = make_domains(puzzle)
        self.selected = None
        self.animating = True
        self.set_status("AI is running AC-3 ... values are removed from the domains.", PINK)
        self.play_events()

    def show_stats(self, info, puzzle):
        begin = time.perf_counter()
        answer, nodes = solve_backtracking(puzzle)
        backtracking_time = time.perf_counter() - begin
        text = ""
        text = text + "AC-3 + search : " + str(round(info["time"] * 1000, 1)) + " ms\n"
        text = text + "arcs revised  : " + str(info["arcs"]) + "\n"
        text = text + "values removed: " + str(info["removed"]) + "\n"
        text = text + "guesses       : " + str(info["guesses"]) + "   backtracks: " + str(info["backtracks"]) + "\n"
        text = text + "plain backtracking: " + str(round(backtracking_time * 1000, 1)) + " ms, " + str(nodes) + " nodes"
        self.stats.configure(text=text)
        self.final_time = info["time"]

    def play_events(self):
        if not self.animating:
            return
        steps = 0
        while steps < self.speed.get() and self.event_index < len(self.events):
            self.apply_event(self.events[self.event_index])
            self.event_index += 1
            steps += 1
        self.draw()
        if self.event_index < len(self.events):
            self.after_id = self.root.after(30, self.play_events)
        else:
            self.finish_animation()

    def apply_event(self, event):
        kind, cell, value, extra = event
        if kind == "remove":
            self.view_domains[cell].discard(value)
            self.hot = (cell, extra)
            self.log("arc " + cell_name(cell) + " <- " + cell_name(extra) + " : remove " + str(value), "remove")
        elif kind == "assign":
            row, col = cell
            self.board[row][col] = value
            self.kind[row][col] = "ai"
            self.log("domain of " + cell_name(cell) + " is {" + str(value) + "}  -> fill " + str(value), "assign")
        elif kind == "guess":
            self.view_domains[cell] = set([value])
            self.hot = None
            self.log("GUESS " + cell_name(cell) + " = " + str(value), "guess")
        elif kind == "restore":
            saved_domains, saved_board = extra
            self.view_domains = copy_domains(saved_domains)
            for each in ALL_CELLS:
                row, col = each
                if saved_board[row][col] == 0:
                    self.board[row][col] = 0
                    self.kind[row][col] = ""
            self.hot = None
            self.log("dead end -> BACKTRACK", "back")

    def finish_animation(self):
        self.animating = False
        self.hot = None
        self.view_domains = None
        self.draw()
        self.log("", "head")
        self.log("ARC CONSISTENCY TREE", "head")
        print("")
        print("ARC CONSISTENCY TREE")
        for line in self.tree_lines:
            self.log(line, "head")
            print(line)
        self.set_status("Solved by the AI in " + str(round(self.final_time * 1000, 1)) + " ms.", AI_COLOR)
        self.celebrate(0)

    def stop_animation(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if self.animating:
            self.animating = False
            self.hot = None
            self.view_domains = None
            self.refresh_candidates()
            self.draw()
            self.set_status("Stopped.", ORANGE)


def main():
    root = tk.Tk()
    app = SudokuApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

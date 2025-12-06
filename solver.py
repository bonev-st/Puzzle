import tkinter as tk
from tkinter import messagebox
from collections import deque

# --- board configuration -------------------------------------------------

CELL = 100          # size of one grid cell in pixels
COLS, ROWS = 4, 4   # grid size
BORDER = 20         # margin around the board (pixels)

BLOCKS_SETUP = [
    {"name": "main", "x": 0, "y": 0, "w": 2, "h": 2, "color": "red"},
    {"x": 2, "y": 0, "w": 2, "h": 1, "color": "red"},
    {"x": 0, "y": 2, "w": 2, "h": 1, "color": "red"},
    {"x": 2, "y": 1, "w": 1, "h": 1, "color": "red"},
    {"x": 3, "y": 1, "w": 1, "h": 1, "color": "red"},
    {"x": 0, "y": 3, "w": 2, "h": 1, "color": "red"},
    {"x": 2, "y": 2, "w": 1, "h": 1, "color": "red"},
    {"x": 3, "y": 2, "w": 1, "h": 1, "color": "red"},
]

# Exit opening in the bottom border
EXIT_COL = 1
EXIT_WIDTH = 2


# --- model classes -------------------------------------------------------


class Block:
    def __init__(self, canvas, data):
        self.canvas = canvas
        self.name = data.get("name")
        self.x = data["x"]
        self.y = data["y"]
        self.w = data["w"]
        self.h = data["h"]
        self.color = data.get("color", "red")
        self.rect_id = None
        self.border_id = None

    def draw(self):
        x0 = BORDER + self.x * CELL
        y0 = BORDER + self.y * CELL
        x1 = BORDER + (self.x + self.w) * CELL
        y1 = BORDER + (self.y + self.h) * CELL

        # fill
        if self.rect_id is None:
            self.rect_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, fill=self.color, outline=""
            )
        else:
            self.canvas.coords(self.rect_id, x0, y0, x1, y1)

        # border
        if self.border_id is None:
            self.border_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, outline="black", width=4
            )
        else:
            self.canvas.coords(self.border_id, x0, y0, x1, y1)

    def contains_point(self, px, py):
        x0 = BORDER + self.x * CELL
        y0 = BORDER + self.y * CELL
        x1 = BORDER + (self.x + self.w) * CELL
        y1 = BORDER + (self.y + self.h) * CELL
        return x0 <= px <= x1 and y0 <= py <= y1


class PuzzleGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Sliding Rectangle Puzzle  (S = auto solve)")

        width = BORDER * 2 + COLS * CELL
        height = BORDER * 2 + ROWS * CELL
        self.canvas = tk.Canvas(root, width=width, height=height, bg="white")
        self.canvas.pack()

        self.blocks = [Block(self.canvas, b) for b in BLOCKS_SETUP]
        self.main_index = next(
            i for i, b in enumerate(BLOCKS_SETUP) if b.get("name") == "main"
        )
        self.main_block = self.blocks[self.main_index]

        self.selected = None
        self.start_mouse = (0, 0)
        self.start_pos = (0, 0)

        self.solution_moves = []

        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<Key-s>", self.on_solve_key)

        self.redraw()

    # ---------- drawing ---------------------------------------------------

    def redraw(self):
        self.canvas.delete("border")

        x0, y0 = BORDER, BORDER
        x1, y1 = BORDER + COLS * CELL, BORDER + ROWS * CELL

        # outer borders
        self.canvas.create_line(x0, y0, x0, y1, width=6, tags="border")
        self.canvas.create_line(x0, y0, x1, y0, width=6, tags="border")
        self.canvas.create_line(x1, y0, x1, y1, width=6, tags="border")

        # bottom border with exit gap
        exit_start = BORDER + EXIT_COL * CELL
        exit_end = BORDER + (EXIT_COL + EXIT_WIDTH) * CELL
        self.canvas.create_line(x0, y1, exit_start, y1, width=6, tags="border")
        self.canvas.create_line(exit_end, y1, x1, y1, width=6, tags="border")

        for b in self.blocks:
            b.draw()

    # ---------- mouse input ----------------------------------------------

    def on_press(self, event):
        for b in reversed(self.blocks):
            if b.contains_point(event.x, event.y):
                self.selected = b
                self.start_mouse = (event.x, event.y)
                self.start_pos = (b.x, b.y)
                break

    def on_release(self, event):
        if not self.selected:
            return

        dx = event.x - self.start_mouse[0]
        dy = event.y - self.start_mouse[1]

        step_x = int(round(dx / CELL))
        step_y = int(round(dy / CELL))

        if abs(step_x) > abs(step_y):
            step_y = 0
            step_x = max(-1, min(1, step_x))
        else:
            step_x = 0
            step_y = max(-1, min(1, step_y))

        new_x = self.start_pos[0] + step_x
        new_y = self.start_pos[1] + step_y

        if self.can_move(self.selected, new_x, new_y):
            self.selected.x = new_x
            self.selected.y = new_y
            self.selected.draw()
            self.check_win()

        self.selected = None

    # ---------- movement rules -------------------------------------------

    def can_move(self, block, new_x, new_y):
        if new_x < 0 or new_y < 0:
            return False
        if new_x + block.w > COLS or new_y + block.h > ROWS:
            return False

        for other in self.blocks:
            if other is block:
                continue
            if self.overlap(
                new_x, new_y, block.w, block.h,
                other.x, other.y, other.w, other.h
            ):
                return False
        return True

    @staticmethod
    def overlap(x1, y1, w1, h1, x2, y2, w2, h2):
        return not (
            x1 + w1 <= x2 or
            x2 + w2 <= x1 or
            y1 + h1 <= y2 or
            y2 + h2 <= y1
        )

    # ---------- win check -------------------------------------------------

    def check_win(self):
        b = self.main_block
        if (
            b.y + b.h == ROWS and
            EXIT_COL <= b.x and
            b.x + b.w <= EXIT_COL + EXIT_WIDTH
        ):
            messagebox.showinfo("You win!", "You slid the big block out!")
            self.reset()

    def reset(self):
        for data, block in zip(BLOCKS_SETUP, self.blocks):
            block.x = data["x"]
            block.y = data["y"]
        self.redraw()

    # ---------- state helpers for solver ---------------------------------

    def get_state(self):
        # state = positions of all blocks
        return tuple((b.x, b.y) for b in self.blocks)

    def set_state(self, state):
        for (x, y), b in zip(state, self.blocks):
            b.x, b.y = x, y
            b.draw()

    # ---------- solver interface -----------------------------------------

    def on_solve_key(self, event=None):
        # compute solution via BFS
        moves = self.solve_bfs()
        if not moves:
            messagebox.showinfo("Solver", "No solution found.")
            return

        self.solution_moves = moves
        self.animate_next_move()

    def animate_next_move(self):
        if not self.solution_moves:
            self.check_win()
            return

        i, dx, dy = self.solution_moves.pop(0)
        b = self.blocks[i]
        b.x += dx
        b.y += dy
        b.draw()
        self.root.after(250, self.animate_next_move)

    # ---------- BFS solver -----------------------------------------------

    def solve_bfs(self):
        """
        Returns a list of moves: each move is (block_index, dx, dy)
        with dx/dy in {-1, 0, +1}.
        """
        sizes = [(b.w, b.h) for b in self.blocks]
        start = self.get_state()

        def is_goal(state):
            mx, my = state[self.main_index]
            mw, mh = sizes[self.main_index]
            return (
                my + mh == ROWS and
                EXIT_COL <= mx and
                mx + mw <= EXIT_COL + EXIT_WIDTH
            )

        def neighbors(state):
            # create occupancy grid for this state
            for idx, (x, y) in enumerate(state):
                w, h = sizes[idx]
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if nx < 0 or ny < 0 or nx + w > COLS or ny + h > ROWS:
                        continue

                    # build grid without block idx
                    grid = [[None] * COLS for _ in range(ROWS)]
                    for j, (bx, by) in enumerate(state):
                        if j == idx:
                            continue
                        bw, bh = sizes[j]
                        for xx in range(bx, bx + bw):
                            for yy in range(by, by + bh):
                                grid[yy][xx] = j

                    # check collision of moved block
                    blocked = False
                    for xx in range(nx, nx + w):
                        for yy in range(ny, ny + h):
                            if grid[yy][xx] is not None:
                                blocked = True
                                break
                        if blocked:
                            break
                    if blocked:
                        continue

                    new_state = list(state)
                    new_state[idx] = (nx, ny)
                    yield tuple(new_state), (idx, dx, dy)

        if is_goal(start):
            return []

        q = deque([start])
        parent = {start: None}
        move_for = {}

        while q:
            state = q.popleft()
            for new_state, move in neighbors(state):
                if new_state in parent:
                    continue
                parent[new_state] = state
                move_for[new_state] = move
                if is_goal(new_state):
                    # reconstruct path
                    path = []
                    s = new_state
                    while parent[s] is not None:
                        path.append(move_for[s])
                        s = parent[s]
                    path.reverse()
                    return path
                q.append(new_state)

        return []  # no solution


# --- main ----------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    PuzzleGame(root)
    root.mainloop()

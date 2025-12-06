import tkinter as tk
from tkinter import messagebox

# --- board configuration -------------------------------------------------

CELL = 100          # size of one grid cell in pixels
COLS, ROWS = 4, 4   # grid size
BORDER = 20         # margin around the board (pixels)

# Blocks are defined on an abstract grid.
BLOCKS_SETUP = [
    {"name": "main", "x": 0, "y": 0, "w": 2, "h": 2, "color": "red"},
    {"x": 2, "y": 0, "w": 2, "h": 1, "color": "red"},
    {"x": 2, "y": 1, "w": 1, "h": 1, "color": "red"},
    {"x": 3, "y": 1, "w": 1, "h": 1, "color": "red"},
    {"x": 0, "y": 2, "w": 2, "h": 1, "color": "red"},
    {"x": 0, "y": 3, "w": 2, "h": 1, "color": "red"},
    {"x": 2, "y": 2, "w": 1, "h": 1, "color": "red"},
    {"x": 3, "y": 2, "w": 1, "h": 1, "color": "red"},
]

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

        # block fill
        if self.rect_id is None:
            self.rect_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, fill=self.color, outline=""
            )
        else:
            self.canvas.coords(self.rect_id, x0, y0, x1, y1)

        # block border
        if self.border_id is None:
            self.border_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, outline="black", width=4
            )
        else:
            self.canvas.coords(self.border_id, x0, y0, x1, y1)


class PuzzleGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Sliding Rectangle Puzzle")

        width = BORDER * 2 + COLS * CELL
        height = BORDER * 2 + ROWS * CELL
        self.canvas = tk.Canvas(root, width=width, height=height, bg="white")
        self.canvas.pack()

        self.blocks = [Block(self.canvas, b) for b in BLOCKS_SETUP]
        self.main_block = next(b for b in self.blocks if b.name == "main")

        self.selected = None
        self.start_mouse = (0, 0)
        self.start_pos = (0, 0)

        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        self.redraw()

    # ---------- drawing ---------------------------------------------------

    def redraw(self):
        self.canvas.delete("border")

        x0, y0 = BORDER, BORDER
        x1, y1 = BORDER + COLS * CELL, BORDER + ROWS * CELL

        # left border
        self.canvas.create_line(x0, y0, x0, y1, width=6, tags="border")
        # top border
        self.canvas.create_line(x0, y0, x1, y0, width=6, tags="border")
        # right border
        self.canvas.create_line(x1, y0, x1, y1, width=6, tags="border")

        # bottom border but with gap
        exit_start = BORDER + EXIT_COL * CELL
        exit_end = BORDER + (EXIT_COL + EXIT_WIDTH) * CELL
        self.canvas.create_line(x0, y1, exit_start, y1, width=6, tags="border")
        self.canvas.create_line(exit_end, y1, x1, y1, width=6, tags="border")

        for b in self.blocks:
            b.draw()

    # ---------- input handling -------------------------------------------

    def on_press(self, event):
        for b in reversed(self.blocks):
            if b.x <= (event.x - BORDER) / CELL <= b.x + b.w and \
               b.y <= (event.y - BORDER) / CELL <= b.y + b.h:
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

    # ---------- win condition --------------------------------------------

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


# --- main ----------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    PuzzleGame(root)
    root.mainloop()

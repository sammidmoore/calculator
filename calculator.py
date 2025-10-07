# calculator.py
# A clean, dark-mode Tkinter calculator with mouse + keyboard support
# No external libraries required.

import tkinter as tk
from tkinter import ttk
import ast
import operator

# ---------- safe evaluation (no eval()) ----------
# allow only numbers, + - * / // % **, parentheses, unary +/-, and decimals
_ALLOWED_NODES = {
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant, ast.Load,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow, ast.FloorDiv,
    ast.UAdd, ast.USub, ast.Tuple, ast.List, ast.Call, ast.Name, ast.Attribute,
    ast.Expr, ast.Assign, ast.Store, ast.BitOr, ast.BitAnd, ast.BitXor,
    ast.MatMult, ast.LShift, ast.RShift, ast.Eq, ast.NotEq, ast.Gt, ast.GtE,
    ast.Lt, ast.LtE, ast.And, ast.Or, ast.Not, ast.Compare, ast.BoolOp
}
# We'll actually *restrict* further by only permitting: numbers, BinOp, UnaryOp, and these ops.
_ALLOWED_STRICT = {
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant, ast.Load,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow, ast.FloorDiv,
    ast.UAdd, ast.USub, ast.Tuple  # allows parentheses as grouping
}

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: lambda x: +x,
    ast.USub: lambda x: -x,
}

def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Num):  # Py<3.8
        return node.n
    if isinstance(node, ast.Constant):  # Py>=3.8
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers allowed.")
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.Tuple):
        # treat single (expr) parentheses like grouping
        if len(node.elts) == 1:
            return _eval_node(node.elts[0])
        raise ValueError("Invalid expression.")
    raise ValueError("Invalid or unsafe expression.")

def safe_eval(expr: str):
    # replace fancy unicode division signs, etc.
    expr = expr.replace("×", "*").replace("÷", "/")
    # Allow percentage like "50%" -> "50/100"
    # Replace occurrences of number% with (number/100)
    # Simple pass: convert trailing %s
    import re
    expr = re.sub(r'(\d+(\.\d+)?)%', r'(\1/100)', expr)

    tree = ast.parse(expr, mode="eval")
    # ensure only allowed strict nodes appear
    for node in ast.walk(tree):
        if type(node) not in _ALLOWED_STRICT:
            raise ValueError("Unsupported syntax.")
    return _eval_node(tree)

# ---------- GUI ----------
class Calculator(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.expr_var = tk.StringVar(value="")
        self.result_var = tk.StringVar(value="0")
        self._build_styles()
        self._build_ui()
        self._bind_keys()

    def _build_styles(self):
        self.master.title("Calculator")
        self.master.geometry("360x520")
        self.master.minsize(320, 480)

        # Dark theme
        style = ttk.Style(self.master)
        try:
            # On Windows 11 / macOS, "clam" tends to style best
            style.theme_use("clam")
        except:
            pass

        bg = "#0f1115"
        panel = "#171a21"
        fg = "#e6e6e6"
        accent = "#3b82f6"
        btn = "#222733"
        btn_hover = "#2a3040"

        self.master.configure(bg=bg)
        style.configure("TFrame", background=bg)
        style.configure("Panel.TFrame", background=panel)
        style.configure("Display.TLabel", background=panel, foreground=fg, font=("Segoe UI", 24))
        style.configure("Expr.TLabel", background=panel, foreground="#9aa4b2", font=("Segoe UI", 12))
        style.configure("Btn.TButton", background=btn, foreground=fg, font=("Segoe UI", 16), padding=10, borderwidth=0)
        style.map("Btn.TButton",
                  background=[("active", btn_hover)],
                  relief=[("pressed", "sunken")])
        style.configure("Accent.TButton", background=accent, foreground="white", font=("Segoe UI", 16), padding=10, borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#2563eb")])

        self.colors = {"bg": bg, "panel": panel, "fg": fg, "accent": accent, "btn": btn}

    def _build_ui(self):
        # Top display
        disp = ttk.Frame(self, style="Panel.TFrame", padding=12)
        disp.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)  # keypad grows

        expr_label = ttk.Label(disp, textvariable=self.expr_var, style="Expr.TLabel", anchor="e")
        expr_label.grid(row=0, column=0, sticky="ew")
        result_label = ttk.Label(disp, textvariable=self.result_var, style="Display.TLabel", anchor="e")
        result_label.grid(row=1, column=0, sticky="ew")
        disp.columnconfigure(0, weight=1)

        # Buttons
        grid = ttk.Frame(self, padding=(0, 12, 0, 0))
        grid.grid(row=1, column=0, sticky="nsew")
        for i in range(6):
            grid.rowconfigure(i, weight=1)
        for i in range(4):
            grid.columnconfigure(i, weight=1)

        buttons = [
            ("C", self.clear),      ("⌫", self.backspace), ("%", lambda: self.add("%")),      ("÷", lambda: self.add("÷")),
            ("7", lambda: self.add("7")), ("8", lambda: self.add("8")), ("9", lambda: self.add("9")), ("×", lambda: self.add("×")),
            ("4", lambda: self.add("4")), ("5", lambda: self.add("5")), ("6", lambda: self.add("6")), ("-", lambda: self.add("-")),
            ("1", lambda: self.add("1")), ("2", lambda: self.add("2")), ("3", lambda: self.add("3")), ("+", lambda: self.add("+")),
            ("(", lambda: self.add("(")), ("0", lambda: self.add("0")), (")", lambda: self.add(")")), ("=", self.equals),
        ]

        # build the grid
        r = 0
        c = 0
        for text, cmd in buttons:
            style = "Accent.TButton" if text == "=" else "Btn.TButton"
            b = ttk.Button(grid, text=text, style=style, command=cmd)
            b.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)
            c += 1
            if c > 3:
                c = 0
                r += 1

        self.pack(fill="both", expand=True)

    # ---------- actions ----------
    def add(self, s):
        self.expr_var.set(self.expr_var.get() + s)

    def clear(self):
        self.expr_var.set("")
        self.result_var.set("0")

    def backspace(self):
        self.expr_var.set(self.expr_var.get()[:-1])

    def equals(self, *_):
        expr = self.expr_var.get().strip()
        if not expr:
            return
        try:
            val = safe_eval(expr)
            # tidy result (e.g., 5.0 -> 5)
            if isinstance(val, float) and val.is_integer():
                val = int(val)
            self.result_var.set(str(val))
        except Exception as e:
            self.result_var.set("Error")

    # ---------- keyboard ----------
    def _bind_keys(self):
        allowed = "0123456789.+-*/()"
        # map keyboard / and * to ÷ and × visually
        self.master.bind("<Key>", lambda e: self._on_key(e, allowed))
        self.master.bind("<Return>", self.equals)
        self.master.bind("<KP_Enter>", self.equals)
        self.master.bind("<BackSpace>", lambda e: self.backspace())
        self.master.bind("<Escape>", lambda e: self.clear())

    def _on_key(self, event, allowed):
        ch = event.char
        if ch in allowed:
            vis = ch
            if ch == "/":
                vis = "÷"
            elif ch == "*":
                vis = "×"
            self.add(vis)

if __name__ == "__main__":
    root = tk.Tk()
    app = Calculator(root)
    root.mainloop()

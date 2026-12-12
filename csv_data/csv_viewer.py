import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
import csv
import io
import math
import sys


class CSVViewer:
    HEADER_HEIGHT = 80
    ROW_HEIGHT = 28
    DEFAULT_COLUMN_WIDTH = 150
    MIN_COLUMN_WIDTH = 45
    BUFFER_ROWS = 3

    def __init__(self, root):
        self.root = root
        self.root.title("CSV Viewer")
        self.root.geometry("1250x800")
        self.root.minsize(750, 450)

        self.headers = []
        self.original_data = []
        self.filtered_data = []
        self.filters = []

        self.column_widths = []
        self.column_offsets = []
        
        self.filter_values = ["<", "<=", "=", ">=", ">", "contains", "does not contain", "equals", "does not equal"]
        
        # Original column indices currently displayed.
        self.visible_columns = []
        self.highlighted_columns = set()
        self.header_buttons = []

        # (row, column) -> (rectangle_id, text_id)
        self.cell_items = {}

        # Rectangular selection, using filtered-data coordinates.
        self.selection_anchor = None
        self.selection_end = None

        self.selected_row = 0
        self.selected_col = 0

        self.resizing_col = None
        self.resize_start_x = 0
        self.resize_start_width = 0

        self.filter_window = None

        self.cell_font = tkfont.nametofont("TkDefaultFont").copy()
        self.cell_font.configure(size=10)

        self.setup_ui()
        self.root.after(0, self.maximize_window)
        
    def maximize_window(self):
        try:
            self.root.state("zoomed")
        except tk.TclError:
            # Fallback for window managers without zoomed state.
            self.root.geometry(
                f"{self.root.winfo_screenwidth()}x"
                f"{self.root.winfo_screenheight()}+0+0"
            )
    # ==================================================
    # UI
    # ==================================================

    def setup_ui(self):
        # Menu bar (replaces the old toolbar so it takes no vertical room).
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(
            label="Open CSV...",
            accelerator="Ctrl+O",
            command=self.open_csv
        )
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        self.root.bind("<Control-o>", lambda e: self.open_csv())
        self.root.bind("<Control-O>", lambda e: self.open_csv())

        # Top panel: filters on the left, hidden columns on the right.
        top_panel = ttk.Frame(self.root)
        top_panel.pack(fill="x", padx=8, pady=(6, 0))

        # Global filter controls.
        filter_frame = ttk.LabelFrame(
            top_panel,
            text="All filters (combined with AND)",
            padding=8
        )
        filter_frame.pack(side="left", fill="y")

        controls = ttk.Frame(filter_frame)
        controls.pack(fill="x")

        self.global_column = tk.StringVar()
        self.global_operator = tk.StringVar(value="=")
        self.global_value = tk.StringVar()

        ttk.Label(controls, text="Column:").pack(side="left")

        self.global_column_combo = ttk.Combobox(
            controls,
            textvariable=self.global_column,
            state="readonly",
            width=18
        )
        self.global_column_combo.pack(side="left", padx=5)

        ttk.Label(controls, text="Operator:").pack(side="left")

        ttk.Combobox(
            controls,
            textvariable=self.global_operator,
            values=self.filter_values,
            state="readonly",
            width=14
        ).pack(side="left", padx=5)

        ttk.Label(controls, text="Value:").pack(side="left")

        self.global_value_entry = ttk.Entry(
            controls,
            textvariable=self.global_value,
            width=22
        )
        self.global_value_entry.pack(side="left", padx=5)
        self.global_value_entry.bind(
            "<Return>", lambda e: self.add_global_filter()
        )

        ttk.Button(
            controls,
            text="Add Filter",
            command=self.add_global_filter
        ).pack(side="left", padx=5)

        ttk.Button(
            controls,
            text="Clear All",
            command=self.clear_filters
        ).pack(side="left", padx=5)

        # Editable list of active filters: one row per filter with an
        # operator selector, a value entry (Enter applies) and Remove.
        style = ttk.Style(self.root)
        style.configure("Pending.TEntry", fieldbackground="#fef3c7")

        list_container = ttk.Frame(filter_frame)
        list_container.pack(fill="both", expand=True, pady=(8, 0))

        (
            self.filter_canvas,
            self.filter_list_frame,
            self._filter_wheel
        ) = self.make_scrollable_list(list_container)

        self.refresh_filter_list()

        self.build_columns_panel(top_panel)

        # Cell value: between the top panel and the table.
        value_frame = ttk.Frame(self.root)
        value_frame.pack(fill="x", padx=8, pady=(6, 0))

        ttk.Label(value_frame, text="Cell value:").pack(side="left")

        self.preview_var = tk.StringVar()
        self.preview_entry = tk.Entry(
            value_frame,
            textvariable=self.preview_var,
            state="readonly",
            readonlybackground="white",
            relief="solid",
            bd=1
        )
        self.preview_entry.pack(
            side="left", fill="x", expand=True, padx=(6, 0)
        )

        # Footer: file name, selection, cell value and row counts.
        footer = ttk.Frame(self.root, padding=(8, 2, 8, 4))
        footer.pack(side="bottom", fill="x")
        ttk.Separator(self.root, orient="horizontal").pack(
            side="bottom", fill="x"
        )

        self.file_label = ttk.Label(footer, text="No file loaded")
        self.file_label.pack(side="left")

        ttk.Separator(footer, orient="vertical").pack(
            side="left", fill="y", padx=8
        )

        self.cell_address = tk.StringVar(value="No cell selected")
        ttk.Label(
            footer,
            textvariable=self.cell_address,
            font=("TkDefaultFont", 9, "bold")
        ).pack(side="left")

        self.stats_label = ttk.Label(
            footer,
            text="Total rows: 0  |  Columns: 0  |  Visible rows: 0"
        )
        self.stats_label.pack(side="right")

        ttk.Separator(footer, orient="vertical").pack(
            side="right", fill="y", padx=8
        )

        # Table.
        table_frame = ttk.Frame(self.root)
        table_frame.pack(
            fill="both", expand=True, padx=8, pady=8
        )

        self.header_canvas = tk.Canvas(
            table_frame,
            height=self.HEADER_HEIGHT,
            background="#e2e8f0",
            highlightthickness=0
        )
        self.header_canvas.grid(
            row=0, column=0, sticky="ew"
        )

        self.canvas = tk.Canvas(
            table_frame,
            background="white",
            highlightthickness=0,
            # One scroll "unit" = one table row.
            yscrollincrement=self.ROW_HEIGHT
        )
        self.canvas.grid(
            row=1, column=0, sticky="nsew"
        )

        self.v_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.scroll_y
        )
        self.v_scroll.grid(
            row=1, column=1, sticky="ns"
        )

        self.h_scroll = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.scroll_x
        )
        self.h_scroll.grid(
            row=2, column=0, sticky="ew"
        )

        table_frame.rowconfigure(1, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.canvas.configure(
            yscrollcommand=self.on_y_scroll,
            xscrollcommand=self.on_x_scroll
        )

        self.canvas.bind(
            "<Configure>", self.on_canvas_resize
        )

        # Mouse selection.
        self.canvas.bind(
            "<Button-1>", self.on_cell_click
        )
        self.canvas.bind(
            "<B1-Motion>", self.on_cell_drag
        )

        # Header interactions.
        self.header_canvas.bind(
            "<Button-1>", self.on_header_click
        )
        self.header_canvas.bind(
            "<B1-Motion>", self.on_header_drag
        )
        self.header_canvas.bind(
            "<ButtonRelease-1>", self.on_header_release
        )
        self.header_canvas.bind(
            "<Motion>", self.on_header_motion
        )

        # Mouse wheel scrolling (Windows/macOS use <MouseWheel>,
        # Linux/X11 uses Button-4/5). Shift+wheel scrolls horizontally.
        for widget in (self.canvas, self.header_canvas):
            self.bind_wheel(widget, self.on_mousewheel)
            widget.bind("<Shift-MouseWheel>", self.on_shift_mousewheel)
            widget.bind("<Shift-Button-4>", self.on_shift_mousewheel)
            widget.bind("<Shift-Button-5>", self.on_shift_mousewheel)

        # Keyboard navigation and clipboard.
        self.root.bind("<Control-c>", self.copy_selection)
        self.root.bind("<Control-C>", self.copy_selection)

        for key in ("Up", "Down", "Left", "Right"):
            self.root.bind(
                f"<{key}>", self.move_selection
            )

        self.root.bind(
            "<Shift-Up>", self.move_selection
        )
        self.root.bind(
            "<Shift-Down>", self.move_selection
        )
        self.root.bind(
            "<Shift-Left>", self.move_selection
        )
        self.root.bind(
            "<Shift-Right>", self.move_selection
        )

        # PageUp / PageDown move by one table height.
        for key in ("Prior", "Next"):
            self.root.bind(f"<{key}>", self.move_selection)
            self.root.bind(f"<Shift-{key}>", self.move_selection)

    def focus_in_text_input(self):
        """True when keyboard focus is in an entry or combobox, so table
        shortcuts should leave the key to that widget."""
        try:
            widget = self.root.focus_get()
        except (KeyError, tk.TclError):
            return False
        return isinstance(widget, (tk.Entry, ttk.Entry))

    LIST_HEIGHT = 92

    def make_scrollable_list(self, container):
        """Create a vertically scrollable frame inside container.

        Returns (canvas, inner_frame, wheel_handler); bind the wheel
        handler on rows added to inner_frame so they scroll too.
        """
        canvas = tk.Canvas(
            container,
            height=self.LIST_HEIGHT,
            highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=canvas.yview
        )
        inner = ttk.Frame(canvas)

        inner.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(window, width=e.width)
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Mouse wheel scrolling (Windows/macOS and X11).
        def wheel(event):
            if event.num == 4:
                step = -1
            elif event.num == 5:
                step = 1
            else:
                step = int(-event.delta / 120) or (-1 if event.delta > 0 else 1)
            canvas.yview_scroll(step, "units")
            return "break"

        for widget in (canvas, inner):
            self.bind_wheel(widget, wheel)

        return canvas, inner, wheel

    @staticmethod
    def bind_wheel(widget, handler):
        widget.bind("<MouseWheel>", handler)
        widget.bind("<Button-4>", handler)
        widget.bind("<Button-5>", handler)



    # ==================================================
    # Column hiding
    # ==================================================

    def build_columns_panel(self, parent):
        columns_frame = ttk.LabelFrame(
            parent,
            text="Hidden columns",
            padding=8
        )
        columns_frame.pack(
            side="left", fill="both", expand=True, padx=(8, 0)
        )

        buttons = ttk.Frame(columns_frame)
        buttons.pack(fill="x")

        self.hidden_count_label = ttk.Label(buttons, text="None hidden")
        self.hidden_count_label.pack(side="left")

        ttk.Button(
            buttons,
            text="Unhide All",
            command=self.unhide_all_columns
        ).pack(side="right")

        ttk.Button(
            buttons,
            text="Hide All",
            command=self.hide_all_columns
        ).pack(side="right", padx=5)

        # Scrollable list of hidden columns, one Unhide button each.
        container = ttk.Frame(columns_frame)
        container.pack(fill="both", expand=True, pady=(8, 0))

        (
            self.hidden_canvas,
            self.hidden_list_frame,
            self._hidden_wheel
        ) = self.make_scrollable_list(container)

        self.refresh_hidden_columns_list()

    def column_has_filter(self, column):
        return any(f["index"] == column for f in self.filters)

    def refresh_hidden_columns_list(self):
        for child in self.hidden_list_frame.winfo_children():
            child.destroy()

        hidden = [
            i for i in range(len(self.headers))
            if i not in self.visible_columns
        ]

        if hidden:
            self.hidden_count_label.config(
                text=f"{len(hidden)} of {len(self.headers)} hidden"
            )
        else:
            self.hidden_count_label.config(text="None hidden")

        for col in hidden:
            row = ttk.Frame(self.hidden_list_frame)
            row.pack(fill="x", pady=1)

            label = ttk.Label(
                row,
                text=f"{self.headers[col]}  ({self.column_name(col)})"
            )
            label.pack(side="left")

            ttk.Button(
                row,
                text="Unhide",
                width=7,
                command=lambda c=col: self.unhide_column(c)
            ).pack(side="right", padx=(0, 4))

            for widget in (row, label):
                self.bind_wheel(widget, self._hidden_wheel)

        self.hidden_canvas.yview_moveto(0)

    def set_visible_columns(self, columns):
        """Apply a new set of visible columns and refresh everything."""
        # Columns with filters must always stay visible.
        columns = set(columns) | {f["index"] for f in self.filters}
        self.visible_columns = sorted(columns)

        if self.visible_columns and (
            self.selected_col not in self.visible_columns
            or self.selection_anchor is None
            or self.selection_anchor[1] not in self.visible_columns
        ):
            if self.selected_col not in self.visible_columns:
                self.selected_col = self.visible_columns[0]
            cell = (self.selected_row, self.selected_col)
            self.selection_anchor = cell if self.filtered_data else None
            self.selection_end = cell if self.filtered_data else None

        self.update_column_offsets()
        self.redraw_after_resize()
        self.update_selection_info()
        self.refresh_hidden_columns_list()

    def hide_column(self, column):
        if column not in self.visible_columns:
            return

        if self.column_has_filter(column):
            messagebox.showinfo(
                "Column has filters",
                "Columns with filters cannot be hidden.",
                parent=self.root
            )
            return

        self.set_visible_columns(
            c for c in self.visible_columns if c != column
        )

    def unhide_column(self, column):
        self.set_visible_columns(self.visible_columns + [column])

    def hide_all_columns(self):
        if not self.headers:
            return
        # set_visible_columns keeps filtered columns visible.
        self.set_visible_columns([])

    def unhide_all_columns(self):
        if not self.headers:
            return
        self.set_visible_columns(range(len(self.headers)))

    # ==================================================
    # CSV loading
    # ==================================================

    def open_csv(self, path=None):
        if not path:
            path = filedialog.askopenfilename(
                filetypes=[
                    ("CSV files", "*.csv"),
                    ("All files", "*.*")
                ]
            )

        if not path:
            return

        try:
            with open(
                path,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                sample = file.read(8192)
                file.seek(0)

                try:
                    dialect = csv.Sniffer().sniff(sample)
                except csv.Error:
                    dialect = csv.excel

                reader = csv.reader(file, dialect)
                rows = list(reader)

            if not rows:
                messagebox.showwarning(
                    "Empty CSV", "The CSV file is empty."
                )
                return

            self.headers = rows[0]

            if not self.headers:
                messagebox.showwarning(
                    "Invalid CSV", "No column headers found."
                )
                return

            self.original_data = [
                (row + [""] * len(self.headers))[:len(self.headers)]
                for row in rows[1:]
                if row
            ]

            self.column_widths = [
                self.DEFAULT_COLUMN_WIDTH
                for _ in self.headers
            ]
            self.visible_columns = list(range(len(self.headers)))
            self.highlighted_columns.clear()

            self.filters.clear()
            self.refresh_filter_list()

            self.global_column_combo["values"] = self.headers
            self.global_column.set(self.headers[0])

            self.file_label.config(
                text=path.replace("\\", "/").split("/")[-1]
            )

            self.selection_anchor = None
            self.selection_end = None

            self.update_column_offsets()
            self.refresh_hidden_columns_list()
            self.apply_filters()

        except Exception as error:
            messagebox.showerror("CSV Error", str(error))

    # ==================================================
    # Column geometry
    # ==================================================


    def update_column_offsets(self):
        # Hidden columns have no screen position.
        self.column_offsets = [None] * len(self.headers)

        x = 0

        for col in self.visible_columns:
            self.column_offsets[col] = x
            x += self.column_widths[col]


    def total_width(self):
        return sum(
            self.column_widths[col]
            for col in self.visible_columns
        )


    def total_height(self):
        return len(self.filtered_data) * self.ROW_HEIGHT


    def column_at_x(self, x):
        for col in self.visible_columns:
            offset = self.column_offsets[col]
            width = self.column_widths[col]

            if offset <= x < offset + width:
                return col

        return None


    # ==================================================
    # Filtering
    # ==================================================

    @staticmethod
    def to_number(value):
        try:
            number = float(value.strip())

            if not math.isfinite(number):
                return None

            return number
        except (ValueError, AttributeError):
            return None

    def compare(self, actual, operator, expected):
        if operator == "contains":
            return expected in actual
        if operator == "does not contain":
            return expected not in actual
        if operator == "equals":
            return actual == expected
        if operator == "does not equal":
            return actual != expected

        a_num = self.to_number(actual)
        b_num = self.to_number(expected)

        if a_num is not None and b_num is not None:
            a, b = a_num, b_num
        else:
            a = actual.strip().casefold()
            b = expected.strip().casefold()

        if operator == "<":
            return a < b
        if operator == "<=":
            return a <= b
        if operator == "=":
            return a == b
        if operator == ">":
            return a > b
        if operator == ">=":
            return a >= b

        return False


    def add_global_filter(self):
        if not self.headers:
            messagebox.showwarning(
                "No CSV loaded",
                "Please open a CSV file before adding a filter.",
                parent=self.root
            )
            return

        column = self.global_column.get()
        operator = self.global_operator.get()
        value = self.global_value.get()

        if column not in self.headers:
            messagebox.showwarning(
                "Invalid column",
                "Please select a valid column.",
                parent=self.root
            )
            return

        if operator not in self.filter_values:
            messagebox.showwarning(
                "Invalid operator",
                "Please select a valid comparison operator.",
                parent=self.root
            )
            return

        if value == "":
            messagebox.showwarning(
                "Missing value",
                "Please enter a filter value.",
                parent=self.root
            )
            self.global_value_entry.focus_set()
            return

        self.add_filter(
            self.headers.index(column),
            operator,
            value
        )

        self.global_value.set("")


    def add_filter(self, column_index, operator, value):
        if not self.headers:
            return False

        if not 0 <= column_index < len(self.headers):
            return False

        if operator not in self.filter_values:
            return False

        if value == "":
            return False

        self.filters.append({
            "index": column_index,
            "column": self.headers[column_index],
            "operator": operator,
            "value": value
        })

        if column_index not in self.visible_columns:
            self.visible_columns = sorted(
                self.visible_columns + [column_index]
            )
            self.refresh_hidden_columns_list()

        self.refresh_filter_list()
        self.apply_filters()

        return True

    def remove_filter(self, flt):
        if flt in self.filters:
            self.filters.remove(flt)

        self.refresh_filter_list()
        self.apply_filters()

    def update_filter(self, flt, operator=None, value=None, widget=None):
        """Change the operator and/or value of an existing filter."""
        if flt not in self.filters:
            return

        if value is not None and value == "":
            messagebox.showwarning(
                "Missing value",
                "The filter value cannot be empty.",
                parent=self.root
            )
            if widget is not None:
                widget.focus_set()
            return

        if operator is not None and operator in self.filter_values:
            flt["operator"] = operator
        if value is not None:
            flt["value"] = value

        if widget is not None:
            widget.configure(style="TEntry")

        # The row widgets already show the new state; just re-filter.
        self.apply_filters()

    def clear_filters(self):
        self.filters.clear()
        self.refresh_filter_list()
        self.apply_filters()

    def refresh_filter_list(self):
        for child in self.filter_list_frame.winfo_children():
            child.destroy()

        if not self.filters:
            empty = ttk.Label(
                self.filter_list_frame,
                text="No filters",
                foreground="#64748b"
            )
            empty.pack(anchor="w")
            self.bind_wheel(empty, self._filter_wheel)

        for f in self.filters:
            row = ttk.Frame(self.filter_list_frame)
            row.pack(fill="x", pady=1)

            label = ttk.Label(
                row,
                text=f'{f["column"]}  ({self.column_name(f["index"])})',
                width=22,
                anchor="w"
            )
            label.pack(side="left")

            operator_var = tk.StringVar(value=f["operator"])
            operator_combo = ttk.Combobox(
                row,
                textvariable=operator_var,
                values=self.filter_values,
                state="readonly",
                width=14
            )
            operator_combo.pack(side="left", padx=5)
            operator_combo.bind(
                "<<ComboboxSelected>>",
                lambda e, flt=f, var=operator_var:
                    self.update_filter(flt, operator=var.get())
            )

            value_var = tk.StringVar(value=f["value"])
            value_entry = ttk.Entry(
                row,
                textvariable=value_var,
                width=22
            )
            value_entry.pack(side="left", padx=5, fill="x", expand=True)

            # Tint the entry while it holds an unapplied edit.
            def mark_pending(*_, flt=f, var=value_var, entry=value_entry):
                pending = var.get() != flt["value"]
                entry.configure(style="Pending.TEntry" if pending else "TEntry")

            def revert(event, flt=f, var=value_var):
                var.set(flt["value"])
                return "break"

            value_var.trace_add("write", mark_pending)
            value_entry.bind(
                "<Return>",
                lambda e, flt=f, var=value_var, entry=value_entry:
                    self.update_filter(flt, value=var.get(), widget=entry)
            )
            value_entry.bind("<Escape>", revert)

            ttk.Button(
                row,
                text="Remove",
                width=7,
                command=lambda flt=f: self.remove_filter(flt)
            ).pack(side="right", padx=(0, 4))

            for widget in (row, label):
                self.bind_wheel(widget, self._filter_wheel)

        self.filter_canvas.yview_moveto(0)

    def apply_filters(self):
        result = []

        for row in self.original_data:
            if all(
                self.compare(
                    row[f["index"]],
                    f["operator"],
                    f["value"]
                )
                for f in self.filters
            ):
                result.append(row)

        self.filtered_data = result

        first_col = self.visible_columns[0] if self.visible_columns else 0
        self.selected_row = 0
        self.selected_col = first_col
        self.selection_anchor = (0, first_col) if result else None
        self.selection_end = (0, first_col) if result else None

        self.update_stats()
        self.update_table()

    # ==================================================
    # Add-filter dialog (column header button)
    # ==================================================

    def open_add_filter_dialog(self, column_index):
        if self.filter_window and self.filter_window.winfo_exists():
            self.filter_window.destroy()

        window = tk.Toplevel(self.root)
        self.filter_window = window

        window.title(f"Add filter: {self.headers[column_index]}")
        window.transient(self.root)
        window.resizable(False, False)

        frame = ttk.Frame(window, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Column:").grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        ttk.Label(
            frame,
            text=(
                f"{self.headers[column_index]}  "
                f"({self.column_name(column_index)})"
            ),
            font=("TkDefaultFont", 10, "bold")
        ).grid(row=0, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Operator:").grid(
            row=1, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        operator_var = tk.StringVar(value="=")
        ttk.Combobox(
            frame,
            textvariable=operator_var,
            values=self.filter_values,
            state="readonly",
            width=16
        ).grid(row=1, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Value:").grid(
            row=2, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        value_var = tk.StringVar()
        value_entry = ttk.Entry(frame, textvariable=value_var, width=30)
        value_entry.grid(row=2, column=1, sticky="ew", pady=5)

        frame.columnconfigure(1, weight=1)

        def add():
            if value_var.get() == "":
                messagebox.showwarning(
                    "Missing value",
                    "Please enter a filter value.",
                    parent=window
                )
                value_entry.focus_set()
                return

            if self.add_filter(
                column_index, operator_var.get(), value_var.get()
            ):
                window.destroy()

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=3, column=0, columnspan=2, sticky="e", pady=(12, 0)
        )
        ttk.Button(
            buttons, text="Cancel", command=window.destroy
        ).pack(side="right")
        ttk.Button(
            buttons, text="Add filter", command=add
        ).pack(side="right", padx=(0, 8))

        value_entry.bind("<Return>", lambda e: add())
        window.bind("<Escape>", lambda e: window.destroy())

        window.lift()
        value_entry.focus_set()

    # ==================================================
    # Selection information
    # ==================================================

    @staticmethod
    def column_name(index):
        """Convert zero-based column index to Excel-style letters."""
        result = ""
        index += 1

        while index:
            index, remainder = divmod(index - 1, 26)
            result = chr(65 + remainder) + result

        return result

    def selection_bounds(self):
        if self.selection_anchor is None or self.selection_end is None:
            return None

        r1, c1 = self.selection_anchor
        r2, c2 = self.selection_end

        return (
            min(r1, r2),
            min(c1, c2),
            max(r1, r2),
            max(c1, c2)
        )

    def update_stats(self):
        self.stats_label.config(
            text=(
                f"Total rows: {len(self.original_data):,}  |  "
                f"Columns: {len(self.headers):,}  |  "
                f"Visible rows: {len(self.filtered_data):,}"
            )
        )

    def update_selection_info(self):
        if not self.filtered_data or self.selection_end is None:
            self.cell_address.set("No cell selected")
            self.preview_var.set("")
            return

        r1, c1, r2, c2 = self.selection_bounds()

        if r1 == r2 and c1 == c2:
            address = (
                f"{self.column_name(c1)}{r1 + 1}"
            )
        else:
            address = (
                f"{self.column_name(c1)}{r1 + 1}:"
                f"{self.column_name(c2)}{r2 + 1}"
            )

        self.cell_address.set(
            f"Selected: {address}  "
            f"({r2-r1+1} rows × {c2-c1+1} columns)"
        )

        # Preview the active cell (selection end).
        self.preview_var.set(
            self.filtered_data[
                self.selected_row
            ][self.selected_col]
        )

    # ==================================================
    # Virtualized table rendering
    # ==================================================

    def update_table(self):
        self.cell_items.clear()
        self.canvas.delete("all")

        self.update_column_offsets()

        self.canvas.configure(
            scrollregion=(
                0, 0,
                max(self.total_width(), 1),
                max(self.total_height(), 1)
            )
        )

        self.header_canvas.configure(
            scrollregion=(
                0, 0,
                max(self.total_width(), 1),
                self.HEADER_HEIGHT
            )
        )

        self.draw_headers()

        self.canvas.yview_moveto(0)
        self.canvas.xview_moveto(0)

        self.render_visible_rows()
        self.update_selection_info()


    def draw_headers(self):
        # Header buttons are embedded Tk widgets, so destroy the old ones
        # before rebuilding the horizontally scrollable header.
        for button in self.header_buttons:
            button.destroy()
        self.header_buttons.clear()
        self.header_canvas.delete("all")

        for col in self.visible_columns:
            header = self.headers[col]
            x = self.column_offsets[col]
            width = self.column_widths[col]
            highlighted = col in self.highlighted_columns

            self.header_canvas.create_rectangle(
                x, 0,
                x + width, self.HEADER_HEIGHT,
                fill="#fef3c7" if highlighted else "#e2e8f0",
                outline="#f59e0b" if highlighted else "#cbd5e1"
            )

            self.header_canvas.create_text(
                x + 8,
                11,
                text=str(header),
                anchor="w",
                font=("TkDefaultFont", 9, "bold"),
                fill="#1e293b"
            )

            button_width = max(28, width - 12)
            has_filter = self.column_has_filter(col)

            filter_text = "Add filter" if width >= 75 else "+F"
            if has_filter:
                filter_text += " ●"
                filter_style = ("#f59e0b", "#422006")
            else:
                filter_style = ("#ffffff", "#334155")

            if highlighted:
                highlight_text = "Unhighlight" if width >= 105 else "✓"
                highlight_style = ("#f59e0b", "#422006")
            else:
                highlight_text = "Highlight" if width >= 85 else "+"
                highlight_style = ("#ffffff", "#334155")

            hide_text = "Hide" if width >= 60 else "×"

            buttons = [
                (filter_text, filter_style,
                 lambda column=col: self.open_add_filter_dialog(column),
                 "normal"),
                (highlight_text, highlight_style,
                 lambda column=col: self.toggle_column_highlight(column),
                 "normal"),
                # Columns with filters can never be hidden.
                (hide_text, ("#ffffff", "#334155"),
                 lambda column=col: self.hide_column(column),
                 "disabled" if has_filter else "normal"),
            ]

            for i, (text, (bg, fg), command, state) in enumerate(buttons):
                button = tk.Button(
                    self.header_canvas,
                    text=text,
                    command=command,
                    state=state,
                    font=("TkDefaultFont", 7),
                    padx=1,
                    pady=0,
                    bd=1,
                    relief="raised",
                    bg=bg,
                    fg=fg,
                    activebackground="#fde68a",
                    activeforeground="#422006",
                    cursor="hand2" if state == "normal" else ""
                )
                self.header_buttons.append(button)

                self.header_canvas.create_window(
                    x + width / 2,
                    31 + i * 20,
                    window=button,
                    width=button_width,
                    height=18
                )

    def toggle_column_highlight(self, column):
        if column in self.highlighted_columns:
            self.highlighted_columns.remove(column)
        else:
            self.highlighted_columns.add(column)

        # Refresh visible cells and the header button state.
        self.refresh_selection_styles()
        self.draw_headers()


    def visible_row_range(self):
        if not self.filtered_data:
            return 0, 0

        top = self.canvas.canvasy(0)
        bottom = top + self.canvas.winfo_height()

        first = max(
            0,
            int(top // self.ROW_HEIGHT) - self.BUFFER_ROWS
        )

        last = min(
            len(self.filtered_data),
            int(bottom // self.ROW_HEIGHT) + self.BUFFER_ROWS + 1
        )

        return first, last

    def is_cell_selected(self, row, col):
        bounds = self.selection_bounds()

        if bounds is None:
            return False

        r1, c1, r2, c2 = bounds

        return r1 <= row <= r2 and c1 <= col <= c2

    def display_text(self, value, max_width):
        """Truncate text to fit inside the cell."""
        value = str(value).replace("\n", " ").replace("\r", " ")

        if self.cell_font.measure(value) <= max_width:
            return value

        ellipsis = "…"

        if self.cell_font.measure(ellipsis) > max_width:
            return ""

        # Binary search for the longest fitting prefix.
        low = 0
        high = len(value)

        while low < high:
            mid = (low + high + 1) // 2

            candidate = value[:mid] + ellipsis

            if self.cell_font.measure(candidate) <= max_width:
                low = mid
            else:
                high = mid - 1

        return value[:low] + ellipsis

    def create_cell(self, row, col, value):
        x = self.column_offsets[col]
        y = row * self.ROW_HEIGHT
        width = self.column_widths[col]

        selected = self.is_cell_selected(row, col)

        if selected:
            bg = "#bfdbfe"
            outline = "#2563eb"
            border_width = 2
        elif col in self.highlighted_columns:
            bg = "#fef3c7"
            outline = "#fcd34d"
            border_width = 1
        else:
            bg = "#ffffff" if row % 2 == 0 else "#f8fafc"
            outline = "#e2e8f0"
            border_width = 1

        rect = self.canvas.create_rectangle(
            x, y,
            x + width, y + self.ROW_HEIGHT,
            fill=bg,
            outline=outline,
            width=border_width
        )

        # Never allow text to extend outside the cell.
        display = self.display_text(value, width - 20)

        text = self.canvas.create_text(
            x + 10,
            y + self.ROW_HEIGHT / 2,
            text=display,
            anchor="w",
            font=self.cell_font,
            fill="#1e293b"
        )

        self.cell_items[(row, col)] = (rect, text)

    def render_visible_rows(self):
        if not self.headers:
            return

        first, last = self.visible_row_range()

        visible_rows = set(range(first, last))

        existing_rows = {
            row for row, col in self.cell_items
        }

        # Remove cells belonging to rows outside the viewport.
        for row in existing_rows - visible_rows:
            for col in range(len(self.headers)):
                items = self.cell_items.pop((row, col), None)

                if items:
                    self.canvas.delete(items[0])
                    self.canvas.delete(items[1])
        # Remove cells belonging to columns that are now hidden.
        for key in list(self.cell_items):
            if key[1] not in self.visible_columns:
                items = self.cell_items.pop(key)
                self.canvas.delete(items[0])
                self.canvas.delete(items[1])
                
        for row_index in range(first, last):
            row = self.filtered_data[row_index]

            for col_index in self.visible_columns:
                key = (row_index, col_index)

                if key not in self.cell_items:
                    self.create_cell(
                        row_index,
                        col_index,
                        row[col_index]
                    )

    # ==================================================
    # Incremental selection styling
    # ==================================================

    def update_cell_style(self, row, col):
        items = self.cell_items.get((row, col))

        if not items:
            return

        rect, text = items
        selected = self.is_cell_selected(row, col)

        if selected:
            self.canvas.itemconfigure(
                rect,
                fill="#bfdbfe",
                outline="#2563eb",
                width=2
            )
        else:
            if col in self.highlighted_columns:
                bg = "#fef3c7"
                outline = "#fcd34d"
            else:
                bg = "#ffffff" if row % 2 == 0 else "#f8fafc"
                outline = "#e2e8f0"

            self.canvas.itemconfigure(
                rect,
                fill=bg,
                outline=outline,
                width=1
            )

    def refresh_selection_styles(self):
        # Only visit cells already rendered in the viewport.
        for row, col in list(self.cell_items.keys()):
            self.update_cell_style(row, col)

    def set_selection(self, anchor, end):
        old_anchor = self.selection_anchor
        old_end = self.selection_end

        self.selection_anchor = anchor
        self.selection_end = end

        self.selected_row, self.selected_col = end

        self.refresh_selection_styles()
        self.scroll_to_selection()
        self.render_visible_rows()

        # Refresh after scrolling has rendered any new cells.
        self.refresh_selection_styles()
        self.update_selection_info()

    # ==================================================
    # Mouse selection and dragging
    # ==================================================

    def cell_at_event(self, event):
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)

        row = int(y // self.ROW_HEIGHT)
        col = self.column_at_x(x)

        if (
            col is None
            or row < 0
            or row >= len(self.filtered_data)
        ):
            return None

        return row, col

    def on_cell_click(self, event):
        cell = self.cell_at_event(event)

        if cell is None:
            return

        row, col = cell

        if event.state & 0x0001 and self.selection_anchor is not None:
            # Shift-click extends the existing selection.
            anchor = self.selection_anchor
        else:
            anchor = (row, col)

        self.set_selection(anchor, (row, col))
        self.canvas.focus_set()

    def on_cell_drag(self, event):
        if self.selection_anchor is None:
            return

        # Clamp drag coordinates to the grid edges.
        x = max(0, self.canvas.canvasx(event.x))
        y = max(0, self.canvas.canvasy(event.y))

        row = int(y // self.ROW_HEIGHT)
        row = max(0, min(row, len(self.filtered_data) - 1))

        col = self.column_at_x(x)

        if col is None:
            if not self.visible_columns:
                return
            # Past the right edge: clamp to the last visible column.
            col = self.visible_columns[-1]

        self.set_selection(
            self.selection_anchor,
            (row, col)
        )

    # ==================================================
    # Keyboard navigation
    # ==================================================


    def move_selection(self, event):
        # Let entries/comboboxes (e.g. filter values) handle their own keys.
        if self.focus_in_text_input():
            return None

        if not self.filtered_data or not self.visible_columns:
            return "break"

        row = self.selected_row
        col = self.selected_col

        try:
            visible_index = self.visible_columns.index(col)
        except ValueError:
            visible_index = 0

        if event.keysym == "Up":
            row -= 1

        elif event.keysym == "Down":
            row += 1

        elif event.keysym == "Left":
            visible_index -= 1

        elif event.keysym == "Right":
            visible_index += 1

        elif event.keysym in ("Prior", "Next"):
            page = max(1, self.canvas.winfo_height() // self.ROW_HEIGHT)
            row += -page if event.keysym == "Prior" else page

        row = max(0, min(row, len(self.filtered_data) - 1))

        if event.keysym in ("Prior", "Next"):
            # Scroll the view by the same amount so the active cell keeps
            # its position on screen (Tk clamps at the ends).
            top = self.canvas.canvasy(0)
            delta = (row - self.selected_row) * self.ROW_HEIGHT
            self.canvas.yview_moveto(
                (top + delta) / max(self.total_height(), 1)
            )

        visible_index = max(
            0,
            min(visible_index, len(self.visible_columns) - 1)
        )

        col = self.visible_columns[visible_index]

        if event.state & 0x0001:
            anchor = self.selection_anchor or (
                self.selected_row, self.selected_col
            )
        else:
            anchor = (row, col)

        self.set_selection(anchor, (row, col))

        return "break"


    # ==================================================
    # CSV clipboard
    # ==================================================

    def copy_selection(self, event=None):
        # Ctrl+C inside an entry copies that entry's text instead.
        if self.focus_in_text_input():
            return None

        if not self.filtered_data or not self.headers:
            return "break"

        bounds = self.selection_bounds()

        if bounds is None:
            return "break"

        r1, c1, r2, c2 = bounds

        output = io.StringIO(newline="")
        writer = csv.writer(
            output,
            lineterminator="\n"
        )

        for row_index in range(r1, r2 + 1):
            values = [
                self.filtered_data[row_index][col]
                for col in self.visible_columns
                if c1 <= col <= c2
            ]

            writer.writerow(values)

        csv_text = output.getvalue()
        #when only one row is selected, no line break is copied
        if r1 == r2:
            csv_text = csv_text.rstrip("\r\n")
            
        self.root.clipboard_clear()
        self.root.clipboard_append(csv_text)

        return "break"

    # ==================================================
    # Scrolling
    # ==================================================

    def scroll_y(self, *args):
        self.canvas.yview(*args)
        self.render_visible_rows()

    def scroll_x(self, *args):
        self.canvas.xview(*args)

    def on_y_scroll(self, first, last):
        self.v_scroll.set(first, last)
        self.render_visible_rows()

    def on_x_scroll(self, first, last):
        self.h_scroll.set(first, last)
        self.header_canvas.xview_moveto(first)

    def on_canvas_resize(self, event):
        self.render_visible_rows()

    WHEEL_ROWS = 3

    @staticmethod
    def wheel_direction(event):
        """Return -1 (up/left) or 1 (down/right) for a wheel event."""
        if event.num == 4:
            return -1
        if event.num == 5:
            return 1
        return -1 if event.delta > 0 else 1

    def on_mousewheel(self, event):
        if not self.filtered_data:
            return "break"
        self.canvas.yview_scroll(
            self.wheel_direction(event) * self.WHEEL_ROWS,
            "units"
        )
        self.render_visible_rows()
        return "break"

    def on_shift_mousewheel(self, event):
        if not self.filtered_data:
            return "break"
        self.canvas.xview_scroll(
            self.wheel_direction(event) * 3,
            "units"
        )
        return "break"

    def scroll_to_selection(self):
        if (
            not self.filtered_data
            or self.column_offsets[self.selected_col] is None
        ):
            return

        x = self.column_offsets[self.selected_col]
        width = self.column_widths[self.selected_col]

        y = self.selected_row * self.ROW_HEIGHT
        height = self.ROW_HEIGHT

        left = self.canvas.canvasx(0)
        right = left + self.canvas.winfo_width()

        top = self.canvas.canvasy(0)
        bottom = top + self.canvas.winfo_height()

        if x < left:
            self.canvas.xview_moveto(
                x / max(self.total_width(), 1)
            )
        elif x + width > right:
            self.canvas.xview_moveto(
                max(0, x + width - self.canvas.winfo_width())
                / max(self.total_width(), 1)
            )

        if y < top:
            self.canvas.yview_moveto(
                y / max(self.total_height(), 1)
            )
        elif y + height > bottom:
            self.canvas.yview_moveto(
                max(0, y + height - self.canvas.winfo_height())
                / max(self.total_height(), 1)
            )

    # ==================================================
    # Header clicks and resizing
    # ==================================================

    def header_boundary_at(self, x):
        for col in self.visible_columns:
            boundary = (
                self.column_offsets[col]
                + self.column_widths[col]
            )

            if abs(x - boundary) <= 5:
                return col

        return None

    def on_header_motion(self, event):
        x = self.header_canvas.canvasx(event.x)

        if self.header_boundary_at(x) is not None:
            self.header_canvas.configure(
                cursor="sb_h_double_arrow"
            )
        else:
            self.header_canvas.configure(cursor="")

    def on_header_click(self, event):
        x = self.header_canvas.canvasx(event.x)

        col = self.header_boundary_at(x)

        if col is not None:
            self.resizing_col = col
            self.resize_start_x = x
            self.resize_start_width = self.column_widths[col]
            return



    def on_header_drag(self, event):
        if self.resizing_col is None:
            return

        x = self.header_canvas.canvasx(event.x)
        delta = x - self.resize_start_x

        self.column_widths[self.resizing_col] = max(
            self.MIN_COLUMN_WIDTH,
            self.resize_start_width + delta
        )

        self.redraw_after_resize()

    def on_header_release(self, event):
        self.resizing_col = None

    def redraw_after_resize(self):
        # Resizing changes geometry, so visible cells are recreated.
        self.cell_items.clear()
        self.canvas.delete("all")

        self.update_column_offsets()

        self.canvas.configure(
            scrollregion=(
                0, 0,
                max(self.total_width(), 1),
                max(self.total_height(), 1)
            )
        )

        self.header_canvas.configure(
            scrollregion=(
                0, 0,
                max(self.total_width(), 1),
                self.HEADER_HEIGHT
            )
        )

        self.draw_headers()
        self.render_visible_rows()



if __name__ == "__main__":
    # className sets WM_CLASS; it must match StartupWMClass in the
    # .desktop file so the desktop shows that file's icon.
    root = tk.Tk(className="Csvviewer")
    app_icon = tk.PhotoImage(
        file="/home/haih/.local/share/icons/csv-viewer.png"
    )

    root.iconphoto(True, app_icon)

    app = CSVViewer(root)

    # Open CSV passed as command-line argument.
    if len(sys.argv) > 1:
        root.after(100, lambda: app.open_csv(sys.argv[1]))

    root.mainloop()

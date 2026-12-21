"""
app.py
Desktop GUI (Tkinter) for Global Fuel Price Terminal (KRW).
Styled to match the dark financial dashboard UI of streamlit_app.py.
Reuses config.py, collector.py, and processor.py.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from config import (
    COUNTRIES, FUEL_TYPES, ATTRIBUTION_TEXT, ATTRIBUTION_URL, APP_TITLE
)
from collector import (
    fetch_all_fuel_prices, fetch_eur_to_krw_rate, extract_country_prices
)
from processor import save_prices, get_prices

# ============================================================
# Color Palette (matches streamlit_app.py)
# ============================================================
BG_DARK = "#0b0f17"
BG_PANEL = "#111827"
BG_STRIP = "#0f172a"
BORDER = "#1f2937"
FG_PRIMARY = "#f9fafb"
FG_SECONDARY = "#9ca3af"
FG_MUTED = "#6b7280"
ACCENT_GREEN = "#34d399"
ACCENT_BTN = "#10b981"
ACCENT_RED = "#f87171"
HIGHLIGHT_BG = "#064e3b"
HIGHLIGHT_FG = "#a7f3d0"
HIGH_BG = "#7f1d1d"
HIGH_FG = "#fecaca"

FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_H2 = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 8)
FONT_MONO = ("Consolas", 11, "bold")
FONT_HERO = ("Segoe UI", 30, "bold")


class FuelTerminalApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1320x860")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(1150, 740)

        self.fuel_label_var = tk.StringVar(value="Gasoline")
        self.sort_var = tk.StringVar(value="Price (KRW)")
        self.asc_var = tk.BooleanVar(value=True)
        self.search_var = tk.StringVar(value="")
        self.quick_filter_var = tk.StringVar(value="All Countries")

        self._configure_styles()
        self._build_ui()
        self._initial_load()

    # --------------------------------------------------------
    # ttk Styling
    # --------------------------------------------------------
    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("Dark.TFrame", background=BG_DARK)
        style.configure("Panel.TFrame", background=BG_PANEL)

        style.configure("Dark.TLabel", background=BG_DARK, foreground=FG_PRIMARY, font=FONT_BODY)
        style.configure("Muted.TLabel", background=BG_DARK, foreground=FG_MUTED, font=FONT_SMALL)

        style.configure(
            "Sidebar.TCombobox",
            fieldbackground=BG_PANEL,
            background=BG_PANEL,
            foreground=FG_PRIMARY,
            arrowcolor=FG_PRIMARY,
            bordercolor=BORDER,
        )

        style.configure(
            "Dark.TRadiobutton",
            background=BG_PANEL,
            foreground=FG_PRIMARY,
            font=FONT_BODY,
            indicatorcolor=BG_DARK,
        )
        style.map("Dark.TRadiobutton", background=[("active", BG_PANEL)])

        style.configure(
            "Dark.TCheckbutton",
            background=BG_PANEL,
            foreground=FG_PRIMARY,
            font=FONT_BODY,
        )
        style.map("Dark.TCheckbutton", background=[("active", BG_PANEL)])

        style.configure(
            "Treeview",
            background=BG_PANEL,
            foreground=FG_PRIMARY,
            fieldbackground=BG_PANEL,
            rowheight=28,
            font=FONT_BODY,
            bordercolor=BORDER,
        )
        style.configure(
            "Treeview.Heading",
            background=BG_STRIP,
            foreground=FG_SECONDARY,
            font=FONT_SMALL,
            relief="flat",
        )
        style.map("Treeview", background=[("selected", HIGHLIGHT_BG)], foreground=[("selected", HIGHLIGHT_FG)])

    # --------------------------------------------------------
    # UI Construction
    # --------------------------------------------------------
    def _build_ui(self) -> None:
        # ---- Top Ticker Strip ----
        self.ticker_frame = tk.Frame(
            self.root, bg=BG_STRIP, height=64,
            highlightbackground=BORDER, highlightthickness=1
        )
        self.ticker_frame.pack(fill=tk.X, padx=12, pady=(10, 6))
        self.ticker_frame.pack_propagate(False)

        # ---- Main Split ----
        main_frame = tk.Frame(self.root, bg=BG_DARK)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        self._build_sidebar(main_frame)

        content = tk.Frame(main_frame, bg=BG_DARK)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))

        self._build_hero(content)
        self._build_kpis(content)

        mid_frame = tk.Frame(content, bg=BG_DARK)
        mid_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 6))

        self._build_chart(mid_frame)
        self._build_table(mid_frame)

        self._build_inspector(content)

        footer = tk.Label(
            self.root,
            text=f"{ATTRIBUTION_TEXT} — {ATTRIBUTION_URL}  |  Converted EUR → KRW  |  Country-level weekly averages",
            bg=BG_DARK,
            fg=FG_MUTED,
            font=FONT_SMALL,
        )
        footer.pack(fill=tk.X, pady=(0, 6))

    def _build_sidebar(self, parent: tk.Frame) -> None:
        sidebar = tk.Frame(
            parent, bg=BG_PANEL, width=265,
            highlightbackground=BORDER, highlightthickness=1
        )
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🛢️ Fuel Terminal (KRW)", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2).pack(
            anchor="w", padx=16, pady=(14, 6)
        )
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        # Fuel Type
        tk.Label(sidebar, text="FUEL TYPE", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(6, 2)
        )
        fuel_combo = ttk.Combobox(
            sidebar,
            textvariable=self.fuel_label_var,
            values=list(FUEL_TYPES.keys()),
            state="readonly",
            style="Sidebar.TCombobox",
        )
        fuel_combo.pack(fill=tk.X, padx=16, pady=(0, 8))
        fuel_combo.bind("<<ComboboxSelected>>", lambda e: self._reload_view())

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        # Search
        tk.Label(sidebar, text="SEARCH COUNTRY / REGION", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(6, 2)
        )
        search_entry = tk.Entry(
            sidebar,
            textvariable=self.search_var,
            bg=BG_STRIP,
            fg=FG_PRIMARY,
            insertbackground=FG_PRIMARY,
            relief="flat",
            font=FONT_BODY,
        )
        search_entry.pack(fill=tk.X, padx=16, pady=(0, 6), ipady=4)
        self.search_var.trace_add("write", lambda *_: self._reload_view())

        # Quick filter
        tk.Label(sidebar, text="QUICK FILTER", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(4, 2)
        )
        quick_combo = ttk.Combobox(
            sidebar,
            textvariable=self.quick_filter_var,
            values=[
                "All Countries",
                "Top 5 Cheapest",
                "Top 5 Most Expensive",
                "Europe Only",
                "Asia Only",
            ],
            state="readonly",
            style="Sidebar.TCombobox",
        )
        quick_combo.pack(fill=tk.X, padx=16, pady=(0, 8))
        quick_combo.bind("<<ComboboxSelected>>", lambda e: self._reload_view())

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        # Sort
        tk.Label(sidebar, text="SORT BY", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(6, 2)
        )
        for option in ["Price (KRW)", "Country Name", "Region"]:
            ttk.Radiobutton(
                sidebar,
                text=option,
                value=option,
                variable=self.sort_var,
                command=self._reload_view,
                style="Dark.TRadiobutton",
            ).pack(anchor="w", padx=20, pady=1)

        ttk.Checkbutton(
            sidebar,
            text="Ascending",
            variable=self.asc_var,
            command=self._reload_view,
            style="Dark.TCheckbutton",
        ).pack(anchor="w", padx=20, pady=(6, 8))

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        fetch_btn = tk.Button(
            sidebar,
            text="🔄 Fetch Latest Data",
            bg=ACCENT_BTN,
            fg=BG_DARK,
            activebackground=ACCENT_GREEN,
            activeforeground=BG_DARK,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            command=self._fetch_latest,
        )
        fetch_btn.pack(fill=tk.X, padx=16, pady=10, ipady=5)

        tk.Label(
            sidebar,
            text="Data: OpenVan.camp\n(CC BY 4.0)",
            bg=BG_PANEL,
            fg=FG_MUTED,
            font=FONT_SMALL,
            justify=tk.LEFT,
        ).pack(side=tk.BOTTOM, anchor="w", padx=16, pady=10)

    def _build_hero(self, parent: tk.Frame) -> None:
        self.hero_frame = tk.Frame(
            parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1
        )
        self.hero_frame.pack(fill=tk.X, pady=(0, 6))

        self.hero_label = tk.Label(
            self.hero_frame, text="GASOLINE — FILTERED AVERAGE",
            bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL, anchor="w"
        )
        self.hero_label.pack(fill=tk.X, padx=20, pady=(10, 2))

        price_row = tk.Frame(self.hero_frame, bg=BG_PANEL)
        price_row.pack(fill=tk.X, padx=20)

        self.hero_price = tk.Label(
            price_row, text="₩0", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_HERO
        )
        self.hero_price.pack(side=tk.LEFT)

        self.hero_unit = tk.Label(
            price_row, text="/ liter", bg=BG_PANEL, fg=ACCENT_GREEN, font=("Segoe UI", 12, "bold")
        )
        self.hero_unit.pack(side=tk.LEFT, padx=(8, 0), pady=(10, 0))

        self.hero_sub = tk.Label(
            self.hero_frame,
            text="Lowest: —  ·  Highest: —  ·  Spread: —",
            bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL, anchor="w"
        )
        self.hero_sub.pack(fill=tk.X, padx=20, pady=(2, 10))

    def _build_kpis(self, parent: tk.Frame) -> None:
        kpi_row = tk.Frame(parent, bg=BG_DARK)
        kpi_row.pack(fill=tk.X, pady=(0, 6))

        self.kpi_labels = {}
        cards = [
            ("countries", "COUNTRIES SHOWN", "0", "of 0 total", FG_PRIMARY),
            ("lowest", "LOWEST PRICE", "₩0", "—", ACCENT_GREEN),
            ("highest", "HIGHEST PRICE", "₩0", "—", ACCENT_RED),
            ("average", "AVERAGE PRICE", "₩0", "per liter", FG_PRIMARY),
            ("spread", "PRICE SPREAD", "₩0", "Max − Min", FG_PRIMARY),
        ]

        for idx, (key, title, val, sub, color) in enumerate(cards):
            card = tk.Frame(kpi_row, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if idx == 0 else 6, 0))

            tk.Label(card, text=title, bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
                anchor="w", padx=12, pady=(8, 2)
            )
            val_lbl = tk.Label(card, text=val, bg=BG_PANEL, fg=color, font=("Segoe UI", 15, "bold"))
            val_lbl.pack(anchor="w", padx=12)

            sub_lbl = tk.Label(card, text=sub, bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL)
            sub_lbl.pack(anchor="w", padx=12, pady=(0, 8))

            self.kpi_labels[key] = (val_lbl, sub_lbl)

    def _build_chart(self, parent: tk.Frame) -> None:
        chart_card = tk.Frame(
            parent, bg=BG_PANEL, width=420,
            highlightbackground=BORDER, highlightthickness=1
        )
        chart_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        chart_card.pack_propagate(False)

        tk.Label(
            chart_card, text="📊 Price Comparison (KRW/L)",
            bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2
        ).pack(anchor="w", padx=14, pady=(10, 4))

        self.chart_canvas = tk.Canvas(chart_card, bg=BG_PANEL, highlightthickness=0)
        self.chart_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.chart_canvas.bind("<Configure>", lambda e: self._draw_chart())

    def _build_table(self, parent: tk.Frame) -> None:
        table_card = tk.Frame(
            parent, bg=BG_PANEL,
            highlightbackground=BORDER, highlightthickness=1
        )
        table_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.table_title = tk.Label(
            table_card, text="📋 Ranked Prices",
            bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2
        )
        self.table_title.pack(anchor="w", padx=14, pady=(10, 4))

        tree_frame = tk.Frame(table_card, bg=BG_PANEL)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        cols = ("rank", "country", "price", "currency", "unit", "region")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        headings = {
            "rank": "#", "country": "Country", "price": "Price (KRW)",
            "currency": "Currency", "unit": "Unit", "region": "Region"
        }
        widths = {
            "rank": 34, "country": 135, "price": 100,
            "currency": 65, "unit": 50, "region": 105
        }
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(
                c,
                width=widths[c],
                anchor=tk.E if c == "price" else (tk.CENTER if c == "rank" else tk.W),
            )

        self.tree.tag_configure("cheapest", background=HIGHLIGHT_BG, foreground=HIGHLIGHT_FG)
        self.tree.tag_configure("priciest", background=HIGH_BG, foreground=HIGH_FG)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def _build_inspector(self, parent: tk.Frame) -> None:
        insp = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        insp.pack(fill=tk.X)

        tk.Label(insp, text="🔎 Country Inspector", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2).pack(
            anchor="w", padx=16, pady=(8, 2)
        )

        row = tk.Frame(insp, bg=BG_PANEL)
        row.pack(fill=tk.X, padx=16, pady=(0, 10))

        self.insp_country = tk.Label(row, text="—", bg=BG_PANEL, fg=FG_PRIMARY, font=("Segoe UI", 13, "bold"))
        self.insp_country.pack(side=tk.LEFT, padx=(0, 24))

        self.insp_meta = tk.Label(row, text="", bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_BODY)
        self.insp_meta.pack(side=tk.LEFT, padx=(0, 24))

        self.insp_price = tk.Label(row, text="", bg=BG_PANEL, fg=ACCENT_GREEN, font=("Segoe UI", 13, "bold"))
        self.insp_price.pack(side=tk.LEFT, padx=(0, 24))

        self.insp_rank = tk.Label(row, text="", bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_BODY)
        self.insp_rank.pack(side=tk.LEFT)

    # --------------------------------------------------------
    # Data Loading & Logic
    # --------------------------------------------------------
    def _initial_load(self) -> None:
        fuel_code = FUEL_TYPES[self.fuel_label_var.get()]
        cached = get_prices(fuel_type=fuel_code)
        if not cached:
            self._fetch_latest()
        else:
            self._reload_view()

    def _fetch_latest(self) -> None:
        fuel_label = self.fuel_label_var.get()
        fuel_code = FUEL_TYPES[fuel_label]
        self.root.config(cursor="watch")
        self.root.update()

        try:
            all_data = fetch_all_fuel_prices()
            eur_krw = fetch_eur_to_krw_rate()
            if all_data:
                codes = list(COUNTRIES.values())
                records = extract_country_prices(
                    all_data, codes, fuel_code, eur_to_krw=eur_krw
                )
                if records:
                    save_prices(records)
                else:
                    messagebox.showwarning("No Data", "No records returned.")
            else:
                messagebox.showerror("Fetch Failed", "Could not reach OpenVan.camp API.")
        finally:
            self.root.config(cursor="")
            self._reload_view()

    def _reload_view(self) -> None:
        fuel_label = self.fuel_label_var.get()
        fuel_code = FUEL_TYPES[fuel_label]

        sort_map = {
            "Price (KRW)": "price_krw",
            "Country Name": "country_name",
            "Region": "region",
        }
        sort_col = sort_map[self.sort_var.get()]
        ascending = self.asc_var.get()

        rows = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=ascending)

        # Plausible KRW/L range: 400 – 6000
        valid_all = [r for r in rows if 400 <= (r.get("price_krw") or 0) <= 6000]

        self._render_ticker()

        if not valid_all:
            self._clear_view()
            return

        # Apply search + quick filter
        q = self.search_var.get().strip().lower()
        filtered = valid_all
        if q:
            filtered = [
                r for r in filtered
                if q in r["country_name"].lower()
                or q in (r.get("region") or "").lower()
                or q in r["country_code"].lower()
            ]

        qf = self.quick_filter_var.get()
        if qf == "Top 5 Cheapest":
            filtered = sorted(filtered, key=lambda r: r["price_krw"])[:5]
        elif qf == "Top 5 Most Expensive":
            filtered = sorted(filtered, key=lambda r: r["price_krw"], reverse=True)[:5]
        elif qf == "Europe Only":
            filtered = [r for r in filtered if "europe" in (r.get("region") or "").lower()]
        elif qf == "Asia Only":
            filtered = [r for r in filtered if "asia" in (r.get("region") or "").lower()]

        # Re-apply chosen sort order on filtered result (for All Countries)
        if qf == "All Countries":
            if sort_col == "price_krw":
                filtered = sorted(filtered, key=lambda r: r["price_krw"], reverse=not ascending)
            elif sort_col == "country_name":
                filtered = sorted(filtered, key=lambda r: r["country_name"], reverse=not ascending)
            else:
                filtered = sorted(filtered, key=lambda r: r.get("region", ""), reverse=not ascending)

        if not filtered:
            self._clear_view()
            return

        self._render_hero(filtered, fuel_label, len(valid_all))
        self._render_kpis(filtered, len(valid_all))
        self._render_table(filtered)
        self._draw_chart(filtered)

    def _render_ticker(self) -> None:
        for w in self.ticker_frame.winfo_children():
            w.destroy()

        for fuel_label, fuel_code in FUEL_TYPES.items():
            rows = get_prices(fuel_type=fuel_code)
            prices = [r["price_krw"] for r in rows if 400 <= (r.get("price_krw") or 0) <= 6000]
            if not prices:
                continue
            avg = sum(prices) / len(prices)

            item = tk.Frame(self.ticker_frame, bg=BG_STRIP)
            item.pack(side=tk.LEFT, padx=12, pady=6)

            tk.Label(item, text=fuel_label.upper(), bg=BG_STRIP, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w")
            tk.Label(item, text=f"₩{avg:,.0f}", bg=BG_STRIP, fg=FG_PRIMARY, font=FONT_MONO).pack(anchor="w")
            tk.Label(item, text="avg KRW/L", bg=BG_STRIP, fg=ACCENT_GREEN, font=FONT_SMALL).pack(anchor="w")

    def _render_hero(self, filtered: list[dict], fuel_label: str, total_count: int) -> None:
        cheapest = min(filtered, key=lambda r: r["price_krw"])
        priciest = max(filtered, key=lambda r: r["price_krw"])
        avg_price = sum(r["price_krw"] for r in filtered) / len(filtered)
        spread = priciest["price_krw"] - cheapest["price_krw"]

        self.hero_label.config(
            text=f"{fuel_label.upper()} — FILTERED AVERAGE ({len(filtered)} of {total_count} countries)"
        )
        self.hero_price.config(text=f"₩{avg_price:,.0f}")
        self.hero_sub.config(
            text=(
                f"Lowest: {cheapest['country_name']} ₩{cheapest['price_krw']:,.0f}  ·  "
                f"Highest: {priciest['country_name']} ₩{priciest['price_krw']:,.0f}  ·  "
                f"Spread: ₩{spread:,.0f}"
            )
        )

    def _render_kpis(self, filtered: list[dict], total_count: int) -> None:
        cheapest = min(filtered, key=lambda r: r["price_krw"])
        priciest = max(filtered, key=lambda r: r["price_krw"])
        avg_price = sum(r["price_krw"] for r in filtered) / len(filtered)
        spread = priciest["price_krw"] - cheapest["price_krw"]

        self.kpi_labels["countries"][0].config(text=str(len(filtered)))
        self.kpi_labels["countries"][1].config(text=f"of {total_count} total")

        self.kpi_labels["lowest"][0].config(text=f"₩{cheapest['price_krw']:,.0f}")
        self.kpi_labels["lowest"][1].config(text=cheapest["country_name"])

        self.kpi_labels["highest"][0].config(text=f"₩{priciest['price_krw']:,.0f}")
        self.kpi_labels["highest"][1].config(text=priciest["country_name"])

        self.kpi_labels["average"][0].config(text=f"₩{avg_price:,.0f}")
        self.kpi_labels["spread"][0].config(text=f"₩{spread:,.0f}")

    def _render_table(self, filtered: list[dict]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.table_title.config(text=f"📋 Ranked Prices ({len(filtered)} countries)")

        min_p = min(r["price_krw"] for r in filtered)
        max_p = max(r["price_krw"] for r in filtered)

        for idx, r in enumerate(filtered, start=1):
            if r["price_krw"] == min_p:
                tags = ("cheapest",)
            elif r["price_krw"] == max_p:
                tags = ("priciest",)
            else:
                tags = ()

            self.tree.insert(
                "", tk.END,
                iid=f"{r['country_code']}_{idx}",
                values=(
                    idx,
                    r["country_name"],
                    f"₩{r['price_krw']:,.0f}",
                    r["currency"],
                    r["unit"],
                    r.get("region", ""),
                ),
                tags=tags,
            )

    def _draw_chart(self, filtered: list[dict] = None) -> None:
        self.chart_canvas.delete("all")
        if not filtered:
            return

        w = self.chart_canvas.winfo_width()
        h = self.chart_canvas.winfo_height()
        if w < 100 or h < 100:
            return

        # Limit bars to first 18 sorted countries so labels remain readable
        data = sorted(filtered, key=lambda r: r["price_krw"])[:18]
        max_val = max(r["price_krw"] for r in data) * 1.15
        pad_left, pad_right, pad_top, pad_bottom = 52, 14, 14, 48
        chart_w = w - pad_left - pad_right
        chart_h = h - pad_top - pad_bottom

        # Grid lines
        for i in range(5):
            y = pad_top + chart_h * (1 - i / 4)
            val = max_val * i / 4
            self.chart_canvas.create_line(
                pad_left, y, w - pad_right, y, fill=BORDER, dash=(2, 2)
            )
            self.chart_canvas.create_text(
                pad_left - 6, y, text=f"{val:,.0f}", anchor="e",
                fill=FG_MUTED, font=FONT_SMALL
            )

        n = len(data)
        if n == 0:
            return
        gap = 6
        bar_w = max(8, (chart_w - gap * (n - 1)) / n)
        min_p = min(r["price_krw"] for r in data)
        max_p = max(r["price_krw"] for r in data)

        for i, r in enumerate(data):
            x0 = pad_left + i * (bar_w + gap)
            x1 = x0 + bar_w
            bar_h = (r["price_krw"] / max_val) * chart_h if max_val else 0
            y0 = pad_top + chart_h - bar_h
            y1 = pad_top + chart_h

            if r["price_krw"] == min_p:
                color = ACCENT_GREEN
            elif r["price_krw"] == max_p:
                color = ACCENT_RED
            else:
                color = "#1f6f5c"

            self.chart_canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

            label = r["country_name"][:9]
            self.chart_canvas.create_text(
                x0 + bar_w / 2, y1 + 8,
                text=label, anchor="n", fill=FG_SECONDARY, font=FONT_SMALL, angle=38
            )

    def _clear_view(self) -> None:
        self.hero_label.config(text="NO DATA")
        self.hero_price.config(text="₩—")
        self.hero_sub.config(text="Adjust filters or click 'Fetch Latest Data' in the sidebar.")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.chart_canvas.delete("all")

    def _on_row_select(self, event=None) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        # Extract country code from iid "KR_1"
        code = sel[0].split("_")[0]
        fuel_code = FUEL_TYPES[self.fuel_label_var.get()]
        rows = get_prices(fuel_type=fuel_code)
        row = next((r for r in rows if r["country_code"] == code), None)
        if not row:
            return

        all_sorted = sorted(
            [r for r in rows if 400 <= (r.get("price_krw") or 0) <= 6000],
            key=lambda r: r["price_krw"]
        )
        rank_pos = next(
            (i + 1 for i, r in enumerate(all_sorted) if r["country_code"] == code), "—"
        )

        self.insp_country.config(text=row["country_name"])
        self.insp_meta.config(
            text=f"{row['country_code']} · {row.get('region', '')} · local {row['currency']}"
        )
        self.insp_price.config(
            text=f"₩{row['price_krw']:,.0f} / {row['unit']}"
        )
        self.insp_rank.config(text=f"Global rank: #{rank_pos}")


def main() -> None:
    root = tk.Tk()
    FuelTerminalApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
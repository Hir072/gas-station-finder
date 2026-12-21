"""
app.py
Desktop GUI (Tkinter) for OpenVan.camp Global Fuel Price Terminal.
Styled to match the dark financial dashboard UI of streamlit_app.py.
Reuses config.py, collector.py, and processor.py.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from config import (
    COUNTRIES, FUEL_TYPES, ATTRIBUTION_TEXT, ATTRIBUTION_URL, APP_TITLE
)
from collector import fetch_all_fuel_prices, extract_country_prices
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
        self.root.geometry("1280x820")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(1100, 700)

        self.fuel_label_var = tk.StringVar(value="Gasoline")
        self.sort_var = tk.StringVar(value="Price (EUR)")
        self.asc_var = tk.BooleanVar(value=True)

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
        self.ticker_frame = tk.Frame(self.root, bg=BG_STRIP, height=62, highlightbackground=BORDER, highlightthickness=1)
        self.ticker_frame.pack(fill=tk.X, padx=12, pady=(10, 6))
        self.ticker_frame.pack_propagate(False)

        # ---- Main Split: Sidebar + Content ----
        main_frame = tk.Frame(self.root, bg=BG_DARK)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 8))

        # Sidebar
        self._build_sidebar(main_frame)

        # Right Content Area
        content = tk.Frame(main_frame, bg=BG_DARK)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))

        # Hero Card
        self._build_hero(content)

        # KPI Row
        self._build_kpis(content)

        # Mid: Chart (left) + Table (right)
        mid_frame = tk.Frame(content, bg=BG_DARK)
        mid_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 6))

        self._build_chart(mid_frame)
        self._build_table(mid_frame)

        # Bottom: Country Inspector + Footer
        self._build_inspector(content)

        # Footer
        footer = tk.Label(
            self.root,
            text=f"{ATTRIBUTION_TEXT} — {ATTRIBUTION_URL}  |  Country-level weekly retail averages",
            bg=BG_DARK,
            fg=FG_MUTED,
            font=FONT_SMALL,
        )
        footer.pack(fill=tk.X, pady=(0, 6))

    def _build_sidebar(self, parent: tk.Frame) -> None:
        sidebar = tk.Frame(
            parent, bg=BG_PANEL, width=250,
            highlightbackground=BORDER, highlightthickness=1
        )
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🛢️ Fuel Terminal", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2).pack(
            anchor="w", padx=16, pady=(16, 8)
        )
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=6)

        tk.Label(sidebar, text="FUEL TYPE", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(8, 4)
        )
        fuel_combo = ttk.Combobox(
            sidebar,
            textvariable=self.fuel_label_var,
            values=list(FUEL_TYPES.keys()),
            state="readonly",
            style="Sidebar.TCombobox",
        )
        fuel_combo.pack(fill=tk.X, padx=16, pady=(0, 12))
        fuel_combo.bind("<<ComboboxSelected>>", lambda e: self._reload_view())

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=6)

        tk.Label(sidebar, text="SORT BY", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
            anchor="w", padx=16, pady=(8, 4)
        )
        for option in ["Price (EUR)", "Country Name", "Region"]:
            ttk.Radiobutton(
                sidebar,
                text=option,
                value=option,
                variable=self.sort_var,
                command=self._reload_view,
                style="Dark.TRadiobutton",
            ).pack(anchor="w", padx=20, pady=2)

        ttk.Checkbutton(
            sidebar,
            text="Ascending",
            variable=self.asc_var,
            command=self._reload_view,
            style="Dark.TCheckbutton",
        ).pack(anchor="w", padx=20, pady=(8, 12))

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=6)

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
        fetch_btn.pack(fill=tk.X, padx=16, pady=14, ipady=6)

        tk.Label(
            sidebar,
            text=f"Data: OpenVan.camp\n(CC BY 4.0)",
            bg=BG_PANEL,
            fg=FG_MUTED,
            font=FONT_SMALL,
            justify=tk.LEFT,
        ).pack(side=tk.BOTTOM, anchor="w", padx=16, pady=12)

    def _build_hero(self, parent: tk.Frame) -> None:
        self.hero_frame = tk.Frame(
            parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1
        )
        self.hero_frame.pack(fill=tk.X, pady=(0, 8))

        self.hero_label = tk.Label(
            self.hero_frame, text="GASOLINE — GLOBAL AVERAGE",
            bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL, anchor="w"
        )
        self.hero_label.pack(fill=tk.X, padx=20, pady=(14, 2))

        price_row = tk.Frame(self.hero_frame, bg=BG_PANEL)
        price_row.pack(fill=tk.X, padx=20)

        self.hero_price = tk.Label(
            price_row, text="€0.000", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_HERO
        )
        self.hero_price.pack(side=tk.LEFT)

        self.hero_unit = tk.Label(
            price_row, text="/ liter", bg=BG_PANEL, fg=ACCENT_GREEN, font=("Segoe UI", 12, "bold")
        )
        self.hero_unit.pack(side=tk.LEFT, padx=(8, 0), pady=(12, 0))

        self.hero_sub = tk.Label(
            self.hero_frame,
            text="Cheapest: —  ·  Spread: —  ·  Updated: —",
            bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL, anchor="w"
        )
        self.hero_sub.pack(fill=tk.X, padx=20, pady=(2, 14))

    def _build_kpis(self, parent: tk.Frame) -> None:
        kpi_row = tk.Frame(parent, bg=BG_DARK)
        kpi_row.pack(fill=tk.X, pady=(0, 8))

        self.kpi_labels = {}
        cards = [
            ("countries", "COUNTRIES TRACKED", "0", "Across 0 regions"),
            ("cheapest", "CHEAPEST COUNTRY", "€0.000", "—"),
            ("average", "AVERAGE PRICE", "€0.000", "per liter"),
            ("spread", "PRICE SPREAD", "€0.000", "Max − Min"),
        ]

        for idx, (key, title, val, sub) in enumerate(cards):
            card = tk.Frame(kpi_row, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if idx == 0 else 8, 0))

            tk.Label(card, text=title, bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(
                anchor="w", padx=14, pady=(10, 2)
            )
            val_lbl = tk.Label(card, text=val, bg=BG_PANEL, fg=FG_PRIMARY, font=("Segoe UI", 16, "bold"))
            val_lbl.pack(anchor="w", padx=14)

            sub_lbl = tk.Label(card, text=sub, bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL)
            sub_lbl.pack(anchor="w", padx=14, pady=(0, 10))

            self.kpi_labels[key] = (val_lbl, sub_lbl)

    def _build_chart(self, parent: tk.Frame) -> None:
        chart_card = tk.Frame(
            parent, bg=BG_PANEL, width=420,
            highlightbackground=BORDER, highlightthickness=1
        )
        chart_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        chart_card.pack_propagate(False)

        tk.Label(
            chart_card, text="📊 Price Comparison (EUR/L)",
            bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2
        ).pack(anchor="w", padx=16, pady=(12, 6))

        self.chart_canvas = tk.Canvas(chart_card, bg=BG_PANEL, highlightthickness=0)
        self.chart_canvas.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        self.chart_canvas.bind("<Configure>", lambda e: self._draw_chart())

    def _build_table(self, parent: tk.Frame) -> None:
        table_card = tk.Frame(
            parent, bg=BG_PANEL,
            highlightbackground=BORDER, highlightthickness=1
        )
        table_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        tk.Label(
            table_card, text="📋 Ranked Prices",
            bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2
        ).pack(anchor="w", padx=16, pady=(12, 6))

        tree_frame = tk.Frame(table_card, bg=BG_PANEL)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        cols = ("rank", "country", "price", "currency", "unit", "region")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        headings = {
            "rank": "#", "country": "Country", "price": "Price (EUR)",
            "currency": "Currency", "unit": "Unit", "region": "Region"
        }
        widths = {
            "rank": 36, "country": 130, "price": 90,
            "currency": 70, "unit": 55, "region": 110
        }
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(
                c,
                width=widths[c],
                anchor=tk.E if c == "price" else (tk.CENTER if c == "rank" else tk.W),
            )

        self.tree.tag_configure("cheapest", background=HIGHLIGHT_BG, foreground=HIGHLIGHT_FG)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def _build_inspector(self, parent: tk.Frame) -> None:
        insp = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        insp.pack(fill=tk.X)

        tk.Label(insp, text="🔎 Country Inspector", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2).pack(
            anchor="w", padx=16, pady=(10, 4)
        )

        row = tk.Frame(insp, bg=BG_PANEL)
        row.pack(fill=tk.X, padx=16, pady=(0, 12))

        self.insp_country = tk.Label(row, text="—", bg=BG_PANEL, fg=FG_PRIMARY, font=("Segoe UI", 13, "bold"))
        self.insp_country.pack(side=tk.LEFT, padx=(0, 24))

        self.insp_meta = tk.Label(row, text="", bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_BODY)
        self.insp_meta.pack(side=tk.LEFT, padx=(0, 24))

        self.insp_price = tk.Label(row, text="", bg=BG_PANEL, fg=ACCENT_GREEN, font=("Segoe UI", 13, "bold"))
        self.insp_price.pack(side=tk.LEFT)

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
            if all_data:
                codes = list(COUNTRIES.values())
                records = extract_country_prices(all_data, codes, fuel_code)
                if records:
                    save_prices(records)
                else:
                    messagebox.showwarning("No Data", "No records returned for the selected countries/fuel.")
            else:
                messagebox.showerror("Fetch Failed", "Could not reach OpenVan.camp API.")
        finally:
            self.root.config(cursor="")
            self._reload_view()

    def _reload_view(self) -> None:
        fuel_label = self.fuel_label_var.get()
        fuel_code = FUEL_TYPES[fuel_label]

        sort_map = {
            "Price (EUR)": "price_eur",
            "Country Name": "country_name",
            "Region": "region",
        }
        sort_col = sort_map[self.sort_var.get()]
        ascending = self.asc_var.get()

        rows = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=ascending)

        # Filter plausible EUR/L range
        valid = [r for r in rows if 0.3 <= (r.get("price_eur") or 0) <= 6.5]

        self._render_ticker()
        if not valid:
            self._clear_view()
            return

        self._render_hero(valid, fuel_label)
        self._render_kpis(valid)
        self._render_table(valid)
        self._draw_chart(valid)

    def _render_ticker(self) -> None:
        for w in self.ticker_frame.winfo_children():
            w.destroy()

        for fuel_label, fuel_code in FUEL_TYPES.items():
            rows = get_prices(fuel_type=fuel_code)
            prices = [r["price_eur"] for r in rows if 0.3 <= (r.get("price_eur") or 0) <= 6.5]
            if not prices:
                continue
            avg = sum(prices) / len(prices)

            item = tk.Frame(self.ticker_frame, bg=BG_STRIP)
            item.pack(side=tk.LEFT, padx=12, pady=8)

            tk.Label(item, text=fuel_label.upper(), bg=BG_STRIP, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w")
            tk.Label(item, text=f"€{avg:.3f}", bg=BG_STRIP, fg=FG_PRIMARY, font=FONT_MONO).pack(anchor="w")
            tk.Label(item, text="avg EUR/L", bg=BG_STRIP, fg=ACCENT_GREEN, font=FONT_SMALL).pack(anchor="w")

    def _render_hero(self, valid: list[dict], fuel_label: str) -> None:
        cheapest = min(valid, key=lambda r: r["price_eur"])
        avg_price = sum(r["price_eur"] for r in valid) / len(valid)
        spread = max(r["price_eur"] for r in valid) - cheapest["price_eur"]

        self.hero_label.config(text=f"{fuel_label.upper()} — GLOBAL AVERAGE")
        self.hero_price.config(text=f"€{avg_price:.3f}")
        self.hero_sub.config(
            text=(
                f"Cheapest: {cheapest['country_name']} at €{cheapest['price_eur']:.3f}  ·  "
                f"Spread: €{spread:.3f}  ·  "
                f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
        )

    def _render_kpis(self, valid: list[dict]) -> None:
        cheapest = min(valid, key=lambda r: r["price_eur"])
        avg_price = sum(r["price_eur"] for r in valid) / len(valid)
        spread = max(r["price_eur"] for r in valid) - cheapest["price_eur"]
        regions = len({r.get("region") for r in valid})

        self.kpi_labels["countries"][0].config(text=str(len(valid)))
        self.kpi_labels["countries"][1].config(text=f"Across {regions} regions")

        self.kpi_labels["cheapest"][0].config(text=f"€{cheapest['price_eur']:.3f}")
        self.kpi_labels["cheapest"][1].config(text=cheapest["country_name"])

        self.kpi_labels["average"][0].config(text=f"€{avg_price:.3f}")
        self.kpi_labels["spread"][0].config(text=f"€{spread:.3f}")

    def _render_table(self, valid: list[dict]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        min_price = min(r["price_eur"] for r in valid)

        for idx, r in enumerate(valid, start=1):
            tag = ("cheapest",) if r["price_eur"] == min_price else ()
            self.tree.insert(
                "", tk.END,
                iid=r["country_code"],
                values=(
                    idx,
                    r["country_name"],
                    f"€{r['price_eur']:.3f}",
                    r["currency"],
                    r["unit"],
                    r.get("region", ""),
                ),
                tags=tag,
            )

    def _draw_chart(self, valid: list[dict] = None) -> None:
        self.chart_canvas.delete("all")
        if not valid:
            return

        w = self.chart_canvas.winfo_width()
        h = self.chart_canvas.winfo_height()
        if w < 100 or h < 100:
            return

        data = sorted(valid, key=lambda r: r["price_eur"])
        max_val = max(r["price_eur"] for r in data) * 1.15
        pad_left, pad_right, pad_top, pad_bottom = 40, 16, 16, 42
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
                pad_left - 6, y, text=f"{val:.1f}", anchor="e", fill=FG_MUTED, font=FONT_SMALL
            )

        # Bars
        n = len(data)
        if n == 0:
            return
        gap = 6
        bar_w = max(8, (chart_w - gap * (n - 1)) / n)
        min_price = data[0]["price_eur"]

        for i, r in enumerate(data):
            x0 = pad_left + i * (bar_w + gap)
            x1 = x0 + bar_w
            bar_h = (r["price_eur"] / max_val) * chart_h if max_val else 0
            y0 = pad_top + chart_h - bar_h
            y1 = pad_top + chart_h

            color = ACCENT_GREEN if r["price_eur"] == min_price else "#1f6f5c"
            self.chart_canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

            # Short country label vertically
            label = r["country_name"][:8]
            self.chart_canvas.create_text(
                x0 + bar_w / 2, y1 + 8,
                text=label, anchor="n", fill=FG_SECONDARY, font=FONT_SMALL, angle=35
            )

    def _clear_view(self) -> None:
        self.hero_label.config(text="NO DATA")
        self.hero_price.config(text="€—")
        self.hero_sub.config(text="Click 'Fetch Latest Data' in the sidebar.")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.chart_canvas.delete("all")

    def _on_row_select(self, event=None) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        code = sel[0]
        fuel_code = FUEL_TYPES[self.fuel_label_var.get()]
        rows = get_prices(fuel_type=fuel_code)
        row = next((r for r in rows if r["country_code"] == code), None)
        if not row:
            return

        self.insp_country.config(text=row["country_name"])
        self.insp_meta.config(
            text=f"{row['country_code']} · {row.get('region', '')} · {row.get('sources', '')}"
        )
        self.insp_price.config(text=f"€{row['price_eur']:.3f} / {row['unit']} ({row['currency']})")


def main() -> None:
    root = tk.Tk()
    FuelTerminalApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
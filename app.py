"""
app.py
Desktop GUI (Tkinter) for Global Fuel Price Terminal (KRW)
with tkintermapview interactive map and individual station markers.
"""
import tkinter as tk
from tkinter import ttk, messagebox

import tkintermapview

from config import (
    COUNTRIES, COUNTRY_COORDS, FUEL_TYPES,
    generate_stations_for_country,
    ATTRIBUTION_TEXT, ATTRIBUTION_URL, APP_TITLE
)
from collector import (
    fetch_all_fuel_prices, fetch_eur_to_krw_rate, extract_country_prices
)
from processor import save_prices, get_prices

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
ACCENT_BLUE = "#60a5fa"
HIGHLIGHT_BG = "#064e3b"
HIGHLIGHT_FG = "#a7f3d0"
HIGH_BG = "#7f1d1d"
HIGH_FG = "#fecaca"

FONT_H2 = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 8)
FONT_MONO = ("Consolas", 11, "bold")
FONT_HERO = ("Segoe UI", 30, "bold")


class FuelTerminalApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1360x880")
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

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", background=BG_PANEL, foreground=FG_PRIMARY,
                        fieldbackground=BG_PANEL, rowheight=28, font=FONT_BODY, bordercolor=BORDER)
        style.configure("Treeview.Heading", background=BG_STRIP,
                        foreground=FG_SECONDARY, font=FONT_SMALL, relief="flat")
        style.map("Treeview", background=[("selected", HIGHLIGHT_BG)],
                  foreground=[("selected", HIGHLIGHT_FG)])
        style.configure("Dark.TRadiobutton", background=BG_PANEL, foreground=FG_PRIMARY, font=FONT_BODY)
        style.configure("Dark.TCheckbutton", background=BG_PANEL, foreground=FG_PRIMARY, font=FONT_BODY)
        style.configure("Sidebar.TCombobox", fieldbackground=BG_PANEL, background=BG_PANEL,
                        foreground=FG_PRIMARY, arrowcolor=FG_PRIMARY, bordercolor=BORDER)

    def _build_ui(self) -> None:
        self.ticker_frame = tk.Frame(self.root, bg=BG_STRIP, height=64,
                                     highlightbackground=BORDER, highlightthickness=1)
        self.ticker_frame.pack(fill=tk.X, padx=12, pady=(10, 6))
        self.ticker_frame.pack_propagate(False)

        main = tk.Frame(self.root, bg=BG_DARK)
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        self._build_sidebar(main)

        content = tk.Frame(main, bg=BG_DARK)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))

        self._build_hero(content)
        self._build_kpis(content)

        mid = tk.Frame(content, bg=BG_DARK)
        mid.pack(fill=tk.BOTH, expand=True, pady=(8, 6))

        self._build_map(mid)
        self._build_table(mid)

        self._build_inspector(content)

        tk.Label(self.root,
                 text=f"{ATTRIBUTION_TEXT} — {ATTRIBUTION_URL}  |  Converted EUR → KRW",
                 bg=BG_DARK, fg=FG_MUTED, font=FONT_SMALL).pack(fill=tk.X, pady=(0, 6))

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=BG_PANEL, width=265,
                           highlightbackground=BORDER, highlightthickness=1)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🛢️ Fuel Terminal (KRW)", bg=BG_PANEL,
                 fg=FG_PRIMARY, font=FONT_H2).pack(anchor="w", padx=16, pady=(14, 6))
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        tk.Label(sidebar, text="FUEL TYPE", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(6, 2))
        fuel_combo = ttk.Combobox(sidebar, textvariable=self.fuel_label_var,
                                  values=list(FUEL_TYPES.keys()), state="readonly",
                                  style="Sidebar.TCombobox")
        fuel_combo.pack(fill=tk.X, padx=16, pady=(0, 8))
        fuel_combo.bind("<<ComboboxSelected>>", lambda e: self._reload_view())

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        tk.Label(sidebar, text="SEARCH COUNTRY / REGION", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(6, 2))
        search = tk.Entry(sidebar, textvariable=self.search_var, bg=BG_STRIP,
                          fg=FG_PRIMARY, insertbackground=FG_PRIMARY, relief="flat", font=FONT_BODY)
        search.pack(fill=tk.X, padx=16, pady=(0, 6), ipady=4)
        self.search_var.trace_add("write", lambda *_: self._reload_view())

        tk.Label(sidebar, text="QUICK FILTER", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(4, 2))
        quick = ttk.Combobox(sidebar, textvariable=self.quick_filter_var,
                             values=["All Countries", "Top 5 Cheapest", "Top 5 Most Expensive",
                                     "Europe Only", "Asia Only"],
                             state="readonly", style="Sidebar.TCombobox")
        quick.pack(fill=tk.X, padx=16, pady=(0, 8))
        quick.bind("<<ComboboxSelected>>", lambda e: self._reload_view())

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        tk.Label(sidebar, text="SORT BY", bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(6, 2))
        for option in ["Price (KRW)", "Country Name", "Region"]:
            ttk.Radiobutton(sidebar, text=option, value=option,
                            variable=self.sort_var, command=self._reload_view,
                            style="Dark.TRadiobutton").pack(anchor="w", padx=20, pady=1)

        ttk.Checkbutton(sidebar, text="Ascending", variable=self.asc_var,
                        command=self._reload_view, style="Dark.TCheckbutton").pack(anchor="w", padx=20, pady=(6, 8))

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill=tk.X, padx=12, pady=4)

        tk.Button(sidebar, text="🔄 Fetch Latest Data", bg=ACCENT_BTN, fg=BG_DARK,
                  activebackground=ACCENT_GREEN, activeforeground=BG_DARK,
                  font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2",
                  command=self._fetch_latest).pack(fill=tk.X, padx=16, pady=10, ipady=5)

        tk.Label(sidebar, text="Data: OpenVan.camp (CC BY 4.0)",
                 bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(side=tk.BOTTOM, anchor="w", padx=16, pady=10)

    def _build_hero(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        frame.pack(fill=tk.X, pady=(0, 6))

        self.hero_label = tk.Label(frame, text="GASOLINE — FILTERED AVERAGE",
                                   bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL, anchor="w")
        self.hero_label.pack(fill=tk.X, padx=20, pady=(10, 2))

        row = tk.Frame(frame, bg=BG_PANEL)
        row.pack(fill=tk.X, padx=20)
        self.hero_price = tk.Label(row, text="₩0", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_HERO)
        self.hero_price.pack(side=tk.LEFT)
        tk.Label(row, text="/ liter", bg=BG_PANEL, fg=ACCENT_GREEN,
                 font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=(8, 0), pady=(10, 0))

        self.hero_sub = tk.Label(frame, text="Lowest: — · Highest: — · Spread: —",
                                 bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL, anchor="w")
        self.hero_sub.pack(fill=tk.X, padx=20, pady=(2, 10))

    def _build_kpis(self, parent):
        row = tk.Frame(parent, bg=BG_DARK)
        row.pack(fill=tk.X, pady=(0, 6))
        self.kpi_labels = {}
        cards = [
            ("countries", "COUNTRIES SHOWN", "0", "of 0 total", FG_PRIMARY),
            ("lowest", "LOWEST PRICE", "₩0", "—", ACCENT_GREEN),
            ("highest", "HIGHEST PRICE", "₩0", "—", ACCENT_RED),
            ("average", "AVERAGE PRICE", "₩0", "per liter", FG_PRIMARY),
            ("spread", "PRICE SPREAD", "₩0", "Max − Min", FG_PRIMARY),
        ]
        for idx, (key, title, val, sub, color) in enumerate(cards):
            card = tk.Frame(row, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if idx == 0 else 6, 0))
            tk.Label(card, text=title, bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=12, pady=(8, 2))
            val_lbl = tk.Label(card, text=val, bg=BG_PANEL, fg=color, font=("Segoe UI", 15, "bold"))
            val_lbl.pack(anchor="w", padx=12)
            sub_lbl = tk.Label(card, text=sub, bg=BG_PANEL, fg=FG_SECONDARY, font=FONT_SMALL)
            sub_lbl.pack(anchor="w", padx=12, pady=(0, 8))
            self.kpi_labels[key] = (val_lbl, sub_lbl)

    def _build_map(self, parent):
        card = tk.Frame(parent, bg=BG_PANEL, width=420,
                        highlightbackground=BORDER, highlightthickness=1)
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        card.pack_propagate(False)

        tk.Label(card, text="🗺️ Global Fuel Price Map", bg=BG_PANEL,
                 fg=FG_PRIMARY, font=FONT_H2).pack(anchor="w", padx=14, pady=(10, 2))
        tk.Label(card, text="Green = Cheapest · Red = Most Expensive · Blue = Others",
                 bg=BG_PANEL, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w", padx=14, pady=(0, 4))

        self.map_widget = tkintermapview.TkinterMapView(card, corner_radius=0, bg=BG_PANEL)
        self.map_widget.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        self.map_widget.set_position(20.0, 10.0)
        self.map_widget.set_zoom(2)

    def _build_table(self, parent):
        card = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.table_title = tk.Label(card, text="📋 Ranked Prices", bg=BG_PANEL,
                                    fg=FG_PRIMARY, font=FONT_H2)
        self.table_title.pack(anchor="w", padx=14, pady=(10, 4))

        tree_frame = tk.Frame(card, bg=BG_PANEL)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        cols = ("rank", "country", "price", "currency", "unit", "region")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        headings = {"rank": "#", "country": "Country", "price": "Price (KRW)",
                    "currency": "Currency", "unit": "Unit", "region": "Region"}
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(c, width=90 if c == "price" else 120,
                             anchor=tk.E if c == "price" else (tk.CENTER if c == "rank" else tk.W))
        self.tree.tag_configure("cheapest", background=HIGHLIGHT_BG, foreground=HIGHLIGHT_FG)
        self.tree.tag_configure("priciest", background=HIGH_BG, foreground=HIGH_FG)

        sb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def _build_inspector(self, parent):
        insp = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        insp.pack(fill=tk.X)
        tk.Label(insp, text="🔎 Country Inspector", bg=BG_PANEL, fg=FG_PRIMARY, font=FONT_H2).pack(anchor="w", padx=16, pady=(8, 2))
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

    def _initial_load(self):
        fuel_code = FUEL_TYPES[self.fuel_label_var.get()]
        if not get_prices(fuel_type=fuel_code):
            self._fetch_latest()
        else:
            self._reload_view()

    def _fetch_latest(self):
        code = FUEL_TYPES[self.fuel_label_var.get()]
        self.root.config(cursor="watch")
        self.root.update()
        try:
            data = fetch_all_fuel_prices()
            rate = fetch_eur_to_krw_rate()
            if data:
                recs = extract_country_prices(data, list(COUNTRIES.values()), code, eur_to_krw=rate)
                if recs:
                    save_prices(recs)
            else:
                messagebox.showerror("Fetch Failed", "Could not reach OpenVan.camp API.")
        finally:
            self.root.config(cursor="")
            self._reload_view()

    def _reload_view(self):
        code = FUEL_TYPES[self.fuel_label_var.get()]
        sort_col = {"Price (KRW)": "price_krw", "Country Name": "country_name", "Region": "region"}[self.sort_var.get()]
        asc = self.asc_var.get()

        rows = get_prices(fuel_type=code, sort_by=sort_col, ascending=asc)
        valid_all = [r for r in rows if 400 <= (r.get("price_krw") or 0) <= 6000]

        self._render_ticker()
        if not valid_all:
            self._clear_view()
            return

        q = self.search_var.get().strip().lower()
        filtered = [r for r in valid_all if not q or q in r["country_name"].lower()
                    or q in (r.get("region") or "").lower() or q in r["country_code"].lower()]

        qf = self.quick_filter_var.get()
        if qf == "Top 5 Cheapest":
            filtered = sorted(filtered, key=lambda r: r["price_krw"])[:5]
        elif qf == "Top 5 Most Expensive":
            filtered = sorted(filtered, key=lambda r: r["price_krw"], reverse=True)[:5]
        elif qf == "Europe Only":
            filtered = [r for r in filtered if "europe" in (r.get("region") or "").lower()]
        elif qf == "Asia Only":
            filtered = [r for r in filtered if "asia" in (r.get("region") or "").lower()]
        else:
            filtered = sorted(filtered, key=lambda r: r[sort_col], reverse=not asc)

        if not filtered:
            self._clear_view()
            return

        self._render_hero(filtered, len(valid_all))
        self._render_kpis(filtered, len(valid_all))
        self._render_table(filtered)
        self._update_map(filtered)

    def _render_ticker(self):
        for w in self.ticker_frame.winfo_children():
            w.destroy()
        for fl, fc in FUEL_TYPES.items():
            prices = [r["price_krw"] for r in get_prices(fuel_type=fc) if 400 <= (r.get("price_krw") or 0) <= 6000]
            if not prices:
                continue
            avg = sum(prices) / len(prices)
            item = tk.Frame(self.ticker_frame, bg=BG_STRIP)
            item.pack(side=tk.LEFT, padx=12, pady=6)
            tk.Label(item, text=fl.upper(), bg=BG_STRIP, fg=FG_MUTED, font=FONT_SMALL).pack(anchor="w")
            tk.Label(item, text=f"₩{avg:,.0f}", bg=BG_STRIP, fg=FG_PRIMARY, font=FONT_MONO).pack(anchor="w")

    def _render_hero(self, filtered, total):
        cheap = min(filtered, key=lambda r: r["price_krw"])
        high = max(filtered, key=lambda r: r["price_krw"])
        avg = sum(r["price_krw"] for r in filtered) / len(filtered)
        self.hero_label.config(text=f"{self.fuel_label_var.get().upper()} — FILTERED AVERAGE ({len(filtered)} of {total})")
        self.hero_price.config(text=f"₩{avg:,.0f}")
        self.hero_sub.config(text=f"Lowest: {cheap['country_name']} ₩{cheap['price_krw']:,.0f} · Highest: {high['country_name']} ₩{high['price_krw']:,.0f} · Spread: ₩{high['price_krw']-cheap['price_krw']:,.0f}")

    def _render_kpis(self, filtered, total):
        cheap = min(filtered, key=lambda r: r["price_krw"])
        high = max(filtered, key=lambda r: r["price_krw"])
        avg = sum(r["price_krw"] for r in filtered) / len(filtered)
        self.kpi_labels["countries"][0].config(text=str(len(filtered)))
        self.kpi_labels["countries"][1].config(text=f"of {total} total")
        self.kpi_labels["lowest"][0].config(text=f"₩{cheap['price_krw']:,.0f}")
        self.kpi_labels["lowest"][1].config(text=cheap["country_name"])
        self.kpi_labels["highest"][0].config(text=f"₩{high['price_krw']:,.0f}")
        self.kpi_labels["highest"][1].config(text=high["country_name"])
        self.kpi_labels["average"][0].config(text=f"₩{avg:,.0f}")
        self.kpi_labels["spread"][0].config(text=f"₩{high['price_krw']-cheap['price_krw']:,.0f}")

    def _render_table(self, filtered):
        for i in self.tree.get_children():
            self.tree.delete(i)
        min_p = min(r["price_krw"] for r in filtered)
        max_p = max(r["price_krw"] for r in filtered)
        for idx, r in enumerate(filtered, 1):
            tags = ("cheapest",) if r["price_krw"] == min_p else (("priciest",) if r["price_krw"] == max_p else ())
            self.tree.insert("", tk.END, iid=f"{r['country_code']}_{idx}",
                             values=(idx, r["country_name"], f"₩{r['price_krw']:,.0f}",
                                     r["currency"], r["unit"], r.get("region", "")), tags=tags)

    def _update_map(self, filtered):
        self.map_widget.delete_all_marker()
        fuel_label = self.fuel_label_var.get()
        for r in filtered:
            coords = COUNTRY_COORDS.get(r["country_code"])
            if not coords:
                continue
            stations = generate_stations_for_country(
                r["country_code"], r["country_name"], r["price_krw"], fuel_label, count=5
            )
            for stn in stations:
                color = (ACCENT_GREEN if stn["price_krw"] <= r["price_krw"] * 0.97
                         else (ACCENT_RED if stn["price_krw"] >= r["price_krw"] * 1.05
                               else ACCENT_BLUE))
                self.map_widget.set_marker(
                    stn["lat"], stn["lon"],
                    text=f"{stn['name']} ₩{stn['price_krw']:,}",
                    marker_color_circle=color,
                    marker_color_outside="#ffffff",
                )

    def _clear_view(self):
        self.hero_label.config(text="NO DATA")
        self.hero_price.config(text="₩—")
        for i in self.tree.get_children():
            self.tree.delete(i)
        self.map_widget.delete_all_marker()

    def _on_row_select(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        code = sel[0].split("_")[0]
        fuel = FUEL_TYPES[self.fuel_label_var.get()]
        row = next((r for r in get_prices(fuel_type=fuel) if r["country_code"] == code), None)
        if row:
            self.insp_country.config(text=row["country_name"])
            self.insp_meta.config(text=f"{row['country_code']} · {row.get('region', '')} · {row['currency']}")
            self.insp_price.config(text=f"₩{row['price_krw']:,.0f} / {row['unit']}")


def main():
    root = tk.Tk()
    FuelTerminalApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
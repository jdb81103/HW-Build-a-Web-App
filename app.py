"""Bear River Gage Explorer desktop application.

The UI is intentionally dependency-light: Tkinter, the Python standard library,
and the modern USGS Water Data API. Network work runs off the Tkinter event
loop; the map and hydrograph are rendered with Canvas so the text fallback is
always available.
"""

from __future__ import annotations

import json
import math
import threading
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass, field
from datetime import datetime, timezone
from statistics import median
from tkinter import END, HORIZONTAL, NSEW, BOTH, Canvas, StringVar, Tk, Toplevel, messagebox
from tkinter import ttk


API_ROOT = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"
WBD_URL = (
    "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/2/query?"
    "where=HUC4%3D%271601%27&outFields=HUC4%2CNAME&returnGeometry=true&f=geojson"
)
TIMEOUT_SECONDS = 15
FALLBACK_BASIN = [
    (42.75, -112.35), (42.55, -110.95), (42.20, -109.55),
    (41.45, -109.35), (40.95, -109.85), (40.80, -111.45),
    (41.20, -112.15), (42.00, -112.55),
]


@dataclass
class CurrentFlow:
    value: float | None
    timestamp: str | None
    unit: str = "cfs"
    approval: str | None = None


@dataclass
class DailyPoint:
    date: str
    value: float | None
    approval: str | None = None


@dataclass
class Gage:
    site: str
    name: str
    state: str
    lat: float
    lng: float
    area: float | None = None
    current: CurrentFlow | None = None
    historical: bool = False
    daily: list[DailyPoint] = field(default_factory=list)
    category: str = "Not available"


FALLBACK_GAGES = [
    Gage("10011500", "Bear River near Utah-Wyoming State Line", "Wyoming", 41.39, -110.54, 172.0,
         CurrentFlow(89.7, "2026-12-01T12:00:00Z"), category="Normal"),
    Gage("10016900", "Bear River at Evanston", "Wyoming", 41.27, -110.96, 441.0,
         CurrentFlow(61.8, "2026-12-01T12:00:00Z"), category="Below normal"),
    Gage("10126000", "Bear River near Corinne", "Utah", 41.56, -112.11, 7029.0,
         CurrentFlow(1020.0, "2026-12-01T12:00:00Z"), category="Above normal"),
]


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "BearRiverGageExplorer/1.0"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def feature_properties(data: dict) -> list[dict]:
    return [feature.get("properties", {}) for feature in data.get("features", [])]


def load_basin() -> list[tuple[float, float]]:
    data = get_json(WBD_URL)
    geometry = data.get("features", [{}])[0].get("geometry", {})
    coordinates = geometry.get("coordinates", [])
    while coordinates and isinstance(coordinates[0], list) and isinstance(coordinates[0][0], list):
        coordinates = coordinates[0]
    if not coordinates:
        return FALLBACK_BASIN
    return [(float(point[1]), float(point[0])) for point in coordinates]


def load_gages() -> list[Gage]:
    params = urllib.parse.urlencode({
        "f": "json", "hydrologic_unit_code": "1601", "agency_code": "USGS",
        "site_type_code": "ST", "limit": "1000",
    })
    locations = get_json(API_ROOT + "monitoring-locations/items?" + params)
    gages: dict[str, Gage] = {}
    for feature in locations.get("features", []):
        props = feature.get("properties", {})
        site_id = str(props.get("monitoring_location_id", "")).replace("USGS-", "")
        coords = feature.get("geometry", {}).get("coordinates", [])
        if not site_id or len(coords) < 2:
            continue
        try:
            lat, lng = float(coords[1]), float(coords[0])
        except (TypeError, ValueError):
            continue
        gages[site_id] = Gage(
            site=site_id,
            name=str(props.get("name", props.get("monitoring_location_name", site_id))),
            state=str(props.get("state_code", props.get("state", ""))),
            lat=lat,
            lng=lng,
            area=_number(props.get("drainage_area")),
        )
    flow_params = urllib.parse.urlencode({
        "f": "json", "bbox": "-113,40,-109,43", "parameter_code": "00060",
        "datetime": "2020-01-01/..", "sortby": "-time", "limit": "10000",
    })
    flow_data = get_json(API_ROOT + "continuous/items?" + flow_params)
    latest: dict[str, CurrentFlow] = {}
    for props in feature_properties(flow_data):
        site_id = str(props.get("monitoring_location_id", "")).replace("USGS-", "")
        if props.get("parameter_code") != "00060" or site_id in latest:
            continue
        value = _number(props.get("value"))
        latest[site_id] = CurrentFlow(value, props.get("time"), str(props.get("unit_of_measure", "cfs")), props.get("approval_status"))
    active = []
    for site_id, gage in gages.items():
        gage.current = latest.get(site_id)
        gage.historical = gage.current is None or gage.current.value is None
        if not gage.historical:
            active.append(gage)
    return active + [gage for gage in gages.values() if gage.historical]


def load_daily(site: str) -> list[DailyPoint]:
    end = datetime.now(timezone.utc).date().isoformat()
    start = (datetime.now(timezone.utc).date()).fromordinal(datetime.now(timezone.utc).date().toordinal() - 365).isoformat()
    params = urllib.parse.urlencode({
        "f": "json", "monitoring_location_id": "USGS-" + site,
        "parameter_code": "00060", "statistic_id": "00003",
        "datetime": start + "/" + end, "limit": "1000",
    })
    data = get_json(API_ROOT + "daily/items?" + params)
    points = []
    for props in feature_properties(data):
        date = str(props.get("time", ""))[:10]
        if date:
            points.append(DailyPoint(date, _number(props.get("value")), props.get("approval_status")))
    return points


def _number(value: object) -> float | None:
    try:
        number = float(value)  # type: ignore[arg-type]
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def annual_mean(points: list[DailyPoint]) -> float | None:
    values = [point.value for point in points if point.value is not None]
    return sum(values) / len(values) if values else None


def normal_for_date(points: list[DailyPoint], target: str) -> float | None:
    if not target:
        return None
    target_date = datetime.fromisoformat(target[:10]).date()
    nearby = []
    for point in points:
        if point.value is None:
            continue
        point_date = datetime.fromisoformat(point.date[:10]).date()
        day_distance = abs(point_date.timetuple().tm_yday - target_date.timetuple().tm_yday)
        if min(day_distance, 366 - day_distance) <= 14:
            nearby.append(point.value)
    return float(median(nearby)) if nearby else None


def flow_category(current: float | None, normal: float | None) -> str:
    if current is None or normal is None or normal <= 0:
        return "Not available"
    ratio = current / normal
    if ratio < 0.35:
        return "Well below normal"
    if ratio < 0.75:
        return "Below normal"
    if ratio <= 1.25:
        return "Normal"
    if ratio <= 2.0:
        return "Above normal"
    return "Well above normal"


class GageExplorer:
    COLORS = {
        "Well below normal": "#5b8db3", "Below normal": "#74afae",
        "Normal": "#5f966c", "Above normal": "#c28a37",
        "Well above normal": "#c95b4e", "Not available": "#8d9ba5",
    }

    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("Bear River Gage Explorer")
        self.root.geometry("1280x820")
        self.root.minsize(980, 650)
        self.gages = list(FALLBACK_GAGES)
        self.basin = FALLBACK_BASIN
        self.selected_site = self.gages[0].site
        self.compare_site = ""
        self.show_historical = False
        self.loading = False
        self.daily_loading: set[str] = set()
        self.setup_style()
        self.build_ui()
        self.render()
        self.root.after(200, self.refresh_live_data)

    def setup_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("vista")
        except Exception:
            pass
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#172a3a")
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"), foreground="#172a3a")
        style.configure("Muted.TLabel", foreground="#607483")
        style.configure("Accent.TButton", foreground="#ffffff", background="#b83b35")

    def build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        header = ttk.Frame(self.root, padding=(20, 16, 20, 10))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Bear River Gage Explorer", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.status_var = StringVar(value="Using validation fallback while live USGS data loads…")
        ttk.Label(header, textvariable=self.status_var, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Button(header, text="Refresh live data", command=self.refresh_live_data).grid(row=0, column=1, rowspan=2, padx=6)
        ttk.Button(header, text="Official USGS source", command=lambda: webbrowser.open("https://waterdata.usgs.gov/")).grid(row=0, column=2, rowspan=2)

        body = ttk.PanedWindow(self.root, orient=HORIZONTAL)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        left = ttk.Frame(body, padding=10)
        right = ttk.Frame(body, padding=10)
        body.add(left, weight=1)
        body.add(right, weight=3)
        left.rowconfigure(3, weight=1)
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Find a gage", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.search_var = StringVar()
        search = ttk.Entry(left, textvariable=self.search_var)
        search.grid(row=1, column=0, sticky="ew", pady=(6, 10))
        search.bind("<KeyRelease>", lambda _event: self.render())
        filters = ttk.Frame(left)
        filters.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self.state_var = StringVar(value="All states")
        self.category_var = StringVar(value="All categories")
        self.recency_var = StringVar(value="Any time")
        for row, label, variable, values in [
            (0, "State", self.state_var, ["All states", "Utah", "Wyoming", "Idaho"]),
            (1, "Flow", self.category_var, ["All categories", *self.COLORS.keys()]),
            (2, "Updated", self.recency_var, ["Any time", "1 hour", "6 hours", "24 hours", "7 days"]),
        ]:
            ttk.Label(filters, text=label).grid(row=row, column=0, sticky="w", pady=2)
            box = ttk.Combobox(filters, textvariable=variable, values=values, state="readonly")
            box.grid(row=row, column=1, sticky="ew", padx=(6, 0), pady=2)
            box.bind("<<ComboboxSelected>>", lambda _event: self.render())
        filters.columnconfigure(1, weight=1)
        self.historical_var = StringVar(value="")
        ttk.Checkbutton(left, text="Show historical sites", variable=self.historical_var, onvalue="show", offvalue="", command=self.render).grid(row=2, column=0, sticky="e", pady=(100, 8))
        list_frame = ttk.Frame(left)
        list_frame.grid(row=3, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        self.gage_list = ttk.Treeview(list_frame, columns=("site", "flow"), show="headings", selectmode="browse")
        self.gage_list.heading("site", text="Gage")
        self.gage_list.heading("flow", text="Flow")
        self.gage_list.column("site", width=230, anchor="w")
        self.gage_list.column("flow", width=80, anchor="e")
        self.gage_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.gage_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.gage_list.configure(yscrollcommand=scrollbar.set)
        self.gage_list.bind("<<TreeviewSelect>>", self.on_tree_select)
        ttk.Button(left, text="Fit to basin", command=self.fit_basin).grid(row=4, column=0, sticky="ew", pady=(8, 0))

        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        map_frame = ttk.LabelFrame(right, text="Bear River basin · HUC 1601", padding=6)
        map_frame.grid(row=0, column=0, sticky="nsew")
        map_frame.columnconfigure(0, weight=1)
        map_frame.rowconfigure(0, weight=1)
        self.map_canvas = Canvas(map_frame, background="#e6f0f2", height=330, highlightthickness=0)
        self.map_canvas.grid(row=0, column=0, sticky="nsew")
        self.map_canvas.bind("<Configure>", lambda _event: self.draw_map())
        details = ttk.LabelFrame(right, text="Selected gage details", padding=10)
        details.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        details.columnconfigure(0, weight=1)
        details.rowconfigure(3, weight=1)
        self.detail_name = StringVar()
        self.detail_meta = StringVar()
        self.detail_flow = StringVar()
        self.detail_status = StringVar()
        ttk.Label(details, textvariable=self.detail_name, style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(details, textvariable=self.detail_meta, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 0))
        ttk.Label(details, textvariable=self.detail_flow, font=("Segoe UI", 17, "bold")).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Label(details, textvariable=self.detail_status, style="Muted.TLabel").grid(row=3, column=0, sticky="nw")
        chart_frame = ttk.Frame(details)
        chart_frame.grid(row=4, column=0, sticky="nsew", pady=(8, 0))
        chart_frame.columnconfigure(0, weight=1)
        self.chart_canvas = Canvas(chart_frame, height=190, background="#f7fafb", highlightthickness=1, highlightbackground="#d8e1e7")
        self.chart_canvas.grid(row=0, column=0, sticky="ew")
        self.chart_canvas.bind("<Configure>", lambda _event: self.draw_chart())
        controls = ttk.Frame(details)
        controls.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(controls, text="Compare with:").pack(side="left")
        self.compare_var = StringVar(value="")
        self.compare_box = ttk.Combobox(controls, textvariable=self.compare_var, state="readonly", width=32)
        self.compare_box.pack(side="left", padx=6)
        self.compare_box.bind("<<ComboboxSelected>>", self.on_compare)
        ttk.Button(controls, text="Open USGS page", command=self.open_selected_source).pack(side="left")
        self.replay_var = StringVar(value="Runoff replay: available after daily data loads")
        ttk.Label(details, textvariable=self.replay_var, style="Muted.TLabel").grid(row=6, column=0, sticky="w", pady=(5, 0))

    def filtered_gages(self) -> list[Gage]:
        query = self.search_var.get().strip().lower()
        state = self.state_var.get()
        category = self.category_var.get()
        recency = self.recency_var.get()
        hours = {"1 hour": 1, "6 hours": 6, "24 hours": 24, "7 days": 168, "Any time": math.inf}[recency]
        results = []
        for gage in self.gages:
            if gage.historical and not self.historical_var.get():
                continue
            if query and query not in (gage.site + " " + gage.name).lower():
                continue
            if state != "All states" and gage.state != state:
                continue
            if category != "All categories" and gage.category != category:
                continue
            if gage.current and gage.current.timestamp and hours != math.inf:
                age = (datetime.now(timezone.utc) - datetime.fromisoformat(gage.current.timestamp.replace("Z", "+00:00"))).total_seconds() / 3600
                if age > hours:
                    continue
            elif recency != "Any time":
                continue
            results.append(gage)
        return results

    def render(self) -> None:
        filtered = self.filtered_gages()
        self.gage_list.delete(*self.gage_list.get_children())
        for gage in filtered:
            flow = "—" if not gage.current or gage.current.value is None else f"{gage.current.value:,.1f}"
            item = self.gage_list.insert("", END, iid=gage.site, values=(f"{gage.site} · {gage.name}", flow))
            if gage.site == self.selected_site:
                self.gage_list.selection_set(item)
        choices = [gage for gage in self.gages if gage.site != self.selected_site and not gage.historical]
        self.compare_box["values"] = [f"{gage.site} · {gage.name}" for gage in choices]
        self.compare_box.set(next((f"{gage.site} · {gage.name}" for gage in choices if gage.site == self.compare_site), ""))
        self.render_details()
        self.draw_map()

    def draw_map(self) -> None:
        if not hasattr(self, "map_canvas"):
            return
        canvas = self.map_canvas
        canvas.delete("all")
        width, height = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 250)
        lats = [point[0] for point in self.basin]
        lngs = [point[1] for point in self.basin]
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        pad = 30
        def project(lat: float, lng: float) -> tuple[float, float]:
            x = pad + (lng - min_lng) / max(max_lng - min_lng, 0.1) * (width - 2 * pad)
            y = height - pad - (lat - min_lat) / max(max_lat - min_lat, 0.1) * (height - 2 * pad)
            return x, y
        basin_points = [coordinate for point in self.basin for coordinate in project(*point)]
        canvas.create_polygon(*basin_points, fill="#d8ebed", outline="#236b8e", width=2, dash=(7, 5))
        canvas.create_text(12, 12, anchor="nw", text="USGS basin boundary · map fallback", fill="#607483", font=("Segoe UI", 9))
        for gage in self.filtered_gages():
            x, y = project(gage.lat, gage.lng)
            radius = 9 if gage.site == self.selected_site else 7
            color = self.COLORS.get(gage.category, self.COLORS["Not available"])
            canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=color, outline="white", width=2, tags=(gage.site,))
            canvas.tag_bind(gage.site, "<Button-1>", lambda _event, site=gage.site: self.select_gage(site))
        canvas.create_text(width - 12, height - 12, anchor="se", text="N ↑", fill="#607483", font=("Segoe UI", 9, "bold"))

    def draw_chart(self) -> None:
        if not hasattr(self, "chart_canvas"):
            return
        self.chart_canvas.delete("all")
        gage = self.selected()
        points = [point for point in gage.daily if point.value is not None]
        width, height = max(self.chart_canvas.winfo_width(), 450), 190
        if not points:
            self.chart_canvas.create_text(width / 2, height / 2, text="Daily flow loads when a gage is selected", fill="#607483")
            return
        values = [point.value for point in points if point.value is not None]
        low, high = min(values), max(values)
        high = high if high > low else low + 1
        left, right, top, bottom = 42, 16, 18, 30
        coords = []
        for index, point in enumerate(points[-365:]):
            x = left + index / max(1, len(points[-365:]) - 1) * (width - left - right)
            y = height - bottom - (point.value - low) / (high - low) * (height - top - bottom)
            coords.extend((x, y))
        self.chart_canvas.create_text(8, top, anchor="nw", text=f"{high:,.0f}", fill="#607483")
        self.chart_canvas.create_text(8, height - bottom, anchor="nw", text=f"{low:,.0f}", fill="#607483")
        self.chart_canvas.create_line(left, height - bottom, width - right, height - bottom, fill="#b9c8cf")
        if len(coords) >= 4:
            self.chart_canvas.create_line(*coords, fill="#236b8e", width=2, smooth=True)
        self.chart_canvas.create_text(width - right, height - 8, anchor="se", text=f"{points[0].date} → {points[-1].date}", fill="#607483")

    def selected(self) -> Gage:
        return next((gage for gage in self.gages if gage.site == self.selected_site), self.gages[0])

    def render_details(self) -> None:
        gage = self.selected()
        self.detail_name.set(f"{gage.name} · USGS {gage.site}")
        area = "—" if gage.area is None else f"{gage.area:,.1f} sq mi"
        self.detail_meta.set(f"{gage.state} · {gage.lat:.3f}°, {gage.lng:.3f}° · Drainage area {area}")
        if gage.current and gage.current.value is not None:
            self.detail_flow.set(f"{gage.current.value:,.1f} cfs · {gage.category}")
            timestamp = format_timestamp(gage.current.timestamp)
            provisional = " · provisional" if gage.current.approval else ""
            self.detail_status.set(f"Latest reading: {timestamp}{provisional}")
        else:
            self.detail_flow.set("— cfs · Not available")
            self.detail_status.set("No recent streamflow observation is available.")
        self.draw_chart()

    def select_gage(self, site: str) -> None:
        self.selected_site = site
        self.render()
        self.load_daily_for_selected()

    def on_tree_select(self, _event: object) -> None:
        selected = self.gage_list.selection()
        if selected:
            self.select_gage(selected[0])

    def on_compare(self, _event: object) -> None:
        selected = self.compare_var.get().split(" · ", 1)[0]
        self.compare_site = selected
        self.load_daily_for_selected()

    def fit_basin(self) -> None:
        self.draw_map()

    def open_selected_source(self) -> None:
        webbrowser.open("https://waterdata.usgs.gov/monitoring-location/" + self.selected_site + "/")

    def refresh_live_data(self) -> None:
        if self.loading:
            return
        self.loading = True
        self.status_var.set("Loading live USGS monitoring locations and current flow…")
        threading.Thread(target=self.load_live_worker, daemon=True).start()

    def load_live_worker(self) -> None:
        try:
            gages = load_gages()
            basin = load_basin()
            self.root.after(0, lambda: self.apply_live_data(gages, basin))
        except Exception as error:
            self.root.after(0, lambda: self.live_failed(str(error)))

    def apply_live_data(self, gages: list[Gage], basin: list[tuple[float, float]]) -> None:
        self.gages = gages or list(FALLBACK_GAGES)
        self.basin = basin or FALLBACK_BASIN
        self.selected_site = next((gage.site for gage in self.gages if not gage.historical), self.gages[0].site)
        self.loading = False
        self.status_var.set(f"{len([gage for gage in self.gages if not gage.historical])} active gages loaded from modern USGS APIs.")
        self.render()
        self.load_daily_for_selected()

    def live_failed(self, error: str) -> None:
        self.loading = False
        self.status_var.set(f"Live USGS data unavailable; showing validation fallback. {error}")
        self.render()

    def load_daily_for_selected(self) -> None:
        gage = self.selected()
        if gage.daily or gage.site in self.daily_loading:
            return
        self.daily_loading.add(gage.site)
        self.detail_status.set("Loading one-year daily values from USGS…")
        threading.Thread(target=self.daily_worker, args=(gage.site,), daemon=True).start()

    def daily_worker(self, site: str) -> None:
        try:
            points = load_daily(site)
            self.root.after(0, lambda: self.apply_daily(site, points))
        except Exception as error:
            self.root.after(0, lambda: self.daily_failed(site, str(error)))

    def apply_daily(self, site: str, points: list[DailyPoint]) -> None:
        self.daily_loading.discard(site)
        gage = next((item for item in self.gages if item.site == site), None)
        if gage is None:
            return
        gage.daily = points
        if gage.current:
            gage.category = flow_category(gage.current.value, normal_for_date(points, gage.current.timestamp or ""))
        mean = annual_mean(points)
        comparison = next((item for item in self.gages if item.site == self.compare_site), None)
        summary = f"Annual mean: {mean:,.1f} cfs" if mean is not None else "Annual mean: unavailable"
        if comparison:
            summary += f" · comparison: {comparison.name}"
        self.replay_var.set(summary + " · null daily values excluded")
        self.render()

    def daily_failed(self, site: str, error: str) -> None:
        self.daily_loading.discard(site)
        if site == self.selected_site:
            self.detail_status.set("Daily values could not be loaded: " + error)
        self.draw_chart()


def format_timestamp(value: str | None) -> str:
    if not value:
        return "time unavailable"
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()
        return stamp.strftime("%b") + f" {stamp.day}, " + stamp.strftime("%Y %I:%M %p %Z")
    except ValueError:
        return value


def main() -> None:
    root = Tk()
    GageExplorer(root)
    root.mainloop()


if __name__ == "__main__":
    main()

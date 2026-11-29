#!/usr/bin/env python3
"""
Blood Donation Camp Register — Pure Python NiceGUI Interface
Backed by SQLite (repository.py) and Domain Rule Engine (core.py).
Run with: python gui_app.py
"""

from __future__ import annotations

from datetime import datetime
from nicegui import ui

from core import (
    DonorRecord,
    VALID_BLOOD_GROUPS,
    compute_analytics,
    find_compatible_donors,
    logger,
)
from repository import SQLiteDonorRepository

DB_PATH = "blood_camp.db"
SEED_PATH = "sample_donors.json"

repo = SQLiteDonorRepository(DB_PATH)
repo.seed_from_file_if_empty(SEED_PATH)


def inject_apple_glass_theme() -> None:
    """Apply Apple Liquid Glass red-and-white styling using pure NiceGUI CSS."""
    ui.add_css("""
        body {
            background:
                radial-gradient(circle at 12% 10%, rgba(255, 45, 85, 0.09) 0%, transparent 45%),
                radial-gradient(circle at 88% 18%, rgba(225, 29, 72, 0.07) 0%, transparent 42%),
                radial-gradient(circle at 50% 95%, rgba(254, 205, 211, 0.28) 0%, transparent 50%),
                #fafafc !important;
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", sans-serif !important;
            color: #1d1d1f;
        }
        body.body--dark {
            background:
                radial-gradient(circle at 12% 10%, rgba(225, 29, 72, 0.18) 0%, transparent 45%),
                radial-gradient(circle at 88% 20%, rgba(159, 18, 57, 0.15) 0%, transparent 45%),
                #0b090c !important;
            color: #f5f5f7;
        }
        .glass-card {
            background: rgba(255, 255, 255, 0.74) !important;
            backdrop-filter: blur(28px) saturate(190%);
            -webkit-backdrop-filter: blur(28px) saturate(190%);
            border: 1px solid rgba(255, 255, 255, 0.9) !important;
            border-radius: 22px !important;
            box-shadow:
                inset 0 1.5px 1px rgba(255, 255, 255, 0.95),
                0 18px 40px -14px rgba(225, 29, 72, 0.09),
                0 4px 16px -6px rgba(15, 23, 42, 0.05) !important;
            transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.3s ease;
        }
        .glass-card:hover {
            transform: translateY(-2px);
        }
        body.body--dark .glass-card {
            background: rgba(30, 24, 28, 0.68) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            box-shadow:
                inset 0 1px 0.5px rgba(255, 255, 255, 0.18),
                0 22px 46px -14px rgba(0, 0, 0, 0.6) !important;
        }
        .apple-red-btn {
            background: linear-gradient(180deg, #ff3b5c 0%, #e11d48 100%) !important;
            color: #ffffff !important;
            border-radius: 9999px !important;
            font-weight: 600 !important;
            box-shadow: 0 8px 20px -6px rgba(225, 29, 72, 0.5) !important;
        }
    """)


@ui.page("/")
def main_page() -> None:
    inject_apple_glass_theme()
    dark_mode = ui.dark_mode(False)

    state = {
        "search": "",
        "blood_group": "All",
        "status": "All",
        "match_group": "O-",
    }

    # --- Top Floating Glass Header ---
    with ui.column().classes("w-full max-w-7xl mx-auto px-4 py-6 gap-6"):
        with ui.card().classes("glass-card w-full px-6 py-4"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-4"):
                with ui.row().classes("items-center gap-4"):
                    with ui.element("div").classes(
                        "w-12 h-12 rounded-2xl flex items-center justify-center text-white shadow-lg"
                    ).style("background: linear-gradient(135deg, #ff3b5c, #c81038);"):
                        ui.icon("water_drop", size="26px")
                    with ui.column().classes("gap-0"):
                        ui.label("Blood Donation Camp Register").classes("text-2xl font-bold tracking-tight")
                        status_subtitle = ui.label("").classes("text-xs text-rose-600 font-medium")

                with ui.row().classes("items-center gap-2"):
                    ui.button(
                        "Reload SQLite DB",
                        icon="refresh",
                        on_click=lambda: refresh_all(notify=True),
                    ).props("flat rounded no-caps").classes("text-rose-600 font-semibold")
                    ui.button(
                        icon="dark_mode",
                        on_click=lambda: dark_mode.toggle(),
                    ).props("flat round").classes("text-rose-600").tooltip("Toggle Light / Dark Glass")

        # --- KPI Metric Strip ---
        kpi_row = ui.row().classes("w-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4")

        # --- Segmented Navigation Tabs ---
        with ui.tabs().classes("w-full justify-center") as tabs:
            tab_records = ui.tab("Register & Records", icon="table_rows")
            tab_new = ui.tab("New Entry (Validation)", icon="person_add")
            tab_analytics = ui.tab("Analytics & Trends", icon="bar_chart")
            tab_match = ui.tab("Emergency Match", icon="emergency")

        with ui.tab_panels(tabs, value=tab_records).classes("w-full bg-transparent p-0"):
            # ===============================================================
            # TAB 1: REGISTER & RECORDS
            # ===============================================================
            with ui.tab_panel(tab_records).classes("p-0 flex flex-col gap-4"):
                with ui.card().classes("glass-card w-full p-5"):
                    with ui.row().classes("w-full items-center gap-4 flex-wrap"):
                        search_input = ui.input(
                            placeholder="Search donor name, ID (BD-1001), or camp zone...",
                            on_change=lambda e: (state.update(search=e.value or ""), refresh_table()),
                        ).props("outlined rounded dense clearable").classes("flex-1 min-w-[240px]")
                        with search_input.add_slot("prepend"):
                            ui.icon("search").classes("text-rose-500")

                        ui.select(
                            options=["All", *VALID_BLOOD_GROUPS],
                            value="All",
                            label="Blood Group",
                            on_change=lambda e: (state.update(blood_group=e.value), refresh_table()),
                        ).props("outlined rounded dense").classes("w-40")

                        ui.select(
                            options=["All", "Eligible", "Deferred"],
                            value="All",
                            label="Eligibility",
                            on_change=lambda e: (state.update(status=e.value), refresh_table()),
                        ).props("outlined rounded dense").classes("w-40")

                with ui.card().classes("glass-card w-full p-4"):
                    columns = [
                        {"name": "id", "label": "Donor ID", "field": "id", "sortable": True, "align": "left"},
                        {"name": "name", "label": "Volunteer Name", "field": "name", "sortable": True, "align": "left"},
                        {"name": "blood_group", "label": "Group", "field": "blood_group", "sortable": True, "align": "center"},
                        {"name": "age", "label": "Age", "field": "age", "sortable": True, "align": "center"},
                        {"name": "weight_kg", "label": "Weight (kg)", "field": "weight_kg", "sortable": True, "align": "center"},
                        {"name": "hemoglobin_gdl", "label": "Hb (g/dL)", "field": "hemoglobin_gdl", "sortable": True, "align": "center"},
                        {"name": "camp_zone", "label": "Camp Zone", "field": "camp_zone", "sortable": True, "align": "left"},
                        {"name": "status_label", "label": "Status", "field": "status_label", "sortable": True, "align": "center"},
                    ]
                    records_table = ui.table(
                        columns=columns,
                        rows=[],
                        row_key="id",
                        pagination=12,
                    ).classes("w-full bg-transparent shadow-none")

            # ===============================================================
            # TAB 2: NEW ENTRY & DEFENSIVE VALIDATION DEMO
            # ===============================================================
            with ui.tab_panel(tab_new).classes("p-0"):
                with ui.card().classes("glass-card w-full max-w-3xl mx-auto p-6 flex flex-col gap-5"):
                    with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                        with ui.column().classes("gap-0"):
                            ui.label("Register Volunteer Donor").classes("text-xl font-bold")
                            ui.label(
                                "Rules: Age 18-65 yrs | Weight >= 50.0 kg | Hemoglobin >= 12.5 g/dL | Cooldown >= 90 days (or 0)"
                            ).classes("text-xs text-gray-500")

                        with ui.row().classes("gap-2"):
                            def load_erroneous() -> None:
                                inp_name.value = "Rohan Test"
                                inp_age.value = 16
                                inp_wt.value = 44.5
                                inp_hb.value = 11.2
                                inp_bg.value = "O-"
                                inp_days.value = 30
                                inp_zone.value = "North Wing"
                                ui.notify("Loaded erroneous boundary test case!", type="warning")

                            def load_valid() -> None:
                                inp_name.value = "Riya Sharma"
                                inp_age.value = 18
                                inp_wt.value = 50.0
                                inp_hb.value = 12.5
                                inp_bg.value = "O+"
                                inp_days.value = 0
                                inp_zone.value = "Main Auditorium"
                                ui.notify("Loaded exact lower-boundary valid donor!", type="positive")

                            ui.button("Test Erroneous Inputs", icon="warning", on_click=load_erroneous).props(
                                "outline rounded no-caps color=negative"
                            )
                            ui.button("Auto-Fix Valid Entry", icon="check_circle", on_click=load_valid).props(
                                "outline rounded no-caps color=positive"
                            )

                    with ui.grid(columns=2).classes("w-full gap-4"):
                        inp_name = ui.input("Full Name *").props("outlined rounded")
                        inp_bg = ui.select(list(VALID_BLOOD_GROUPS), value="O+", label="Blood Group *").props("outlined rounded")
                        inp_age = ui.number("Age (years) *", value=21, min=1, max=120, step=1).props("outlined rounded")
                        inp_wt = ui.number("Weight (kg) *", value=62.0, min=10.0, max=250.0, step=0.5).props("outlined rounded")
                        inp_hb = ui.number("Hemoglobin (g/dL) *", value=14.0, min=2.0, max=25.0, step=0.1).props("outlined rounded")
                        inp_days = ui.number("Days Since Last Donation (0 = First Time) *", value=0, min=0, max=2000, step=1).props("outlined rounded")
                        inp_zone = ui.select(
                            ["Main Auditorium", "North Wing", "Student Plaza", "Bio-Lab Hall"],
                            value="Main Auditorium",
                            label="Camp Zone *",
                        ).props("outlined rounded").classes("col-span-2")

                    validation_banner = ui.label("").classes("text-sm font-medium hidden px-4 py-3 rounded-xl")

                    def submit_donor() -> None:
                        name = (inp_name.value or "").strip()
                        if len(name) < 2:
                            validation_banner.set_text("Validation Error: Volunteer Full Name cannot be blank.")
                            validation_banner.classes(remove="hidden", add="bg-rose-100 text-rose-700")
                            ui.notify("Please enter a valid volunteer name.", type="negative")
                            return

                        try:
                            age = int(inp_age.value)
                            wt = round(float(inp_wt.value), 1)
                            hb = round(float(inp_hb.value), 1)
                            days = int(inp_days.value)
                        except (TypeError, ValueError):
                            ui.notify("Please enter valid numeric values for Age, Weight, Hb, and Cooldown.", type="negative")
                            return

                        eligible, reasons = DonorRecord.compute_eligibility(age, wt, hb, days)
                        rec = DonorRecord(
                            id=f"BD-{1001 + repo.count()}",
                            name=name,
                            age=age,
                            weight_kg=wt,
                            hemoglobin_gdl=hb,
                            blood_group=inp_bg.value,
                            days_since_last_donation=days,
                            camp_zone=inp_zone.value,
                            registered_at=datetime.now().isoformat(timespec="seconds"),
                            eligible=eligible,
                        )
                        repo.add(rec)
                        refresh_all(notify=False)

                        if eligible:
                            validation_banner.set_text(f"Registered {rec.id} ({rec.name}) as ELIGIBLE and saved to SQLite.")
                            validation_banner.classes(remove="hidden bg-rose-100 text-rose-700", add="bg-emerald-100 text-emerald-800")
                            ui.notify(f"Saved {rec.id} as ELIGIBLE!", type="positive")
                        else:
                            msg = f"Saved {rec.id} ({rec.name}) as DEFERRED — Reasons: {', '.join(reasons)}"
                            validation_banner.set_text(msg)
                            validation_banner.classes(remove="hidden bg-emerald-100 text-emerald-800", add="bg-rose-100 text-rose-700")
                            ui.notify(msg, type="warning")

                    ui.button("Validate & Save to SQLite", icon="save", on_click=submit_donor).classes(
                        "apple-red-btn w-full py-3"
                    ).props("no-caps")

            # ===============================================================
            # TAB 3: LIVE ANALYTICS & THRESHOLD ALERTS
            # ===============================================================
            with ui.tab_panel(tab_analytics).classes("p-0 flex flex-col gap-4"):
                alerts_container = ui.column().classes("w-full gap-2")
                with ui.row().classes("w-full grid grid-cols-1 lg:grid-cols-3 gap-4"):
                    with ui.card().classes("glass-card p-5 lg:col-span-2"):
                        ui.label("Blood Group Inventory & Eligibility").classes("text-base font-bold mb-2")
                        bar_chart = ui.echart({
                            "tooltip": {"trigger": "axis"},
                            "legend": {"data": ["Total Registered", "Eligible Donors"]},
                            "xAxis": {"type": "category", "data": list(VALID_BLOOD_GROUPS)},
                            "yAxis": {"type": "value"},
                            "series": [
                                {"name": "Total Registered", "type": "bar", "data": [], "itemStyle": {"color": "#fda4af", "borderRadius": [8, 8, 0, 0]}},
                                {"name": "Eligible Donors", "type": "bar", "data": [], "itemStyle": {"color": "#e11d48", "borderRadius": [8, 8, 0, 0]}},
                            ],
                        }).classes("w-full h-72")

                    with ui.card().classes("glass-card p-5"):
                        ui.label("Screening Yield Breakdown").classes("text-base font-bold mb-2")
                        donut_chart = ui.echart({
                            "tooltip": {"trigger": "item"},
                            "legend": {"bottom": 0},
                            "series": [{
                                "type": "pie",
                                "radius": ["48%", "74%"],
                                "itemStyle": {"borderRadius": 8, "borderColor": "#fff", "borderWidth": 2},
                                "data": [],
                            }],
                        }).classes("w-full h-72")

            # ===============================================================
            # TAB 4: EMERGENCY ABO/Rh COMPATIBILITY MATCHER
            # ===============================================================
            with ui.tab_panel(tab_match).classes("p-0 flex flex-col gap-4"):
                with ui.card().classes("glass-card w-full p-6 flex flex-col gap-4"):
                    with ui.row().classes("w-full items-center justify-between flex-wrap gap-4"):
                        with ui.column().classes("gap-0"):
                            ui.label("Emergency ABO / Rh Donor Matching Engine").classes("text-xl font-bold")
                            ui.label("Ranks compatible eligible donors by exact group priority and highest hemoglobin readiness.").classes("text-xs text-gray-500")
                        ui.select(
                            options=list(VALID_BLOOD_GROUPS),
                            value="O-",
                            label="Recipient Blood Group",
                            on_change=lambda e: (state.update(match_group=e.value), refresh_matches()),
                        ).props("outlined rounded").classes("w-48")

                    match_summary = ui.label("").classes("text-sm font-semibold text-rose-600")
                    match_table = ui.table(
                        columns=[
                            {"name": "id", "label": "Donor ID", "field": "id", "align": "left"},
                            {"name": "name", "label": "Name", "field": "name", "align": "left"},
                            {"name": "blood_group", "label": "Donor Group", "field": "blood_group", "align": "center"},
                            {"name": "hemoglobin_gdl", "label": "Hb (g/dL)", "field": "hemoglobin_gdl", "align": "center"},
                            {"name": "weight_kg", "label": "Weight (kg)", "field": "weight_kg", "align": "center"},
                            {"name": "camp_zone", "label": "Camp Zone", "field": "camp_zone", "align": "left"},
                        ],
                        rows=[],
                        row_key="id",
                    ).classes("w-full bg-transparent shadow-none")

    # --- Reactive Refresh Functions ---
    def refresh_table() -> None:
        recs = repo.search(query=state["search"], blood_group=state["blood_group"])
        if state["status"] == "Eligible":
            recs = [r for r in recs if r.eligible]
        elif state["status"] == "Deferred":
            recs = [r for r in recs if not r.eligible]
        records_table.rows = [
            {**r.to_dict(), "status_label": "ELIGIBLE" if r.eligible else "DEFERRED"}
            for r in recs
        ]
        records_table.update()

    def refresh_matches() -> None:
        all_recs = repo.list_all()
        matches = find_compatible_donors(all_recs, state["match_group"])
        match_summary.set_text(
            f"Found {len(matches)} compatible eligible donor(s) for recipient blood group {state['match_group']}."
        )
        match_table.rows = [r.to_dict() for r in matches]
        match_table.update()

    def refresh_all(notify: bool = False) -> None:
        all_recs = repo.list_all()
        stats = compute_analytics(all_recs)
        status_subtitle.set_text(f"{stats['total']} Records Loaded from {DB_PATH} • Audit Logging Active")

        kpi_row.clear()
        with kpi_row:
            for title, val, sub in [
                ("Total Registered", str(stats["total"]), "Persisted in SQLite DB"),
                ("Eligible Donors", str(stats["eligible"]), f"{stats['eligibility_rate']}% screening pass rate"),
                ("Deferred / Flagged", str(stats["deferred"]), "Medical rule safety holds"),
                ("Mean Hemoglobin", f"{stats['avg_hb']} g/dL", f"Avg Weight: {stats['avg_weight']} kg"),
            ]:
                with ui.card().classes("glass-card p-5"):
                    ui.label(title).classes("text-xs text-gray-500 font-medium")
                    ui.label(val).classes("text-3xl font-bold text-rose-600 mt-1")
                    ui.label(sub).classes("text-xs text-gray-500 mt-1")

        # Update ECharts
        bar_chart.options["series"][0]["data"] = [stats["bg_counts"][bg] for bg in VALID_BLOOD_GROUPS]
        bar_chart.options["series"][1]["data"] = [stats["elig_bg_counts"][bg] for bg in VALID_BLOOD_GROUPS]
        bar_chart.update()

        donut_chart.options["series"][0]["data"] = [
            {"value": stats["eligible"], "name": "Eligible", "itemStyle": {"color": "#e11d48"}},
            {"value": stats["deferred"], "name": "Deferred", "itemStyle": {"color": "#fecdd3"}},
        ]
        donut_chart.update()

        alerts_container.clear()
        if stats["low_stock_groups"]:
            with alerts_container:
                with ui.card().classes("glass-card w-full p-4 border-l-4 border-rose-600"):
                    ui.label(
                        f"Threshold Alert: Low eligible donor reserve (< 2) for: {', '.join(stats['low_stock_groups'])}"
                    ).classes("text-sm font-semibold text-rose-600")

        refresh_table()
        refresh_matches()
        if notify:
            ui.notify(f"Reloaded {stats['total']} records directly from {DB_PATH}!", type="positive")

    refresh_all(notify=False)


if __name__ == "__main__":
    logger.info("Starting NiceGUI Blood Donation Camp Register...")
    ui.run(title="Blood Donation Camp Register", port=8080, reload=False)

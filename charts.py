import base64
from collections import defaultdict
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402

CATEGORY_COLORS = {
    "Music": "#4F46E5",
    "Workshop": "#0EA5E9",
    "Sports": "#10B981",
    "Art": "#F59E0B",
    "Technology": "#7C3AED",
    "Other": "#64748B",
}

STATUS_COLORS = {
    "Confirmed": "#10B981",
    "Pending": "#F59E0B",
    "Cancelled": "#EF4444",
}

INK_COLOR = "#0F172A"
MUTED_COLOR = "#475569"
BORDER_COLOR = "#CBD5E1"
GRID_COLOR = "#E2E8F0"


def _figure_to_data_uri(fig):
    """Serialize a Matplotlib Figure to a base64 PNG data URI."""
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=140, bbox_inches="tight", facecolor="#FFFFFF")
    buffer.seek(0)
    encoded = base64.b64encode(buffer.read()).decode("ascii")
    buffer.close()
    fig.clear()
    return f"data:image/png;base64,{encoded}"


def _style_axes(ax, grid_axis="x"):
    """Apply consistent modern styling to Matplotlib axes."""
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORDER_COLOR)
    ax.spines["bottom"].set_color(BORDER_COLOR)
    ax.tick_params(colors=MUTED_COLOR, labelsize=9)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.7, color=GRID_COLOR, alpha=0.9)
        ax.set_axisbelow(True)


def _truncate_label(text, max_len=20):
    """Shorten long axis labels cleanly."""
    text = str(text or "")
    return text if len(text) <= max_len else f"{text[: max_len - 1]}…"


def _build_donut_chart(labels, values, colors, center_value, center_label, title):
    """Build a crisp donut chart with center KPI text and return a data URI."""
    fig = Figure(figsize=(5.4, 3.8), layout="constrained")
    ax = fig.add_subplot(111)

    wedges, _ = ax.pie(
        values,
        labels=None,
        colors=colors,
        startangle=90,
        wedgeprops={"width": 0.42, "edgecolor": "#FFFFFF", "linewidth": 2.2},
    )

    ax.text(0, 0.08, str(center_value), ha="center", va="center", fontsize=17, fontweight="bold", color=INK_COLOR)
    ax.text(0, -0.16, center_label, ha="center", va="center", fontsize=9, color=MUTED_COLOR)
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=INK_COLOR, pad=10)

    total = sum(values) or 1
    legend_labels = [f"{lbl}: {val} ({round(val / total * 100)}%)" for lbl, val in zip(labels, values)]
    ax.legend(
        wedges,
        legend_labels,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=2,
        frameon=False,
        fontsize=8.5,
        labelcolor=MUTED_COLOR,
    )
    return _figure_to_data_uri(fig)


def generate_admin_charts(events, bookings):
    """Generate dynamic Matplotlib analytics charts for the admin dashboard."""
    charts = {
        "occupancy_chart": None,
        "category_chart": None,
        "revenue_status_chart": None,
    }

    if events:
        subset = events[:8]
        titles = [_truncate_label(e["title"], 22) for e in subset][::-1]
        booked = [int(e.get("booked_seats") or 0) for e in subset][::-1]
        remaining = [max(0, int(e.get("capacity") or 0) - b) for e, b in zip(subset[::-1], booked)]

        fig = Figure(figsize=(6.4, max(3.4, len(subset) * 0.46 + 1.1)), layout="constrained")
        ax = fig.add_subplot(111)
        _style_axes(ax, grid_axis="x")

        ax.barh(titles, booked, color="#4F46E5", height=0.58, label="Booked Seats")
        ax.barh(titles, remaining, left=booked, color="#E2E8F0", height=0.58, label="Available Seats")

        for idx, (b, r) in enumerate(zip(booked, remaining)):
            cap = b + r
            ax.text(cap + max(1, cap * 0.015), idx, f"{b}/{cap}", va="center", fontsize=8.5, color=INK_COLOR, fontweight="bold")

        max_cap = max((b + r for b, r in zip(booked, remaining)), default=10)
        ax.set_xlim(0, max_cap * 1.18)
        ax.set_xlabel("Seats", fontsize=9.5, color=MUTED_COLOR)
        ax.set_title("Seat Occupancy by Event", fontsize=11.5, fontweight="bold", color=INK_COLOR, pad=10)
        ax.legend(loc="lower right", frameon=False, fontsize=8.5)
        charts["occupancy_chart"] = _figure_to_data_uri(fig)

    # Category Donut: sum active seats booked per category; fallback to event counts if no bookings yet
    cat_seats = defaultdict(int)
    event_cat_map = {e["title"]: e["category"] for e in events}
    for b in bookings:
        if (b.get("status") or "").lower() != "cancelled":
            cat = event_cat_map.get(b.get("event_title"), "Other")
            cat_seats[cat] += int(b.get("quantity") or 0)

    if sum(cat_seats.values()) > 0:
        labels = list(cat_seats.keys())
        values = list(cat_seats.values())
        colors = [CATEGORY_COLORS.get(lbl, "#64748B") for lbl in labels]
        charts["category_chart"] = _build_donut_chart(
            labels, values, colors, sum(values), "Booked Seats", "Seat Demand by Category"
        )
    elif events:
        cat_counts = defaultdict(int)
        for e in events:
            cat_counts[e.get("category") or "Other"] += 1
        labels = list(cat_counts.keys())
        values = list(cat_counts.values())
        colors = [CATEGORY_COLORS.get(lbl, "#64748B") for lbl in labels]
        charts["category_chart"] = _build_donut_chart(
            labels, values, colors, sum(values), "Total Events", "Events by Category"
        )

    # Revenue by Event & Booking Status Breakdown
    if events or bookings:
        fig = Figure(figsize=(11.2, 3.8), layout="constrained")

        # Left subplot: Confirmed Revenue per Event
        ax1 = fig.add_subplot(121)
        _style_axes(ax1, grid_axis="y")
        rev_by_event = defaultdict(float)
        for b in bookings:
            if (b.get("status") or "").lower() == "confirmed":
                rev_by_event[b.get("event_title") or "Event"] += float(b.get("total_amount") or 0)

        if rev_by_event:
            top_rev = sorted(rev_by_event.items(), key=lambda item: item[1], reverse=True)[:6]
            ev_names = [_truncate_label(name, 14) for name, _ in top_rev]
            ev_vals = [val for _, val in top_rev]
            bars = ax1.bar(ev_names, ev_vals, color="#4F46E5", width=0.52)
            for bar, val in zip(bars, ev_vals):
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height(),
                    f"₹{val:,.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                    color=INK_COLOR,
                )
            ax1.set_ylim(0, max(ev_vals) * 1.22 if max(ev_vals) > 0 else 100)
            ax1.tick_params(axis="x", rotation=15)
        else:
            ax1.text(0.5, 0.5, "No confirmed paid revenue yet", ha="center", va="center", transform=ax1.transAxes, color=MUTED_COLOR)
            ax1.set_xticks([])
            ax1.set_yticks([])
        ax1.set_title("Confirmed Revenue by Event (₹)", fontsize=11, fontweight="bold", color=INK_COLOR, pad=10)

        # Right subplot: Booking Status Counts
        ax2 = fig.add_subplot(122)
        _style_axes(ax2, grid_axis="y")
        status_counts = {"Confirmed": 0, "Pending": 0, "Cancelled": 0}
        for b in bookings:
            st = (b.get("status") or "Pending").title()
            status_counts[st] = status_counts.get(st, 0) + 1

        st_labels = list(status_counts.keys())
        st_vals = list(status_counts.values())
        st_colors = [STATUS_COLORS.get(lbl, "#64748B") for lbl in st_labels]
        bars2 = ax2.bar(st_labels, st_vals, color=st_colors, width=0.45)
        for bar, val in zip(bars2, st_vals):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                str(val),
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
                color=INK_COLOR,
            )
        ax2.set_ylim(0, max(st_vals) * 1.25 + 1)
        ax2.set_ylabel("Bookings", fontsize=9.5, color=MUTED_COLOR)
        ax2.set_title("Booking Status Distribution", fontsize=11, fontweight="bold", color=INK_COLOR, pad=10)

        charts["revenue_status_chart"] = _figure_to_data_uri(fig)

    return charts


def generate_user_charts(bookings):
    """Generate dynamic Matplotlib analytics charts for an authenticated user's dashboard."""
    charts = {
        "category_chart": None,
        "status_chart": None,
    }

    if not bookings:
        return charts

    # Chart 1: Seats booked per category (non-cancelled)
    cat_tickets = defaultdict(int)
    for b in bookings:
        if (b.get("status") or "").lower() != "cancelled":
            cat_tickets[b.get("category") or "Other"] += int(b.get("quantity") or 0)

    if cat_tickets:
        fig = Figure(figsize=(6.2, 3.6), layout="constrained")
        ax = fig.add_subplot(111)
        _style_axes(ax, grid_axis="y")

        cats = list(cat_tickets.keys())
        vals = list(cat_tickets.values())
        colors = [CATEGORY_COLORS.get(c, "#4F46E5") for c in cats]
        bars = ax.bar(cats, vals, color=colors, width=0.48)
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{val} seat(s)",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=INK_COLOR,
            )
        ax.set_ylim(0, max(vals) * 1.25 + 0.5)
        ax.set_ylabel("Seats Reserved", fontsize=9.5, color=MUTED_COLOR)
        ax.set_title("Active Tickets by Event Category", fontsize=11.5, fontweight="bold", color=INK_COLOR, pad=10)
        charts["category_chart"] = _figure_to_data_uri(fig)

    # Chart 2: Booking status donut
    status_counts = defaultdict(int)
    for b in bookings:
        status_counts[(b.get("status") or "Pending").title()] += 1

    labels = list(status_counts.keys())
    values = list(status_counts.values())
    colors = [STATUS_COLORS.get(lbl, "#64748B") for lbl in labels]
    charts["status_chart"] = _build_donut_chart(
        labels, values, colors, len(bookings), "Total Orders", "Your Booking Status Breakdown"
    )

    return charts

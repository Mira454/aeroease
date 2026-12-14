import csv
import json
from pathlib import Path
from datetime import timezone
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo
import os
from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode

import requests
import streamlit as st  # type: ignore[import-not-found]


st.set_page_config(page_title="AeroEase", page_icon="✈️", layout="wide")

design = st.sidebar.radio(
    "Airport plan design",
    ["A — Cloud Nine", "B — Deep Ocean", "C — Boarding Pass"]
)

st.markdown("""
<style>
.stApp {
    background: radial-gradient(ellipse at 85% 4%, #d7eff2, transparent 53%),
                linear-gradient(155deg,#e4effd,#f9fbfd 60%,#eef6fc);
}
header[data-testid="stHeader"] {background:transparent}
.block-container {max-width:1160px; padding:4rem 2rem 3rem}
.sky {
    background:linear-gradient(112deg,#183d62,#176782 75%,#398695);
    position:relative; overflow:hidden; border-radius:24px;
    padding:30px 32px; color:white; isolation:isolate;
}
.sky svg {position:absolute; right:0; bottom:0; height:100%; width:52%; z-index:-1}
.brand {font-size:2.1rem; letter-spacing:-.055em; font-weight:700; line-height:1.15}
.brand span {font-weight:400; color:#b5f2eb}
.tagline {color:#ebf9ff; margin-top:7px; font-size:.96rem}
.steps {display:flex; gap:8px; margin:22px 0 4px}
.steps span {flex:1; color:#50667c; font-size:.84rem; padding-top:8px;
    border-top:3px solid #c9dbe5}
.steps .active {border-color:#12788a; color:#09586b; font-weight:650}
h2,h3 {letter-spacing:-.035em; text-wrap:balance}
[data-testid="stForm"], [class*="st-key-panel_"] {
    background:#ffffffec; border:1px solid #dfeaf1; border-radius:21px;
    padding:clamp(16px,2vw,26px); box-shadow:0 10px 32px #244f7410;
}
[data-testid="stCaptionContainer"] p {color:#526a80}
[data-baseweb="input"], [data-baseweb="select"] > div {border-radius:12px}
.stApp button:is([kind="primary"],[kind="secondary"],[kind="primaryFormSubmit"]) {
    border-radius:13px; min-height:44px; padding:8px 19px;
    transition:box-shadow .2s,transform .2s;
}
.stApp button:is([kind="primary"],[kind="primaryFormSubmit"]) {
    background:#116980; color:white; border-color:#116980;
}
@media (hover:hover) and (prefers-reduced-motion:no-preference) {
    .stApp button[kind]:enabled:hover {transform:translateY(-1px); box-shadow:0 5px 15px #153d6020}
}
[data-testid="stMetricValue"] {color:#10687d; font-weight:650}
@media(max-width:700px) {
    .block-container {padding:3.75rem 1rem 2rem}
    .sky {padding:22px 18px; border-radius:18px}
    .sky svg {width:40%; bottom:15px}
    .brand {font-size:1.75rem}
    .tagline {font-size:.83rem}
    .steps span {font-size:.75rem}
    h2 {font-size:1.55rem!important}
    [data-testid="stColumn"]:not(:has([data-testid="stElementContainer"])) {display:none}
}
.travel-disclaimer {
    background: #f0f7fb;
    border-left: 3px solid #79b9cc;
    border-radius: 4px 14px 14px 4px;
    padding: 16px 20px;
    margin-top: 20px;
    color: #48647a;
    font-size: 0.87rem;
    line-height: 1.65;
}

.travel-disclaimer strong {
    color: #24536c;
    font-weight: 650;
}
</style>
""", unsafe_allow_html=True)

designs = {
    "A — Cloud Nine": """
        .stApp .st-key-panel_arrival {
            background:
                radial-gradient(circle at 85% 20%,
                    #ffffff 0%, transparent 32%),
                linear-gradient(120deg, #d6ecff, #d8f6f2);
            border: 1px solid #b9dfe9;
            box-shadow: 0 15px 40px #267a9c22;
            --plan-text: #173d5c;
            --plan-accent: #08798a;
            --plan-muted: #42637a;
        }
    """,

    "B — Deep Ocean": """
        .stApp .st-key-panel_arrival {
            background:
                radial-gradient(circle at 90% 10%,
                    #268b9655, transparent 40%),
                linear-gradient(120deg, #102e4c, #116879);
            border: 1px solid #27788a;
            box-shadow: 0 18px 45px #143d6240;
            --plan-text: #ffffff;
            --plan-accent: #a4f5e8;
            --plan-muted: #d3eaf3;
        }
    """,

    "C — Boarding Pass": """
        .stApp .st-key-panel_arrival {
            background: linear-gradient(105deg, #ffffff, #f1fbfc);
            border: 1px solid #c9e2e8;
            border-left: 7px solid #13899a;
            box-shadow: 0 12px 35px #17466818;
            --plan-text: #163957;
            --plan-accent: #08798a;
            --plan-muted: #506b80;
        }

        .plan-date {
            border-bottom: 2px dashed #c7dce5;
            padding-bottom: 20px;
        }
    """
}

st.markdown(
    "<style>" + designs[design] + """
    .stApp .st-key-panel_arrival {
        border-radius: 26px;
        padding: clamp(24px, 4vw, 42px);
        margin: 12px 0 20px;
    }

    .plan-label {
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.2em;
        color: var(--plan-accent);
        margin-bottom: 18px;
    }

    .plan-intro {
        font-size: 1.25rem;
        font-weight: 500;
        color: var(--plan-text);
    }

    .plan-time {
        font-size: clamp(3.8rem, 8vw, 6rem);
        font-weight: 750;
        letter-spacing: -0.065em;
        line-height: 1.1;
        color: var(--plan-text);
        margin: 4px 0 12px;
        font-variant-numeric: tabular-nums;
    }

    .plan-date {
        font-size: 1rem;
        color: var(--plan-muted);
        margin-bottom: 8px;
    }

    .stApp .st-key-panel_arrival p,
    .stApp .st-key-panel_arrival strong {
        color: var(--plan-text);
    }

    .stApp .st-key-panel_arrival
    [data-testid="stCaptionContainer"] p {
        color: var(--plan-muted);
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Demo timetable. Each example is available on the date the passenger selects.
airports = {
    "JFK": "New York",
    "LAX": "Los Angeles",
    "ORD": "Chicago",
    "MIA": "Miami",
    "SEA": "Seattle",
    "DEN": "Denver",
}

airlines = {
    "AA": "American Airlines",
    "UA": "United Airlines",
    "DL": "Delta Air Lines",
}

demo_flights = {
    ("AA100", "JFK"): ("AA", "LAX", time(17, 0)),
    ("UA200", "ORD"): ("UA", "MIA", time(14, 15)),
    ("DL300", "SEA"): ("DL", "DEN", time(9, 30)),
}

@st.cache_data
def load_distances():
    with Path(__file__).with_name("route_distances.csv").open(newline="") as file:
        return {(row["Origin"], row["Dest"]): float(row["Distance"])
                for row in csv.DictReader(file)}


def distance_for(origin, dest):
    routes = load_distances()
    return routes.get((origin, dest)) or routes.get((dest, origin))


# Session data survives Back, Continue, and Edit details.
state = st.session_state
state.setdefault("step", 1)
state.setdefault("search", None)
state.setdefault("flight", {})
state.setdefault("answers", {"bag": True, "boarding_pass": True, "extra": False})
state.setdefault("saved", {})
state.setdefault("plan", None)


def go_to(step):
    state.step = step
    st.rerun()


def airport_label(code):
    return f"{code} – {airports[code]}" if code in airports else code


def delay_estimate(flight):
    """Ask the existing AeroEase FastAPI endpoint for its prediction."""
    origin = flight["origin"]
    dest = flight["destination"]
    miles = distance_for(origin, dest)

    if miles is None:
        return None, "Route distance is unavailable for this flight."

    params = {
        "airline": flight["airline"],
        "origin": origin,
        "destination": dest,
        "flight_date": flight["date"].isoformat(),
        "departure_time": flight["departure"].strftime("%H:%M"),
        "distance_miles": miles,
    }
    base = (os.getenv("AEROEASE_API_URL", "").strip()
            or "https://aeroease-api-507133706230.europe-west1.run.app").rstrip("/")

    try:
        response = requests.get(f"{base}/predict?{urlencode(params)}", timeout=(5, 30))
        response.raise_for_status()
        risk = float(response.json()["delay_probability"])
        if 0 <= risk <= 1:
            return risk, "Based on historical flight data from 2021–22."
    except requests.HTTPError as error:
        return None, f"Prediction request failed (HTTP {error.response.status_code})."
    except requests.RequestException:
        return None, "Could not reach the prediction API. Check AEROEASE_API_URL."
    except (ValueError, TypeError, KeyError):
        return None, "The prediction API returned an invalid response."

    return None, "The prediction API could not return an estimate."


@st.cache_data
def route_history():
    return json.loads(Path(__file__).with_name("routes_2021.json").read_text())


def show_trip_tools(plan, journey_key):
    flight = plan["flight"]
    origin, dest = flight["origin"], flight["destination"]
    departure = datetime.combine(flight["date"], flight["departure"])
    arrival = plan["arrival"]
    record = route_history().get(origin + dest)

    with st.container(border=True, key="panel_history"):
        st.subheader(f"{origin} → {dest} in 2021")
        if record:
            delayed, total = record
            st.write(f"**{delayed / total:.1%}** of flights departed at least 15 minutes late.")
            st.caption(f"{delayed:,} of {total:,} departures across all airlines. "
                       "Cancelled flights and missing outcomes excluded. Historical data only.")
        else:
            st.caption("No historical data for this route.")

    with st.container(border=True, key="panel_timeline"):
        st.subheader("Your travel timeline")
        travel = st.number_input("Travel time to the airport in minutes (optional)",
                                 min_value=0, max_value=1440, value=None, step=5,
                                 key=f"travel_{journey_key}")
        events = []
        if travel:
            events.append((arrival - timedelta(minutes=travel), "Leave home"))
        events.extend([(arrival, f"Arrive at {origin}"), (departure, "Scheduled departure")])
        lines = [f"AeroEase | {flight['number']} | {origin} to {dest}", f"Local time at {origin}"]
        for moment, action in events:
            stamp = moment.strftime("%a %d %b %Y · %H:%M")
            st.write(f"**{stamp}**  ·  {action}")
            lines.append(f"{stamp} - {action}")
        note = "Demo estimates. Check your airline’s check-in and boarding deadlines."
        st.caption(f"All times local to {origin}. {note}")
        if travel:
            st.markdown(
                """
                <div class="travel-disclaimer">
                    <strong>ⓘ &nbsp; Travel time estimate</strong><br>
                    Your suggested leave-home time is based on the
                    travel duration you entered. It does not account
                    for live traffic, road closures, public transport
                    disruptions or other unexpected delays.
                    Please allow additional time where necessary.
                </div>
                """,
                unsafe_allow_html=True
            )

        risk = plan["risk"]
        lines.append("Delay risk unavailable" if risk is None else f"Risk of 15+ minute delay: {risk:.0%}")
        lines.append(note)
        left, right = st.columns(2)
        left.download_button("Download trip plan", "\n".join(lines), "AeroEase.txt", "text/plain")

        # Use the departure airport's time zone even when viewing from abroad.
        zones = {"JFK": "America/New_York", "MIA": "America/New_York",
                 "ORD": "America/Chicago", "DEN": "America/Denver",
                 "SEA": "America/Los_Angeles", "LAX": "America/Los_Angeles"}
        if origin in zones:
            zone = ZoneInfo(zones[origin])
            def utc_stamp(moment):
                return moment.replace(tzinfo=zone).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            if any(t.replace(tzinfo=zone).utcoffset() != t.replace(tzinfo=zone, fold=1).utcoffset()
                   for t in (arrival, departure)):
                st.caption("Calendar export unavailable during a clock change.")
                return
            calendar = "\r\n".join([
                "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AeroEase//Travel//EN",
                "BEGIN:VEVENT", f"UID:{uuid5(NAMESPACE_URL, str(journey_key))}@aeroease",
                f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                f"DTSTART:{utc_stamp(arrival)}", f"DTEND:{utc_stamp(departure)}",
                f"SUMMARY:Airport time at {origin} before departure to {dest}",
                f"LOCATION:{origin}", "END:VEVENT", "END:VCALENDAR", ""
            ])
            right.download_button("Add airport time to calendar", calendar, "AeroEase.ics", "text/calendar")
        else:
            right.caption("Calendar export unavailable for this airport.")


def build_plan():
    flight = state.flight.copy()
    answers = state.answers.copy()

    # Illustrative airport timing rules for the prototype
    minutes = 90
    if answers["bag"]:
        minutes += 30
    if not answers["boarding_pass"]:
        minutes += 15
    if answers["extra"]:
        minutes += 30

    departure = datetime.combine(flight["date"], flight["departure"])
    arrival = departure - timedelta(minutes=minutes)
    risk, risk_note = delay_estimate(flight)

    return {
        "flight": flight,
        "answers": answers,
        "arrival": arrival,
        "minutes": minutes,
        "risk": risk,
        "risk_note": risk_note,
    }


def show_brand():
    st.html("""
    <div class="sky">
      <svg viewBox="0 0 360 130" aria-hidden="true" preserveAspectRatio="xMaxYMid meet">
        <circle cx="301" cy="68" r="52" fill="#bef6ef" opacity=".14"/>
        <path d="M0 130 Q70 86 135 110 T275 99 T380 72 V150 H0" fill="#ddffff" opacity=".16"/>
        <path d="M35 116 C94 42 152 134 268 49" stroke="#baf5ef" stroke-width="2"
          stroke-dasharray="3 7" stroke-linecap="round" fill="none"/>
        <path transform="translate(290 35) rotate(-32)" fill="white"
          d="M24 0 Q23 -3 15 -3 H5 L-7 -18 H-12 L-6 -3 H-17 L-22 -8 H-25 L-22 0 L-25 8 H-22 L-17 3 H-6 L-12 18 H-7 L5 3 H15 Q23 3 24 0"/>
      </svg>
      <div class="brand">Aero<span>Ease</span></div>
      <div class="tagline">A smoother start to every flight</div>
    </div>
    """)


# Steps 1–3 use a narrower layout so each screen focuses on one decision.
if state.step < 4:
    _, main, _ = st.columns([1, 5, 1])

    with main:
        show_brand()
        labels = ["Flight", "Check-in", "Timing", "Plan"]
        steps = "".join(
            f'<span class="{"active" if i <= state.step else ""}">{i} · {label}</span>'
            for i, label in enumerate(labels, 1)
        )
        st.markdown(f'<div class="steps">{steps}</div>', unsafe_allow_html=True)

        # STEP 1 — Find and confirm the flight
        if state.step == 1:
            st.header("Find your flight")
            st.caption("Use your booking details for future flights. No live schedule lookup. Demo available for AA100 from JFK.")

            previous = state.search or ("", "", date.today())

            with st.form("flight_search"):
                left, right = st.columns(2)
                number = left.text_input(
                    "Flight number", value=previous[0], placeholder="AA100"
                )
                origin = right.text_input(
                    "Departure airport code", value=previous[1], placeholder="JFK"
                )
                day = st.date_input(
                    "Departure date", value=previous[2], format="DD/MM/YYYY"
                )
                search = st.form_submit_button("Find flight", type="primary")

            if search:
                number = "".join(number.upper().split())
                origin = origin.strip().upper()

                if not number or len(origin) != 3 or not origin.isalpha():
                    state.search = None
                    st.error("Enter a flight number and a three-letter airport code.")
                else:
                    state.search = (number, origin, day)

            if state.search:
                number, origin, day = state.search
                match = demo_flights.get((number, origin))

                with st.container(border=True, key="panel_match"):
                    st.subheader(f"{number} · {day:%d %b %Y}")

                    if match and st.checkbox("Use example schedule instead of my booking"):
                        airline, destination, departure = match
                        st.write(f"**{airlines[airline]}**")
                        st.write(f"{airport_label(origin)} → {airport_label(destination)}")
                        st.write(f"Scheduled departure **{departure:%H:%M} local time**")
                        st.caption("Demo timetable")
                    else:
                        st.write("Enter the details from your booking.")
                        old = state.flight
                        if (old.get("number"), old.get("origin"), old.get("date")) != state.search:
                            old = {}

                        airline = st.text_input(
                            "Operating airline code", value=old.get("airline", ""),
                            placeholder="AA",
                        ).strip().upper()
                        destination = st.text_input(
                            "Destination airport code", value=old.get("destination", ""),
                            placeholder="LAX",
                        ).strip().upper()
                        departure = st.time_input(
                            "Scheduled departure (local time)",
                            value=old.get("departure"), step=60,
                        )

                    if len(destination) == 3 and not distance_for(origin, destination):
                        st.warning("No mileage for this route. You can get an airport plan without a delay estimate.")

                    if st.button("That’s my flight", type="primary"):
                        if not airline or len(destination) != 3 or not destination.isalpha():
                            st.error("Enter the operating airline and a three-letter destination.")
                        elif departure is None:
                            st.error("Enter the scheduled local departure time.")
                        elif origin == destination:
                            st.error("Choose a destination different from the departure airport.")
                        else:
                            state.flight = {
                                "number": number, "airline": airline,
                                "origin": origin, "destination": destination,
                                "date": day, "departure": departure,
                            }
                            go_to(2)

        # STEP 2 — Airport check-in
        elif state.step == 2:
            st.header("Airport check-in")
            st.caption("These answers help us calculate when you should be at the airport.")

            with st.container(border=True, key="panel_checkin"):
                bag = st.radio(
                    "Are you checking a bag?", ["Yes", "No"],
                    index=0 if state.answers["bag"] else 1, horizontal=True,
                )
                boarding = st.radio(
                    "Will you already have your boarding pass?", ["Yes", "No"],
                    index=0 if state.answers["boarding_pass"] else 1, horizontal=True,
                )

            state.answers["bag"] = bag == "Yes"
            state.answers["boarding_pass"] = boarding == "Yes"

            back, forward = st.columns(2)
            if back.button("← Back"):
                go_to(1)
            if forward.button("Continue", type="primary"):
                go_to(3)

        # STEP 3 — Arrival preference
        elif state.step == 3:
            st.header("When would you like to arrive?")

            with st.container(border=True, key="panel_timing"):
                preference = st.radio(
                    "Arrival preference",
                    ["Standard arrival", "I’d like 30 extra minutes"],
                    index=int(state.answers["extra"]),
                )

            state.answers["extra"] = preference == "I’d like 30 extra minutes"

            back, forward = st.columns(2)
            if back.button("← Back"):
                go_to(2)
            if forward.button("Show my airport plan", type="primary"):
                with st.spinner("Preparing your airport plan…"):
                    state.plan = build_plan()
                go_to(4)


# STEP 4 — Final dashboard
else:
    plan = state.plan
    flight = plan["flight"]
    answers = plan["answers"]
    arrival = plan["arrival"]

    dashboard, sidebar = st.columns([2.5, 1], gap="medium")

    with sidebar:
        with st.container(border=True, key="panel_saved"):
            st.subheader("Saved journeys")

            if not state.saved:
                st.caption("Saved journeys will appear here.")

            for key, saved_plan in state.saved.items():
                saved_flight = saved_plan["flight"]
                label = (
                    f"{saved_flight['date']:%d %b} · "
                    f"{saved_flight['origin']} → {saved_flight['destination']} · "
                    f"{saved_flight['number']}"
                )
                if st.button(label, key=f"open_{key}"):
                    state.plan = saved_plan
                    state.flight = saved_flight.copy()
                    state.answers = saved_plan["answers"].copy()
                    state.search = (
                        saved_flight["number"], saved_flight["origin"], saved_flight["date"]
                    )
                    st.rerun()

            st.divider()
            st.caption("Estimates use historical data. Live flight status is unavailable.")

    with dashboard:
        show_brand()

        with st.container(border=True, key="panel_arrival"):

            from html import escape

            st.markdown(
                f"""
                <div class="plan-label">✈ &nbsp; YOUR AIRPORT PLAN</div>

                <div class="plan-intro">
                    Arrive at {escape(flight['origin'])} by
                </div>

                <div class="plan-time">
                    {arrival:%H:%M}
                </div>

                <div class="plan-date">
                    {arrival:%A, %d %B %Y} &nbsp; · &nbsp;
                    Local time at {escape(airport_label(flight['origin']))}
                </div>
                """,
                unsafe_allow_html=True
            )

            parts = ["90 minutes at the airport"]
            if answers["bag"]:
                parts.append("30 minutes for bag drop")
            if not answers["boarding_pass"]:
                parts.append("15 minutes to collect your boarding pass")
            if answers["extra"]:
                parts.append("your 30 extra minutes")

            st.write(f"Your flight departs at **{flight['departure']:%H:%M}**.")
            st.caption(f"Demo buffer: {plan['minutes']} minutes total — " + " + ".join(parts) + ".")

        risk_col, details_col = st.columns(2)

        with risk_col:
            with st.container(border=True, key="panel_risk"):
                st.subheader("Departure delay risk")
                value = "Unavailable" if plan["risk"] is None else f"{plan['risk']:.0%}"
                st.metric("Chance of departing 15+ minutes late", value)
                st.caption(plan["risk_note"])

        with details_col:
            with st.container(border=True, key="panel_flight"):
                st.subheader("Your flight")
                st.write(f"**{flight['number']} · {airlines.get(flight['airline'], flight['airline'])}**")
                st.write(f"{flight['origin']} → {flight['destination']}")
                st.write(f"{flight['date']:%d %b %Y} · {flight['departure']:%H:%M} local")
                for field in ("terminal", "gate"):
                    if flight.get(field):
                        st.write(f"{field.title()}: {flight[field]}")

        save_col, edit_col = st.columns(2)
        journey_key = (
            flight["date"], flight["number"], flight["origin"], flight["destination"]
        )
        show_trip_tools(plan, journey_key)
        already_saved = state.saved.get(journey_key) == plan

        if save_col.button(
            "✓ Journey saved" if already_saved else "Save journey",
            disabled=already_saved,
            type="primary",
        ):
            state.saved[journey_key] = plan
            st.rerun()

        if edit_col.button("Edit details"):
            go_to(1)

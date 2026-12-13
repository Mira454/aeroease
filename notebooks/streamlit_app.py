import os
from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode

import requests
import streamlit as st  # type: ignore[import-not-found]


st.set_page_config(page_title="AeroEase", page_icon="✈️", layout="wide")

st.markdown("""
<style>
    .block-container {
        max-width: 1150px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    .brand {
        font-size: 2.7rem;
        font-weight: 750;
        line-height: 1.15;
    }
    .tagline {
        color: #656565;
        font-size: 1.2rem;
        margin: .2rem 0 1.5rem;
    }
    button[kind="primary"] {
        background-color: #205baa;
        border-color: #205baa;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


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

route_miles = {
    ("JFK", "LAX"): 2475,
    ("ORD", "MIA"): 1197,
    ("SEA", "DEN"): 1024,
}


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
    miles = route_miles.get((origin, dest)) or route_miles.get((dest, origin))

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
    base = os.getenv("AEROEASE_API_URL", "http://127.0.0.1:8000").rstrip("/")

    try:
        response = requests.get(f"{base}/predict?{urlencode(params)}", timeout=5)
        response.raise_for_status()
        risk = float(response.json()["delay_probability"])
        if 0 <= risk <= 1:
            return risk, "Based on historical flight data from 2021–22."
    except (requests.RequestException, ValueError, TypeError, KeyError):
        pass

    return None, "The prediction API could not return an estimate."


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
    st.markdown('<div class="brand">✈ AeroEase</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="tagline">A Smoother Start To Every Flight</div>',
        unsafe_allow_html=True,
    )


# Steps 1–3 use a narrower layout so each screen focuses on one decision.
if state.step < 4:
    _, main, _ = st.columns([1, 5, 1])

    with main:
        show_brand()
        st.caption(f"Step {state.step} of 4")
        st.progress(state.step / 4)

        # STEP 1 — Find and confirm the flight
        if state.step == 1:
            st.header("Find your flight")
            st.caption("Try demo flight AA100 from JFK, or enter your own flight.")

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

                with st.container(border=True):
                    st.subheader(f"{number} · {day:%d %b %Y}")

                    if match:
                        airline, destination, departure = match
                        st.write(f"**{airlines[airline]}**")
                        st.write(f"{airport_label(origin)} → {airport_label(destination)}")
                        st.write(f"Scheduled departure **{departure:%H:%M} local time**")
                        st.caption("Demo timetable")
                    else:
                        st.write("No demo match. Enter the details from your booking.")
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
                            value=old.get("departure", time(12)),
                        )

                    if st.button("That’s my flight", type="primary"):
                        if not airline or len(destination) != 3 or not destination.isalpha():
                            st.error("Enter the operating airline and a three-letter destination.")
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

            with st.container(border=True):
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

            with st.container(border=True):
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

    sidebar, dashboard = st.columns([1, 2.5], gap="medium")

    with sidebar:
        with st.container(border=True):
            st.subheader("My saved journeys")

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

        with st.container(border=True):
            st.caption("YOUR AIRPORT PLAN")
            st.header(f"Be at {flight['origin']} by {arrival:%H:%M}")
            st.write(
                f"**{arrival:%A, %d %B %Y}** · Local time at "
                f"{airport_label(flight['origin'])}"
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
            with st.container(border=True):
                st.subheader("Departure delay risk")
                value = "Unavailable" if plan["risk"] is None else f"{plan['risk']:.0%}"
                st.metric("Chance of departing 15+ minutes late", value)
                st.caption(plan["risk_note"])

        with details_col:
            with st.container(border=True):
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

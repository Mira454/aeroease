import json
import os
from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode
from urllib.request import urlopen

import streamlit as st

st.set_page_config(page_title="AeroEase", page_icon="✈️")
state = st.session_state
state.setdefault("step", 1)
state.setdefault("plan", {})
plan = state.plan


def go(step):
    state.step = step
    st.rerun()


def delay_probability():
    query = urlencode({
        "airline": plan["airline"], "origin": plan["origin"],
        "destination": plan["destination"], "flight_date": plan["date"],
        "departure_time": plan["time"], "distance_miles": plan["distance"],
    })
    base = os.getenv("AEROEASE_API_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        with urlopen(f"{base}/predict?{query}", timeout=5) as response:
            probability = float(json.load(response)["delay_probability"])
            return probability if 0 <= probability <= 1 else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


titles = ["Find your flight", "Airport check-in", "Choose your arrival preference",
          "Your flight summary"]
st.title("AeroEase")
st.caption(f"Step {state.step} of 4")
st.header(titles[state.step - 1])

if state.step == 1:
    st.caption("Try demo flight AA100 from JFK on today’s date, or enter your own flight.")
    with st.form("search"):
        number = st.text_input("Flight number", plan.get("number", "AA100")).replace(" ", "").upper()
        origin = st.text_input("Departure airport code", plan.get("origin", "JFK")).strip().upper()
        day = st.date_input("Departure date", plan.get("date", date.today()))
        search = st.form_submit_button("Find flight")
    if search:
        state.pop("match", None)
        if number and len(origin) == 3 and origin.isalpha():
            state.match = (number, origin, day)
        else:
            st.error("Enter a flight number and a three-letter airport code.")
    if "match" in state:
        number, origin, day = state.match
        st.write(f"{number} · {origin} · {day:%d %b %Y}")
        if state.match == ("AA100", "JFK", date.today()):
            st.info("Demo schedule · American Airlines · JFK → LAX · 17:00 local")
            airline, dest, dep, distance = "AA", "LAX", time(17), 2475
        else:
            st.caption("No demo match. Enter the scheduled flight details.")
            same = state.match == (plan.get("number"), plan.get("origin"), plan.get("date"))
            previous = plan if same else {}
            airline = st.text_input("Operating airline code", previous.get("airline", "")).strip().upper()
            dest = st.text_input("Destination airport code", previous.get("destination", "")).strip().upper()
            dep = st.time_input("Scheduled local departure", previous.get("time", time(12)))
            distance = st.number_input("Route distance in miles (for the delay estimate)",
                                       min_value=1, value=previous.get("distance"))
        if st.button("That’s my flight"):
            if not airline or len(dest) != 3 or not dest.isalpha() or dest == origin:
                st.error("Check the operating airline and destination airport codes.")
            else:
                plan.update(number=number, origin=origin, date=day, airline=airline,
                            destination=dest, time=dep, distance=distance)
                go(2)
elif state.step == 2:
    bag = st.radio("Are you checking a bag?", ["Yes", "No"], index=plan.get("bag_index", 0))
    boarding = st.radio("Will you already have your boarding pass?", ["Yes", "No"],
                        index=plan.get("pass_index", 0))
    if st.button("Continue"):
        plan.update(bag_index=int(bag == "No"), pass_index=int(boarding == "No"))
        go(3)
elif state.step == 3:
    options = ["Standard arrival", "I’d like 30 extra minutes"]
    choice = st.radio("Arrival preference", options, index=plan.get("extra_index", 0))
    if st.button("Show my airport plan"):
        plan["extra_index"] = options.index(choice)
        plan["risk"] = delay_probability() if plan["distance"] else None
        go(4)
else:
    bag = 30 if plan["bag_index"] == 0 else 0
    check_in = 15 * plan["pass_index"]
    extra = 30 * plan["extra_index"]
    departure = datetime.combine(plan["date"], plan["time"])
    arrival = departure - timedelta(minutes=90 + bag + check_in + extra)
    st.subheader(f"Be at {plan['origin']} by {arrival:%H:%M} local time.")
    st.write(f"{arrival:%A, %d %B %Y} · Scheduled departure {departure:%H:%M}.")
    parts = ["90 minutes at the airport"]
    if bag:
        parts.append("30 minutes for bag drop")
    if check_in:
        parts.append("15 minutes to get your boarding pass")
    if extra:
        parts.append("your 30 extra minutes")
    st.caption("Demo timing assumptions include " + ", ".join(parts) + ".")
    risk = plan["risk"]
    st.metric("Risk of departing 15 minutes or more late",
              "Unavailable" if risk is None else f"{risk:.0%}")
    if risk is None:
        st.caption("The prediction needs a route distance and a running AeroEase API.")
    st.write(f"Flight {plan['number']} · Operating airline {plan['airline']} · "
             f"{plan['origin']} → {plan['destination']} · {departure:%d %b %Y, %H:%M}")
    if st.button("Edit details"):
        go(1)

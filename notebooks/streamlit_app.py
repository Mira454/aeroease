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

st.markdown("""
<style>
.stApp {
    background: radial-gradient(ellipse at 85% 4%, #d7eff2, transparent 53%),
                linear-gradient(155deg,#e4effd,#f9fbfd 60%,#eef6fc);
}
header[data-testid="stHeader"] {background:transparent}
.block-container {max-width:1160px; padding:4rem 2rem 3rem}
.ae-header {container-type:inline-size;margin:8px 0 24px}
.ae-wordmark {display:flex;align-items:baseline;color:#03203D;
    font:800 min(17cqw,5.25rem)/1.08 system-ui,sans-serif;
    letter-spacing:-.075em;white-space:nowrap}
.ae-wordmark b {position:relative;font:inherit;color:#03203D}
.ae-wordmark b::after {content:"";position:absolute;left:0;top:60%;
    width:112%;height:.095em;background:#EB2F33;transform:rotate(-15deg);
    clip-path:polygon(0 75%,100% 0,74% 100%,77% 55%)}
.ae-wordmark span {color:#417CA5;font-weight:550;letter-spacing:-.065em}
.ae-slogan {color:#355776;margin:8px 0 0 .15em;
    font:500 clamp(.9rem,4cqw,1.12rem)/1.45 system-ui,sans-serif}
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


st.markdown("""
<style>
.stApp {background:#f1f6fa;color:#03203D}
.steps .active {border-color:#EB2F33;color:#03203D}
.stApp button:is([kind="primary"],[kind="primaryFormSubmit"]) {
    background:#03203D;border-color:#03203D}
[data-testid="stMetricValue"] {color:#03203D}
.stApp .st-key-panel_arrival {
    background:#03203D;border:0;border-radius:16px;
    padding:clamp(22px,4vw,44px);margin:10px 0 16px;
    box-shadow:0 12px 30px #03203d20;position:relative;
    isolation:isolate;overflow:hidden}
.st-key-panel_arrival:after {
    content:"";position:absolute;z-index:-1;pointer-events:none;
    width:55%;aspect-ratio:1;right:-12%;top:-22%;
    background:repeating-radial-gradient(circle,transparent 0 23px,
        #639CC54d 24px 25px);border-radius:50%}
.stApp .st-key-panel_risk {
    border-top:4px solid #639CC5;
    box-shadow:0 10px 24px #03203d16}
.risk-number {
    font:800 clamp(3rem,5vw,4.5rem)/1.1 system-ui;
    letter-spacing:-.055em;color:#EB2F33}
.risk-track {height:8px;background:#E1EDF5;border-radius:8px;
    overflow:hidden;margin:12px 0 4px}
.risk-track > div {height:100%;background:#EB2F33;border-radius:inherit}
.plan-label {font:700 .8rem/1.5 monospace;letter-spacing:.16em;
    color:#badef6;margin-bottom:24px}
.plan-label:before {content:"";display:inline-block;width:28px;height:5px;
    background:#EB2F33;margin:0 12px 3px 0}
.plan-intro {font-size:1.2rem;color:white}
.plan-time {font:800 clamp(4rem,9vw,7.4rem)/1.07 system-ui;
    letter-spacing:-.07em;color:#EB2F33;margin:2px 0 14px}
.plan-date {color:#c6e4f8;font-size:1rem}
.stApp .st-key-panel_arrival :is(p,strong) {color:white}
.stApp .st-key-panel_arrival [data-testid="stCaptionContainer"] p {color:#c6e4f8}
.travel-disclaimer {background:#edf5fb;border-left-color:#639CC5;color:#03203D}
@media(max-width:650px){.st-key-panel_arrival:after{opacity:.35}}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def airport_points():
    import airportsdata
    points = {code: (airport["lat"], airport["lon"])
              for code, airport in airportsdata.load("IATA").items()}
    # Preserve the West Palm Beach code used in the historical route table.
    points.setdefault("PBI", (26.683162, -80.095592))
    return points


@st.cache_data(ttl=900, show_spinner=False)
def weather_at(points, hour):
    missing = ["No forecast"] * 2
    if not -1 <= (hour.date() - datetime.now(timezone.utc).date()).days <= 16:
        return missing
    try:
        response = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": ",".join(str(p[0]) for p in points),
            "longitude": ",".join(str(p[1]) for p in points),
            "hourly": "weather_code,temperature_2m,is_day", "temperature_unit": "fahrenheit",
            "start_date": hour.date().isoformat(), "end_date": hour.date().isoformat(),
            "timezone": "GMT"}, timeout=4)
        response.raise_for_status()
        for i, site in enumerate(response.json()[:2]):
            data = site["hourly"]
            j = data["time"].index(hour.strftime("%Y-%m-%dT%H:00"))
            c, temp = data["weather_code"][j], data["temperature_2m"][j]
            if c is None or temp is None:
                continue
            day = data.get("is_day")
            night = day is not None and day[j] == 0
            if c in (0, 1, 2):
                icon = "🌙" if night else ("☀️", "🌤️", "⛅")[c]
                if night and c == 2:
                    icon = "☁️"
            elif c == 3:
                icon = "☁️"
            elif c in (45, 48):
                icon = "🌫️"
            elif c in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
                icon = "🌧️"
            elif c in (71, 73, 75, 77, 85, 86):
                icon = "❄️"
            elif c in (95, 96, 99):
                icon = "⛈️"
            else:
                icon = ""
            missing[i] = f"{icon} {temp:.0f}°F".strip()
    except (requests.RequestException, ValueError, TypeError, IndexError, KeyError):
        pass
    return missing


def show_route(origin, dest):
    if hasattr(st, "iframe"):
        embed = st.iframe
    else:
        from streamlit.components.v1 import html as embed
    origin, dest = origin.strip().upper(), dest.strip().upper()
    with st.container(border=True, key="panel_route"):
        st.subheader(f"{origin} → {dest}")
        try:
            points = airport_points()
        except ImportError:
            st.warning("Airport database missing. Install airportsdata in the Streamlit environment.")
            return
        missing = [code for code in (origin, dest) if code not in points]
        if missing:
            st.info("No coordinates found for " + ", ".join(missing)
                    + ". Check the three-letter IATA airport code.")
            return
        import airportsdata
        zone = airportsdata.load("IATA").get(origin, {}).get("tz") or "America/New_York"
        flight = state.plan["flight"]
        hour = datetime.combine(flight["date"], flight["departure"], ZoneInfo(zone)).astimezone(timezone.utc)
        pair = [points[origin], points[dest]]
        weather = weather_at(pair, hour.replace(minute=0,second=0,microsecond=0))
        coords = json.dumps(pair)
        embed("""
<style>
body{margin:0;background:#03203D;color:white;font:14px system-ui}
svg{display:block;width:100%;height:280px}
button{position:absolute;bottom:12px;right:12px;background:#03203D;color:white;
border:1px solid #639CC5;border-radius:20px;padding:6px 14px;cursor:pointer}
</style>
<svg id="map" role="img" aria-label="Illustrative flight route">
<g id="land"></g>
<path id="line" stroke="white" fill="none" stroke-width="2" stroke-dasharray="5 6"/>
<g id="pins"></g>
<g id="plane" fill="white" stroke="#03203D" stroke-width="1.4" stroke-linejoin="round">
<path d="M19 0 Q17 -3 11 -3 L4 -3 -5 -17 -9 -17 -5 -3 -13 -2 -17 -7 -19 -7 -17 0 -19 7 -17 7 -13 2 -5 3 -9 17 -5 17 4 3 11 3 Q17 3 19 0Z"/>
</g></svg>
<button id="play">Pause</button>
<script>
const weather = """ + json.dumps(weather) + """;
const coords = """ + coords + """;
const $=id=>document.getElementById(id);
const svg=$('map'), line=$('line'), plane=$('plane');
let paused=matchMedia('(prefers-reduced-motion: reduce)').matches, elapsed=paused?3500:0;
let last=performance.now(), world;
function label(){ $('play').textContent=paused?'Play':'Pause' }
label();
$('play').onclick=()=>{paused=!paused;label()};
function draw(){
 const w=svg.clientWidth;
 let a=[56,170], b=[w-56,170];
 if(world && w>235){
   const ends=coords.map(([lat,lon])=>[lon,lat]);
   const center=d3.geoInterpolate(...ends)(.5);
   const proj=d3.geoAzimuthalEquidistant().rotate([-center[0],-center[1]])
     .fitExtent([[59,96],[w-59,228]],{type:'MultiPoint',coordinates:ends});
   [a,b]=ends.map(p=>proj(p));
   $('land').innerHTML='<path fill="#639CC5" stroke="#03203D" stroke-width=".6" d="'+d3.geoPath(proj)(world)+'"/>';
 }
 const dx=b[0]-a[0],dy=b[1]-a[1], len=Math.hypot(dx,dy)||1;
 const bend=Math.min(82,len*.29)*(dx<0?-1:1);
 const x=Math.max(24,Math.min(w-24,(a[0]+b[0])/2+dy/len*bend));
 const y=(a[1]+b[1])/2-dx/len*bend;
 line.setAttribute('d',`M${a} Q${x},${y} ${b}`);
 $('pins').innerHTML=[a,b].map(([x,y],i)=>`<g transform="translate(${x},${y})">
 <path fill="#EB2F33" stroke="white" stroke-width="1.5" d="M0 0 Q-11 -12 -11 -19 A11 11 0 1 1 11 -19 Q11 -12 0 0"/>
 <circle cy="-19" r="4" fill="white"/>
 <rect x="-54" y="-82" width="108" height="23" rx="6" fill="#fff"/>
 <text y="-66" text-anchor="middle" fill="#03203D" font-size="15" font-weight="700">${weather[i]}</text>
 <rect x="-24" y="-58" width="48" height="23" rx="6" fill="#03203D"/>
 <text y="-42" text-anchor="middle" fill="white" font-weight="700">${['FROM_CODE','TO_CODE'][i]}</text></g>`).join('');
}
draw();new ResizeObserver(draw).observe(svg);
function tick(now){
 if(!paused) elapsed+=Math.min(now-last,80);
 last=now;
 const len=line.getTotalLength(), t=Math.min(1,(elapsed%8500)/7000);
 const p=line.getPointAtLength(t*len), q=line.getPointAtLength(Math.min(len,t*len+1));
 plane.setAttribute('transform',`translate(${p.x},${p.y}) rotate(${Math.atan2(q.y-p.y,q.x-p.x)*180/Math.PI})`);
 plane.style.opacity=Math.min(1,t*12,(1-t)*12);
 requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
</script>
<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/topojson-client@3.1.0/dist/topojson-client.min.js"></script>
<script>
if(window.d3 && window.topojson)
 d3.json('https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json')
 .then(data=>{world=topojson.feature(data,data.objects.countries);draw()})
 .catch(()=>{world=null;draw()});
</script>
""".replace("FROM_CODE", origin).replace("TO_CODE", dest), height=280)
        st.caption("Weather at both airports for the scheduled departure hour · [Open-Meteo](https://open-meteo.com/) · Forecasts subject to availability")
        st.caption("Illustrative route only · No live tracking · Map data © Natural Earth")


airlines = dict(item.split(":",1) for item in (
    "AA:American Airlines|AS:Alaska Airlines|B6:JetBlue|C5:CommuteAir|DL:Delta Air Lines|"
    "EM:Empire Airlines|F9:Frontier Airlines|G4:Allegiant Air|G7:GoJet Airlines|HA:Hawaiian Airlines|"
    "MQ:Envoy Air|NK:Spirit Airlines|OH:PSA Airlines|OO:SkyWest Airlines|PT:Piedmont Airlines|"
    "QX:Horizon Air|UA:United Airlines|WN:Southwest Airlines|YV:Mesa Airlines|YX:Republic Airways|"
    "ZW:Air Wisconsin|9E:Endeavor Air"
).split("|"))


@st.cache_resource
def flight_options():
    return json.loads(Path(__file__).with_name("flight_options.json").read_text())


@st.cache_resource
def cities():
    import airportsdata
    return {**{k:v["city"] for k,v in airportsdata.load("IATA").items()}, "PBI":"West Palm Beach"}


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
    return f"{code} · {cities().get(code, code)}"


def show_model_inputs(plan):
    from html import escape
    from math import cos, sin, tau

    flight = plan["flight"]
    day, clock = flight["date"], flight["departure"]
    carrier, origin, dest = flight["airline"], flight["origin"], flight["destination"]
    miles = route_miles(flight)
    rows = [
        ("Airline", f"{airlines[carrier]} ({carrier})"),
        ("From", airport_label(origin)),
        ("To", airport_label(dest)),
        ("Distance", f"{miles:,} miles" if miles is not None else "Unavailable"),
        ("Local departure", clock.strftime("%H:%M")),
        ("Day of week", day.strftime("%A")),
        ("Month", day.strftime("%B")),
    ]
    # Mirror api/fast.py, including its one-based weekday and month.
    angles = {
        "Time": tau * (clock.hour * 60 + clock.minute) / 1440,
        "Day": tau * day.isoweekday() / 7,
        "Month": tau * day.month / 12,
    }
    encoded = [(f"{name}_{suffix}", f"{fn(angle):.4f}")
               for name, angle in angles.items() for suffix, fn in (("sin", sin), ("cos", cos))]

    def fields(items):
        return "".join(f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in items)

    title = "How was my delay risk calculated?" if plan["risk"] is not None else "View flight inputs"
    st.html(f"""
    <style>
    .ae-inputs {{color:#03203d;background:white;border-radius:14px;overflow:hidden}}
    .ae-inputs summary {{cursor:pointer;font-size:.92rem;font-weight:600;padding:12px 14px}}
    .ae-inputs > summary {{background:#092f50;color:white}}
    .ae-inputs summary:hover {{text-decoration:underline}}
    .ae-inputs summary:focus-visible {{outline:3px solid #67b4e8;outline-offset:-4px}}
    .ae-inputs dl {{display:grid;grid-template-columns:auto 1fr;gap:7px 12px;
        margin:14px;font-size:.88rem;font-variant-numeric:tabular-nums}}
    .ae-inputs dd {{text-align:right;margin:0;font-weight:600;overflow-wrap:anywhere}}
    .ae-inputs p {{margin:12px 14px;font-size:.85rem;line-height:1.45;color:#38556c}}
    .ae-inputs details {{background:#eef6fb}}
    </style>
    <details class="ae-inputs">
      <summary><span aria-hidden="true">ⓘ</span> {title}</summary>
      <p>The model uses these details to estimate the chance of departing at least 15 minutes late.</p>
      <dl>{fields(rows)}</dl>
      <p>Weather, flight number, bags and arrival preferences don’t affect this estimate.</p>
      <details>
        <summary>View engineered features</summary>
        <p>Sine and cosine keep nearby times close together, even across midnight,
        the end of the week or the new year. Values are rounded to four decimals.</p>
        <dl>{fields(encoded)}</dl>
      </details>
    </details>
    """)


def route_miles(flight):
    return flight_options()[flight["airline"]][flight["origin"]].get(flight["destination"])


def delay_estimate(flight):
    """Ask the existing AeroEase FastAPI endpoint for its prediction."""
    origin = flight["origin"]
    dest = flight["destination"]
    miles = route_miles(flight)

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
        travel_note = (
            "Your suggested leave-home time is based on the travel time you enter. "
            "AeroEase doesn’t account for live traffic, road closures or transit disruptions "
            "and isn’t responsible for delays caused by these or other external factors. "
            "Check your route and allow extra time."
        )
        risk = plan["risk"]
        lines.append("Delay risk unavailable" if risk is None else f"Risk of 15+ minute delay: {risk:.0%}")
        lines.extend([note, travel_note])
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
            else:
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

        st.markdown(
            '<div class="travel-disclaimer"><strong>Travel time estimate</strong><br>'
            + travel_note + '</div>',
            unsafe_allow_html=True,
        )


def build_plan():
    flight = state.flight.copy()
    answers = state.answers.copy()

    # Illustrative airport timing rules for the prototype
    minutes = 75 if answers.get("tight") else 90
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
    <div class="ae-header">
      <div class="ae-wordmark"><b>A</b>ero<span>Ease</span></div>
      <div class="ae-slogan">A smoother start to every flight</div>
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

        if state.step == 1:
            st.header("Find your flight")
            st.markdown("**AeroEase supports U.S. domestic flights only.**")
            old = state.flight
            routes = flight_options()
            def pick(column, label, options, previous, display):
                choices = sorted(options, key=display)
                return column.selectbox(label, choices, format_func=display,
                    index=choices.index(previous) if previous in choices else 0)

            with st.container(border=True, key="panel_search"):
                left, right = st.columns([2, 1])
                airline = pick(left, "Operating airline", routes, old.get("airline","AA"),
                               lambda a: f"{airlines[a]} ({a})")
                number = right.text_input("Flight no. (optional)", old.get("digits",""), max_chars=6).strip().upper()
                left, right = st.columns(2)
                origin = pick(left, "From", routes[airline], old.get("origin","JFK"), airport_label)
                dest = pick(right, "To", routes[airline][origin], old.get("destination","LAX"), airport_label)
                left, right = st.columns(2)
                day = left.date_input("Departure date", max(date.today(),old.get("date",date.today())), min_value=date.today())
                departure = right.time_input("Scheduled departure (local)", old.get("departure",time(17,30)), step=60)
                st.caption("Routes reflect 2021–22 flight data. Check your booking for the current schedule.")
                if st.button("Continue", type="primary"):
                    digits = number.removeprefix(airline) if not number.isdigit() else number
                    if number and not (digits.isascii() and digits.isdigit() and 1 <= int(digits) <= 9999):
                        st.error("Enter up to four digits, optionally prefixed by the selected airline code.")
                    else:
                        state.flight = dict(airline=airline, origin=origin, destination=dest,
                            date=day, departure=departure, digits=digits, number=airline+digits)
                        go_to(2)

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
                    ["Standard arrival", "I’d like 30 extra minutes", "Just in time"],
                    index=2 if state.answers.get("tight") else int(state.answers["extra"]),
                )

                st.caption("Just in time allows 15 minutes less than standard. Bag drop and check-in time still apply. Check airline deadlines.")
            state.answers["tight"] = preference == "Just in time"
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

    _, main, _ = st.columns([1, 5, 1])

    with main:
        show_brand()
        st.markdown('<div class="steps">' + "".join(f'<span class="active">{i} · {name}</span>' for i,name in enumerate(["Flight","Check-in","Timing","Plan"],1)) + "</div>", unsafe_allow_html=True)

        with st.container(border=True, key="panel_arrival"):

            from html import escape

            st.markdown(
                f"""
                <div class="plan-label">YOUR AIRPORT PLAN</div>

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

            parts = ["75 minutes (just in time)" if answers.get("tight") else "90 minutes at the airport"]
            if answers["bag"]:
                parts.append("30 minutes for bag drop")
            if not answers["boarding_pass"]:
                parts.append("15 minutes to collect your boarding pass")
            if answers["extra"]:
                parts.append("your 30 extra minutes")

            st.write(f"Your flight departs at **{flight['departure']:%H:%M}**.")
            st.caption(f"Demo buffer: {plan['minutes']} minutes total — " + " + ".join(parts) + ".")

        show_route(flight["origin"], flight["destination"])

        risk_col, details_col = st.columns(2)

        with risk_col:
            with st.container(border=True, key="panel_risk"):
                st.subheader("Departure delay risk")
                risk = plan["risk"]
                st.write("Chance of departing 15+ minutes late")
                if risk is None:
                    st.markdown("**Unavailable**")
                else:
                    percent = int(risk * 100 + 0.5)
                    color = "#13764B" if percent <= 30 else "#B95000" if percent <= 60 else "#D32332"
                    st.html(f"""
                    <div class="risk-number" style="color:{color}">{percent}%</div>
                    <div class="risk-track" aria-hidden="true">
                        <div style="width:{risk:.2%};background:{color}"></div>
                    </div>
                    """)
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

            show_model_inputs(plan)

        save_col, edit_col = st.columns(2)
        journey_key = (
            flight["date"], flight["number"], flight["origin"], flight["destination"], flight["departure"]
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

from datetime import date, time
from math import cos, sin, tau
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Query

app = FastAPI(title="AeroEase API")

model_path = Path(__file__).resolve().parents[1] / "models" / "baseline_pipeline.joblib"
model = joblib.load(model_path)


@app.get("/")
def root():
    return {"message": "AeroEase API is running"}


@app.get("/predict")
def predict(
    airline: str,
    origin: str,
    destination: str,
    flight_date: date,
    departure_time: time,
    distance_miles: float = Query(gt=0),
):
    minutes = departure_time.hour * 60 + departure_time.minute
    time_angle = tau * minutes / 1440
    day_angle = tau * flight_date.isoweekday() / 7
    month_angle = tau * flight_date.month / 12

    flight = pd.DataFrame([{
        "Operating_Airline": airline.strip().upper(),
        "Origin": origin.strip().upper(),
        "Dest": destination.strip().upper(),
        "Distance": distance_miles,
        "Time_sin": sin(time_angle),
        "Time_cos": cos(time_angle),
        "Day_sin": sin(day_angle),
        "Day_cos": cos(day_angle),
        "Month_sin": sin(month_angle),
        "Month_cos": cos(month_angle),
    }])

    probability = model.predict_proba(flight)[0, 1]
    return {"delay_probability": float(probability)}

from fastapi import FastAPI

app = FastAPI(title="AeroEase API")


@app.get("/")
def root():
    return {"message": "AeroEase API is running"}

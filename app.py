from flask import Flask

app = Flask(__name__)

@app.get("/")
def home():
    return {"message": "Hello from ECS"}

@app.get("/health")
def health():
    return {"status": "ok"}
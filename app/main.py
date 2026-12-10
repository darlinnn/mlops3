from fastapi import FastAPI

app = FastAPI(
    title="NimbusDesk Support Agent",
    version="0.1.0",
)


@app.get("/health")
async def health():
    return {"status": "ok"}
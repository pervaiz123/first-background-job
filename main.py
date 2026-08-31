import os
os.environ["INNGEST_DEV"] = "1"  # Bypass the signing key requirement for local dev

import uuid
from fastapi import FastAPI, HTTPException
import inngest
from inngest.fast_api import serve
from pydantic import BaseModel

REPORTS = {}

app = FastAPI()
inngest_client = inngest.Inngest(app_id="report-api")

@inngest_client.create_function(
    fn_id="say-hello",
    trigger=inngest.TriggerEvent(event="test/hello")
)
async def say_hello(ctx: inngest.Context, step: inngest.Step):
    await step.sleep("sleep-5-seconds", "5s")
    return "Hello from the background!"

@inngest_client.create_function(
    fn_id="make-report",
    trigger=inngest.TriggerEvent(event="report/requested"),
    retries=2
)
async def make_report(ctx: inngest.Context, step: inngest.Step):
    topic = ctx.event.data.get("topic")
    report_id = ctx.event.data.get("id")
    
    await step.sleep("do-the-slow-work", "8s")
    
    async def build():
        if topic == "fail":
            raise Exception("The report oven is broken!")
        if report_id in REPORTS:
            REPORTS[report_id]["status"] = "done"
            REPORTS[report_id]["result"] = f"Analytics for {topic}"
        return "done"
        
    await step.run("build-report", build)

@inngest_client.create_function(
    fn_id="heartbeat",
    trigger=inngest.TriggerCron(cron="* * * * *")
)
async def heartbeat(ctx: inngest.Context, step: inngest.Step):
    async def log_summary():
        pending = sum(1 for r in REPORTS.values() if r["status"] == "pending")
        done = sum(1 for r in REPORTS.values() if r["status"] == "done")
        failed = sum(1 for r in REPORTS.values() if r["status"] == "failed")
        summary = f"Summary -> Pending: {pending}, Done: {done}, Failed: {failed}"
        print(summary)
        return summary
        
    return await step.run("log-summary", log_summary)

serve(
    app,
    inngest_client,
    [say_hello, make_report, heartbeat],
    serve_path="/api/inngest"
)

class ReportRequest(BaseModel):
    topic: str | None = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/reports", status_code=202)
async def create_report(req: ReportRequest):
    if not req.topic:
        raise HTTPException(status_code=400, detail="Missing topic")
    
    report_id = str(uuid.uuid4())[:8]
    REPORTS[report_id] = {"id": report_id, "topic": req.topic, "status": "pending"}
    
    await inngest_client.send(
        inngest.Event(
            name="report/requested",
            data={"id": report_id, "topic": req.topic}
        )
    )
    return {"id": report_id, "status": "pending"}

@app.get("/reports/{report_id}")
def get_report(report_id: str):
    if report_id not in REPORTS:
        raise HTTPException(status_code=404, detail="Not found")
    return REPORTS[report_id]
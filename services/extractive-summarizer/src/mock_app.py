from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

app = FastAPI(title="Mock YouTube to Newsletter API", version="1.0")

# Pydantic models
class WorkflowRequest(BaseModel):
    subdomains: List[str]

class WorkflowResponse(BaseModel):
    results: Dict[str, Any]

class VideoRequest(BaseModel):
    video_id: str

# -----------------------------
# Mock endpoints
# -----------------------------

@app.post("/summary-workflow")
async def run_summary_workflow(req: VideoRequest):
    """
    Mocked summary workflow for a given video_id.
    """
    # Return fake successful result
    return {
        "message": "Workflow completed successfully (mock)",
        "data": {
            "video_id": req.video_id,
            "status": "success",
            "transcript": "Fake transcript",
            "summary": "Fake summary"
        }
    }

@app.post("/run-workflow", response_model=WorkflowResponse)
async def run_workflow(request: WorkflowRequest):
    """
    Mocked full workflow for given subdomains.
    """
    results = {}
    for subdomain in request.subdomains:
        results[subdomain] = {
            "videos": [
                {"video_id": f"{subdomain}_vid1", "title": f"{subdomain} video 1", "summary": "Fake summary"},
                {"video_id": f"{subdomain}_vid2", "title": f"{subdomain} video 2", "summary": "Fake summary"}
            ],
            "status": "success"
        }
    return {"results": results}

@app.get("/health")
async def health_check():
    return {"status": "ok"}

# -----------------------------
# Run server
# -----------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("mock_app:app", host="127.0.0.1", port=8080, reload=True)

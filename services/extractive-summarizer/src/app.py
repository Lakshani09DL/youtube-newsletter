from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from workflow.orchestrator import orchestrator_agent
from workflow.summary_workflow import build_summary_workflow
import uvicorn
import os

# FastAPI app
app = FastAPI(title="YouTube to Newsletter Workflow", version="1.0")
summary_workflow = build_summary_workflow()


# Pydantic request model
class WorkflowRequest(BaseModel):
    subdomains: List[str]

# Pydantic response model (optional, dynamic)
class WorkflowResponse(BaseModel):
    results: Dict[str, Any]
class VideoRequest(BaseModel):
    video_id: str

@app.post("/summary-workflow")
async def run_summary_workflow(req: VideoRequest):
    """
    Executes the summary workflow for a given video_id.
    """
    try:
        # Initial state passed to the graph
        initial_state = {
            "video_id": req.video_id,
            "status": "init",
            "transcript": None,
            "video_text": None,
            "summary": None,
            "error": None
        }

        result = summary_workflow.invoke(initial_state)

        # If transcript missing
        if result.get("status") == "failed":
            raise HTTPException(status_code=404, detail=result.get("error", "Transcript not available"))

        return {"message": "Workflow completed successfully", "data": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/run-workflow", response_model=WorkflowResponse)
async def run_workflow(request: WorkflowRequest):
    """
    Trigger the YouTube-to-newsletter workflow for given subdomains.
    """
    subdomains = request.subdomains
    if not subdomains:
        raise HTTPException(status_code=400, detail="No subdomains provided.")

    try:
        # Call orchestrator to run the workflow for all subdomains
        results = orchestrator_agent(subdomains=subdomains)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow failed: {e}")

@app.get("/health")
async def health_check():
    """
    Simple health check endpoint
    """
    return {"status": "ok"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))  
    uvicorn.run("app:app", host="0.0.0.0", port=port)
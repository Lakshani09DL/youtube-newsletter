from typing import Dict, Any
from youtube.transcript import fetch_transcript
from db.mongo_client import summaries_collection

def transcript_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transcript Agent
    ----------------
    Checks if transcript exists for the given video_id.
    If not found, stops workflow. If found, attaches it to state.
    """

    video_id = state.get("video_id")
    print(video_id)

    if not video_id:
        return {
            **state,
            "status": "failed",
            "error": "Missing video_id in state"
        }

    try:
        # Fetch transcript from your database or storage
        transcript = fetch_transcript(video_id)

        if not transcript or transcript=="No transcript available":
            return {
                **state,
                "status": "failed",
                "error": "Transcript not available"
            }
        
        summaries_collection.update_one(
            {"video_id": video_id},
            {"$set": {"transcript": transcript}},
            upsert=True
        )

        # Return updated state
        return {
            **state,
            "status": "success",
            "transcript": transcript
        }

    except Exception as e:
        # Handle unexpected errors
        return {
            **state,
            "status": "failed",
            "error": str(e)
        }

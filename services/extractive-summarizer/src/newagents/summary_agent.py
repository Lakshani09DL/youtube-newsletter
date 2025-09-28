from typing import Dict, Any
from youtube.summary import generate_extractive_summary, store_extractive_summary 
from db.mongo_client import summaries_collection  
from db.mongo_client import store_abstractive

def summary_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph agent to generate extractive summary for a single video.
    1. Fetch transcript from MongoDB
    2. Generate extractive summary
    3. Store summary + embedding (via store_extractive_summary)
    """
    video_id = state["video_id"]

    # 1. Fetch transcript
    record = summaries_collection.find_one({"video_id": video_id})
    if not record or "transcript" not in record:
        print(f"[Summarizer] ❌ Transcript not found for video {video_id}, skipping summary generation.")
        return state

    transcript = record["transcript"]
    if not transcript:
        print(f"[Summarizer] Empty transcript for {video_id}, skipping...")
        return state

    # 2. Generate summary
    extractive_summary = generate_extractive_summary(transcript)
    abstractive_summary= generate_extractive_summary(transcript, use_abstractive=True)

    # 3. Store summary (in MongoDB + Qdrant)
    store_extractive_summary(video_id=video_id, extractive_summary=extractive_summary)
    store_abstractive(video_id=video_id, abstractive_summary=abstractive_summary)

    # 4. Add to state for traceability
    state["extractive_summary"] = extractive_summary

    print(f"[Summarizer] ✅ Summary stored successfully for video {video_id}")

    return state

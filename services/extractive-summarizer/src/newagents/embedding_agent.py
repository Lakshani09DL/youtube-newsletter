from qdrant.qdrant_cli import insert_title_desc
from embeddings.embedder import embed_title_desc
from db.supabase_client import get_video_text, update_embedding_id
from db.supabase_client import video_id_to_uuid

def embedding_agent(state):
    """
    1. Fetch title, description from Supabase.
    2. Generate embedding using embed_title_desc().
    3. Store in Qdrant with metadata.
    """
    video_id = state["video_id"]
    embedding_id =video_id_to_uuid(video_id)

    try:
        title, description,published_date = get_video_text(video_id)
        
        # Step 1: Generate Embedding
        vector = embed_title_desc(title, description)

        # Step 2: Insert into Qdrant
        insert_title_desc(
            video_id=video_id,
            vector=vector.tolist() if hasattr(vector, "tolist") else vector,
            metadata={
                "video_id": video_id,
                "published_date": published_date
            }
        )
        update_embedding_id(video_id, embedding_id)
        print(f"✅ Embedding stored successfully for video {video_id}")

        # Return state unchanged (for next agent)
        return state

    except Exception as e:
        print(f"❌ Embedding agent failed: {str(e)}")
        # You can stop workflow or return state with error flag if you want
        return {"error": str(e)}

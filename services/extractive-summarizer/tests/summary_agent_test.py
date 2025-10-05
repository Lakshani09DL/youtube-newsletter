# tests/test_summarizer_agent.py
import pytest
from unittest.mock import patch
from agents.summary_agent import summarizer_agent

# Mock videos
mock_videos = [
    {"video_id": "vid1", "transcript": "Transcript 1"},
    {"video_id": "vid2", "transcript": "Transcript 2"},
    {"video_id": "vid3", "transcript": ""},  # No transcript
]

def test_summarizer_agent_success():
    state = {"subdomain": "AI research", "videos": mock_videos}

    with patch("agents.summary_agent.generate_extractive_summary", side_effect=lambda t: f"Summary: {t}"), \
         patch("agents.summary_agent.store_extractive_summary") as mock_store:

        updated_state = summarizer_agent(state)

        for video in updated_state["videos"]:
            if video.get("transcript"):
                assert "extractive_summary" in video
                assert video["extractive_summary"].startswith("Summary:")
            else:
                assert "extractive_summary" not in video

        # store_extractive_summary called only for videos with transcripts
        assert mock_store.call_count == 2
        called_ids = [call.kwargs["video_id"] for call in mock_store.mock_calls]
        assert "vid1" in called_ids and "vid2" in called_ids
        assert "vid3" not in called_ids

def test_summarizer_agent_empty_videos():
    state = {"subdomain": "AI research", "videos": []}
    with pytest.raises(ValueError, match="No videos found in state\\['videos'\\]."):
        summarizer_agent(state)

def test_summarizer_agent_long_transcript():
    long_transcript = "word " * 10000  # Simulate a long transcript
    state = {"subdomain": "AI research", "videos": [{"video_id": "vid_long", "transcript": long_transcript}]}

    with patch("agents.summary_agent.generate_extractive_summary", side_effect=lambda t: "Summary for long transcript"), \
         patch("agents.summary_agent.store_extractive_summary") as mock_store:

        updated_state = summarizer_agent(state)
        video = updated_state["videos"][0]

        assert "extractive_summary" in video
        assert video["extractive_summary"] == "Summary for long transcript"
        mock_store.assert_called_once_with(video_id="vid_long", extractive_summary="Summary for long transcript")

def test_summarizer_agent_storage_failure():
    state = {"subdomain": "AI research", "videos": [{"video_id": "vid_fail", "transcript": "Transcript text"}]}

    with patch("agents.summary_agent.generate_extractive_summary", return_value="Summary text"), \
         patch("agents.summary_agent.store_extractive_summary", side_effect=Exception("DB write error")):

        with pytest.raises(Exception, match="DB write error"):
            summarizer_agent(state)

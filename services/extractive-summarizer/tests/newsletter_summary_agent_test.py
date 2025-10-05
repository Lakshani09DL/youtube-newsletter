# tests/test_editor_agent.py
import pytest
from unittest.mock import patch, MagicMock
from agents.newsletter_summary_agent import editor_agent

mock_videos = [
    {"video_id": "vid1", "extractive_summary": "Summary 1"},
    {"video_id": "vid2", "extractive_summary": "Summary 2"},
    {"video_id": "vid3", "extractive_summary": ""},  # No extractive summary
]

def test_editor_agent_success():
    state = {"subdomain": "AI research", "videos": mock_videos}

    with patch("agents.newsletter_summary_agent.summarize_video", side_effect=lambda s: f"Abstractive: {s}"), \
         patch("agents.newsletter_summary_agent.store_abstractive") as mock_store:

        updated_state = editor_agent(state)

        # Check that state returned unchanged
        assert updated_state == state

        # store_abstractive called only for videos with extractive summary
        assert mock_store.call_count == 2
        called_ids = [call.kwargs["video_id"] for call in mock_store.mock_calls]
        assert "vid1" in called_ids and "vid2" in called_ids
        assert "vid3" not in called_ids

def test_editor_agent_empty_videos():
    state = {"subdomain": "AI research", "videos": []}
    updated_state = editor_agent(state)
    assert updated_state == state

def test_editor_agent_llm_failure():
    state = {"subdomain": "AI research", "videos": [{"video_id": "vid_fail", "extractive_summary": "Some summary"}]}

    with patch("agents.newsletter_summary_agent.summarize_video", side_effect=Exception("LLM error")), \
         patch("agents.newsletter_summary_agent.store_abstractive"):

        with pytest.raises(Exception, match="LLM error"):
            editor_agent(state)

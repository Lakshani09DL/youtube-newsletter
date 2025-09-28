# tests/test_transcript_agent.py
import pytest
from unittest.mock import patch, MagicMock
from agents.transcript_agent import transcript_agent

# Mock videos input
mock_videos = [
    {"video_id": "vid1", "title": "Video 1", "description": "Desc 1", "published_date": "2025-01-01"},
    {"video_id": "vid2", "title": "Video 2", "description": "Desc 2", "published_date": "2025-01-02"},
]

def test_transcript_agent_success():
    state = {"subdomain": "AI research", "videos": mock_videos}

    with patch("agents.transcript_agent.fetch_transcript", side_effect=lambda vid: f"Transcript for {vid}"), \
         patch("agents.transcript_agent.insert_video") as mock_insert_video, \
         patch("agents.transcript_agent.insert_title_desc") as mock_insert_title, \
         patch("agents.transcript_agent.embed_title_desc", return_value=[0.1, 0.2, 0.3]), \
         patch("agents.transcript_agent.summaries_collection.update_one") as mock_update:

        updated_state = transcript_agent(state)

        # Check transcript added
        for video in updated_state["videos"]:
            assert "transcript" in video
            assert video["transcript"].startswith("Transcript for")

        # Check external calls called
        assert mock_insert_video.call_count == len(updated_state["videos"])
        assert mock_insert_title.call_count == len(updated_state["videos"])
        assert mock_update.call_count == len(updated_state["videos"])

def test_transcript_agent_skip_no_transcript():
    state = {"subdomain": "AI research", "videos": mock_videos}

    def fake_transcript(vid):
        if vid == "vid1":
            return "No transcript available"
        return "Transcript available"

    with patch("agents.transcript_agent.fetch_transcript", side_effect=fake_transcript), \
         patch("agents.transcript_agent.insert_video"), \
         patch("agents.transcript_agent.insert_title_desc"), \
         patch("agents.transcript_agent.embed_title_desc", return_value=[0.1, 0.2, 0.3]), \
         patch("agents.transcript_agent.summaries_collection.update_one"):

        updated_state = transcript_agent(state)
        # vid1 should be skipped
        video_ids = [v["video_id"] for v in updated_state["videos"]]
        assert "vid1" not in video_ids
        assert "vid2" in video_ids

def test_transcript_agent_empty_videos():
    state = {"subdomain": "AI research", "videos": []}
    with pytest.raises(ValueError, match="No videos found in state\\['videos'\\]."):
        transcript_agent(state)


def test_transcript_agent_partial_failure():
    state = {
        "subdomain": "AI research",
        "videos": [
            {"video_id": "vid1", "title": "Video 1", "description": "Desc 1", "published_date": "2025-01-01"},
            {"video_id": "vid2", "title": "Video 2", "description": "Desc 2", "published_date": "2025-01-02"},
        ]
    }

    def fake_transcript(vid):
        if vid == "vid1":
            raise Exception("YouTube API error")
        return f"Transcript for {vid}"

    with patch("agents.transcript_agent.fetch_transcript", side_effect=fake_transcript), \
         patch("agents.transcript_agent.insert_video"), \
         patch("agents.transcript_agent.insert_title_desc"), \
         patch("agents.transcript_agent.embed_title_desc", return_value=[0.1, 0.2, 0.3]), \
         patch("agents.transcript_agent.summaries_collection.update_one"):

        # Depending on agent design, you can either expect it to skip failing videos or propagate the exception
        with pytest.raises(Exception, match="YouTube API error"):
            transcript_agent(state)


def test_transcript_agent_malformed_video():
    state = {
        "subdomain": "AI research",
        "videos": [
            {"title": "Video 1", "description": "Desc 1", "published_date": "2025-01-01"},  # Missing video_id
            {"video_id": "vid2", "title": "Video 2", "description": "Desc 2", "published_date": "2025-01-02"},
        ]
    }

    with patch("agents.transcript_agent.fetch_transcript", side_effect=lambda vid: f"Transcript for {vid}"), \
         patch("agents.transcript_agent.insert_video"), \
         patch("agents.transcript_agent.insert_title_desc"), \
         patch("agents.transcript_agent.embed_title_desc", return_value=[0.1, 0.2, 0.3]), \
         patch("agents.transcript_agent.summaries_collection.update_one"):

        # If agent is strict, it should raise KeyError or ValueError for missing video_id
        with pytest.raises(KeyError):
            transcript_agent(state)

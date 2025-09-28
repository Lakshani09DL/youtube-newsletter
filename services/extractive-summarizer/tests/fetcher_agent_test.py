# tests/test_fetcher_agent.py
import pytest
from unittest.mock import patch
from agents.fetcher_agent import fetch_youtube_videos_agent

# Mock data
mock_videos = [
    {"video_id": "abc123", "title": "Intro to AI"},
    {"video_id": "def456", "title": "AI in Healthcare"}
]

def test_fetch_videos_success():
    state = {"subdomain": "AI research"}

    with patch("agents.fetcher_agent.fetch_videos_for_subdomain", return_value=mock_videos):
        updated_state = fetch_youtube_videos_agent(state)
        assert "videos" in updated_state
        assert len(updated_state["videos"]) == len(mock_videos)
        for video in updated_state["videos"]:
            assert "video_id" in video
            assert "title" in video

def test_missing_subdomain():
    state = {}
    with pytest.raises(ValueError, match="State must contain 'subdomain' key."):
        fetch_youtube_videos_agent(state)

def test_fetch_empty_videos():
    state = {"subdomain": "EmptyTopic"}
    with patch("agents.fetcher_agent.fetch_videos_for_subdomain", return_value=[]):
        updated_state = fetch_youtube_videos_agent(state)
        assert "videos" in updated_state
        assert updated_state["videos"] == []

def test_large_video_list():
    state = {"subdomain": "PopularTopic"}
    large_mock = [{"video_id": f"id{i}", "title": f"title{i}"} for i in range(150)]
    with patch("agents.fetcher_agent.fetch_videos_for_subdomain", return_value=large_mock):
        updated_state = fetch_youtube_videos_agent(state)
        assert len(updated_state["videos"]) == 150

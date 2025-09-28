import pytest
from pytest_mock import MockerFixture

from newagents.transcript_agent import transcript_agent


def test_transcript_agent_attaches_transcript_and_returns_success(mocker: MockerFixture):
    state = {"video_id": "abc123", "other": 42}
    mock_transcript = "This is a valid transcript."

    fetch_mock = mocker.patch(
        "newagents.transcript_agent.fetch_transcript",
        return_value=mock_transcript,
    )
    update_one_mock = mocker.patch(
        "newagents.transcript_agent.summaries_collection.update_one"
    )

    updated_state = transcript_agent(state)

    assert updated_state["status"] == "success"
    assert updated_state["transcript"] == mock_transcript
    assert updated_state["video_id"] == "abc123"
    assert updated_state["other"] == 42

    fetch_mock.assert_called_once_with("abc123")
    update_one_mock.assert_called_once_with(
        {"video_id": "abc123"},
        {"$set": {"transcript": mock_transcript}},
        upsert=True,
    )


def test_transcript_agent_persists_transcript_to_db_with_upsert(mocker: MockerFixture):
    state = {"video_id": "vid_789", "foo": "bar"}
    mock_transcript = "Unit test transcript"

    fetch_mock = mocker.patch(
        "newagents.transcript_agent.fetch_transcript",
        return_value=mock_transcript,
    )
    update_one_mock = mocker.patch(
        "newagents.transcript_agent.summaries_collection.update_one"
    )

    updated_state = transcript_agent(state)

    assert updated_state["status"] == "success"
    assert updated_state["transcript"] == mock_transcript

    fetch_mock.assert_called_once_with("vid_789")
    update_one_mock.assert_called_once_with(
        {"video_id": "vid_789"},
        {"$set": {"transcript": mock_transcript}},
        upsert=True,
    )


def test_transcript_agent_preserves_original_state_keys_on_success(mocker: MockerFixture):
    state = {
        "video_id": "keep_me",
        "user": {"id": 7, "name": "Alice"},
        "tags": ["edu", "ai"],
        "count": 3,
        "flag": False,
        "status": "old_status",
        "transcript": "stale_transcript",
    }
    mock_transcript = "fresh transcript"

    fetch_mock = mocker.patch(
        "newagents.transcript_agent.fetch_transcript",
        return_value=mock_transcript,
    )
    update_one_mock = mocker.patch(
        "newagents.transcript_agent.summaries_collection.update_one"
    )

    updated_state = transcript_agent(state)

    # Existing non-conflicting keys are preserved
    assert updated_state["video_id"] == "keep_me"
    assert updated_state["user"] == {"id": 7, "name": "Alice"}
    assert updated_state["tags"] == ["edu", "ai"]
    assert updated_state["count"] == 3
    assert updated_state["flag"] is False

    # New/overridden keys are set correctly
    assert updated_state["status"] == "success"
    assert updated_state["transcript"] == mock_transcript

    fetch_mock.assert_called_once_with("keep_me")
    update_one_mock.assert_called_once_with(
        {"video_id": "keep_me"},
        {"$set": {"transcript": mock_transcript}},
        upsert=True,
    )


@pytest.mark.parametrize(
    "state",
    [
        {},
        {"video_id": None},
        {"video_id": ""},
        {"video_id": 0},
    ],
)
def test_transcript_agent_missing_video_id_returns_failed_with_message(state, mocker: MockerFixture):
    fetch_mock = mocker.patch("newagents.transcript_agent.fetch_transcript")
    update_one_mock = mocker.patch("newagents.transcript_agent.summaries_collection.update_one")

    updated_state = transcript_agent(state)

    assert updated_state["status"] == "failed"
    assert updated_state["error"] == "Missing video_id in state"
    assert "transcript" not in updated_state

    fetch_mock.assert_not_called()
    update_one_mock.assert_not_called()


@pytest.mark.parametrize("unavailable_value", [None, "", "No transcript available"])
def test_transcript_agent_transcript_unavailable_returns_failed_without_db_write(unavailable_value, mocker: MockerFixture):
    state = {"video_id": "vid_unavail", "keep": True}

    fetch_mock = mocker.patch(
        "newagents.transcript_agent.fetch_transcript",
        return_value=unavailable_value,
    )
    update_one_mock = mocker.patch(
        "newagents.transcript_agent.summaries_collection.update_one"
    )

    updated_state = transcript_agent(state)

    assert updated_state["status"] == "failed"
    assert updated_state["error"] == "Transcript not available"
    assert "transcript" not in updated_state

    fetch_mock.assert_called_once_with("vid_unavail")
    update_one_mock.assert_not_called()
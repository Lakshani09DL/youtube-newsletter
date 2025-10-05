
import pytest
from pytest_mock import MockerFixture
from unittest.mock import call

from newagents.summary_agent import summary_agent


def test_summary_agent_generates_and_stores_both_summaries(mocker: MockerFixture):
    state = {"video_id": "vid123", "other": 42}
    transcript = "This is a transcript."

    find_one_mock = mocker.patch(
        "newagents.summary_agent.summaries_collection.find_one",
        return_value={"video_id": "vid123", "transcript": transcript},
    )

    def gen_effect(*args, **kwargs):
        assert args[0] == transcript
        return "ABS_SUMMARY" if kwargs.get("use_abstractive") else "EXT_SUMMARY"

    gen_mock = mocker.patch(
        "newagents.summary_agent.generate_extractive_summary",
        side_effect=gen_effect,
    )
    store_extractive_mock = mocker.patch("newagents.summary_agent.store_extractive_summary")
    store_abstractive_mock = mocker.patch("newagents.summary_agent.store_abstractive")

    updated_state = summary_agent(state)

    assert updated_state["extractive_summary"] == "EXT_SUMMARY"
    assert updated_state["video_id"] == "vid123"
    assert updated_state["other"] == 42

    find_one_mock.assert_called_once_with({"video_id": "vid123"})
    gen_mock.assert_has_calls(
        [call(transcript), call(transcript, use_abstractive=True)]
    )
    assert gen_mock.call_count == 2

    store_extractive_mock.assert_called_once_with(
        video_id="vid123", extractive_summary="EXT_SUMMARY"
    )
    store_abstractive_mock.assert_called_once_with(
        video_id="vid123", abstractive_summary="ABS_SUMMARY"
    )


def test_summary_agent_calls_generator_with_correct_params(mocker: MockerFixture):
    state = {"video_id": "vid_abc"}
    transcript = "Transcript content."

    mocker.patch(
        "newagents.summary_agent.summaries_collection.find_one",
        return_value={"video_id": "vid_abc", "transcript": transcript},
    )

    def gen_side_effect(*args, **kwargs):
        assert args == (transcript,)
        if kwargs.get("use_abstractive"):
            return "ABS"
        return "EXT"

    gen_mock = mocker.patch(
        "newagents.summary_agent.generate_extractive_summary",
        side_effect=gen_side_effect,
    )
    store_ext_mock = mocker.patch("newagents.summary_agent.store_extractive_summary")
    store_abs_mock = mocker.patch("newagents.summary_agent.store_abstractive")

    updated = summary_agent(state)

    assert updated["extractive_summary"] == "EXT"

    assert gen_mock.call_count == 2
    first_call = gen_mock.call_args_list[0]
    second_call = gen_mock.call_args_list[1]

    assert first_call.args == (transcript,)
    assert first_call.kwargs == {}

    assert second_call.args == (transcript,)
    assert second_call.kwargs == {"use_abstractive": True}

    store_ext_mock.assert_called_once_with(video_id="vid_abc", extractive_summary="EXT")
    store_abs_mock.assert_called_once_with(video_id="vid_abc", abstractive_summary="ABS")


def test_summary_agent_updates_state_with_extractive_only(mocker: MockerFixture):
    state = {
        "video_id": "v-preserve",
        "user": {"id": 1, "name": "Eve"},
        "tags": ["nlp", "ml"],
        "count": 5,
        "flag": True,
    }
    transcript = "A valid transcript for testing."

    mocker.patch(
        "newagents.summary_agent.summaries_collection.find_one",
        return_value={"video_id": "v-preserve", "transcript": transcript},
    )

    def gen_side_effect(*args, **kwargs):
        return "ABS" if kwargs.get("use_abstractive") else "EXT"

    gen_mock = mocker.patch(
        "newagents.summary_agent.generate_extractive_summary",
        side_effect=gen_side_effect,
    )
    store_ext_mock = mocker.patch("newagents.summary_agent.store_extractive_summary")
    store_abs_mock = mocker.patch("newagents.summary_agent.store_abstractive")

    updated_state = summary_agent(state)

    # Only extractive summary should be added to state
    assert updated_state["extractive_summary"] == "EXT"
    assert "abstractive_summary" not in updated_state

    # Existing keys are preserved
    assert updated_state["video_id"] == "v-preserve"
    assert updated_state["user"] == {"id": 1, "name": "Eve"}
    assert updated_state["tags"] == ["nlp", "ml"]
    assert updated_state["count"] == 5
    assert updated_state["flag"] is True

    # Basic interaction checks
    assert gen_mock.call_count == 2
    store_ext_mock.assert_called_once_with(video_id="v-preserve", extractive_summary="EXT")
    store_abs_mock.assert_called_once_with(video_id="v-preserve", abstractive_summary="ABS")


@pytest.mark.parametrize("db_record", [None, {"video_id": "skip_me"}])
def test_summary_agent_skips_when_transcript_missing_or_field_absent(mocker: MockerFixture, db_record):
    state = {"video_id": "skip_me", "keep": True}

    find_one_mock = mocker.patch(
        "newagents.summary_agent.summaries_collection.find_one",
        return_value=db_record,
    )
    gen_mock = mocker.patch("newagents.summary_agent.generate_extractive_summary")
    store_ext_mock = mocker.patch("newagents.summary_agent.store_extractive_summary")
    store_abs_mock = mocker.patch("newagents.summary_agent.store_abstractive")

    updated_state = summary_agent(state)

    assert updated_state is state
    assert "extractive_summary" not in updated_state

    find_one_mock.assert_called_once_with({"video_id": "skip_me"})
    gen_mock.assert_not_called()
    store_ext_mock.assert_not_called()
    store_abs_mock.assert_not_called()
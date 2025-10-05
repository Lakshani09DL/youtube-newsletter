import pytest
from pytest_mock import MockerFixture

from newagents.embedding_agent import embedding_agent


def test_successful_workflow_inserts_embedding_updates_id_and_returns_state(mocker: MockerFixture):
    state = {"video_id": "vid123", "keep": True}

    # Mocks
    mock_video_id_to_uuid = mocker.patch(
        "newagents.embedding_agent.video_id_to_uuid", return_value="uuid-vid123"
    )
    mock_get_video_text = mocker.patch(
        "newagents.embedding_agent.get_video_text",
        return_value=("My Title", "My Description", "2024-05-01"),
    )
    vector_mock = mocker.MagicMock()
    vector_mock.tolist.return_value = [0.1, 0.2, 0.3]
    mock_embed = mocker.patch(
        "newagents.embedding_agent.embed_title_desc",
        return_value=vector_mock,
    )
    mock_insert = mocker.patch("newagents.embedding_agent.insert_title_desc")
    mock_update_embedding_id = mocker.patch("newagents.embedding_agent.update_embedding_id")

    # Execute
    result_state = embedding_agent(state)

    # Assertions on state
    assert result_state is state
    assert result_state["video_id"] == "vid123"
    assert result_state["keep"] is True

    # Call assertions
    mock_video_id_to_uuid.assert_called_once_with("vid123")
    mock_get_video_text.assert_called_once_with("vid123")
    mock_embed.assert_called_once_with("My Title", "My Description")
    vector_mock.tolist.assert_called_once()

    mock_insert.assert_called_once_with(
        video_id="vid123",
        vector=[0.1, 0.2, 0.3],
        metadata={"video_id": "vid123", "published_date": "2024-05-01"},
    )
    mock_update_embedding_id.assert_called_once_with("vid123", "uuid-vid123")


def test_uses_vector_tolist_when_available_before_insert(mocker: MockerFixture):
    state = {"video_id": "v_to_list"}

    # Mocks
    mocker.patch("newagents.embedding_agent.video_id_to_uuid", return_value="uuid-v_to_list")
    mocker.patch(
        "newagents.embedding_agent.get_video_text",
        return_value=("Title TL", "Desc DL", "2024-06-10"),
    )
    vector_mock = mocker.MagicMock()
    vector_mock.tolist.return_value = [0.9, 0.8, 0.7]
    mocker.patch("newagents.embedding_agent.embed_title_desc", return_value=vector_mock)
    mock_insert = mocker.patch("newagents.embedding_agent.insert_title_desc")
    mock_update_embedding_id = mocker.patch("newagents.embedding_agent.update_embedding_id")

    result = embedding_agent(state)

    # Verify tolist was used to convert the vector before insertion
    vector_mock.tolist.assert_called_once()

    mock_insert.assert_called_once()
    call_kwargs = mock_insert.call_args.kwargs
    assert call_kwargs["video_id"] == "v_to_list"
    assert call_kwargs["vector"] == [0.9, 0.8, 0.7]
    assert call_kwargs["vector"] is not vector_mock  # ensure converted to list
    assert call_kwargs["metadata"] == {
        "video_id": "v_to_list",
        "published_date": "2024-06-10",
    }

    mock_update_embedding_id.assert_called_once_with("v_to_list", "uuid-v_to_list")
    assert result is state


def test_missing_video_id_raises_keyerror_before_try_block(mocker: MockerFixture):
    state = {}

    mock_video_id_to_uuid = mocker.patch("newagents.embedding_agent.video_id_to_uuid")
    mock_get_video_text = mocker.patch("newagents.embedding_agent.get_video_text")
    mock_embed = mocker.patch("newagents.embedding_agent.embed_title_desc")
    mock_insert = mocker.patch("newagents.embedding_agent.insert_title_desc")
    mock_update_embedding_id = mocker.patch("newagents.embedding_agent.update_embedding_id")

    with pytest.raises(KeyError) as excinfo:
        embedding_agent(state)

    assert excinfo.value.args[0] == "video_id"

    mock_video_id_to_uuid.assert_not_called()
    mock_get_video_text.assert_not_called()
    mock_embed.assert_not_called()
    mock_insert.assert_not_called()
    mock_update_embedding_id.assert_not_called()


def test_update_embedding_id_failure_returns_error_after_insert(mocker: MockerFixture):
    state = {"video_id": "vid_err", "keep": True}

    mock_video_id_to_uuid = mocker.patch(
        "newagents.embedding_agent.video_id_to_uuid", return_value="uuid-vid_err"
    )
    mock_get_video_text = mocker.patch(
        "newagents.embedding_agent.get_video_text", return_value=("Title", "Desc", "2024-07-01")
    )
    mock_embed = mocker.patch(
        "newagents.embedding_agent.embed_title_desc", return_value=[0.4, 0.5, 0.6]
    )
    mock_insert = mocker.patch("newagents.embedding_agent.insert_title_desc")
    mock_update_embedding_id = mocker.patch(
        "newagents.embedding_agent.update_embedding_id",
        side_effect=Exception("supabase update failed"),
    )

    result = embedding_agent(state)

    assert result == {"error": "supabase update failed"}

    mock_video_id_to_uuid.assert_called_once_with("vid_err")
    mock_get_video_text.assert_called_once_with("vid_err")
    mock_embed.assert_called_once_with("Title", "Desc")
    mock_insert.assert_called_once_with(
        video_id="vid_err",
        vector=[0.4, 0.5, 0.6],
        metadata={"video_id": "vid_err", "published_date": "2024-07-01"},
    )
    mock_update_embedding_id.assert_called_once_with("vid_err", "uuid-vid_err")


def test_embedder_failure_returns_error_and_avoids_insert_and_update(mocker: MockerFixture):
    state = {"video_id": "vid_fail"}

    mock_video_id_to_uuid = mocker.patch(
        "newagents.embedding_agent.video_id_to_uuid", return_value="uuid-vid_fail"
    )
    mock_get_video_text = mocker.patch(
        "newagents.embedding_agent.get_video_text",
        return_value=("TitleFail", "DescFail", "2024-08-08"),
    )
    mock_embed = mocker.patch(
        "newagents.embedding_agent.embed_title_desc",
        side_effect=Exception("embedding failed"),
    )
    mock_insert = mocker.patch("newagents.embedding_agent.insert_title_desc")
    mock_update = mocker.patch("newagents.embedding_agent.update_embedding_id")

    result = embedding_agent(state)

    assert result == {"error": "embedding failed"}

    mock_video_id_to_uuid.assert_called_once_with("vid_fail")
    mock_get_video_text.assert_called_once_with("vid_fail")
    mock_embed.assert_called_once_with("TitleFail", "DescFail")
    mock_insert.assert_not_called()
    mock_update.assert_not_called()
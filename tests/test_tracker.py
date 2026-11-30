from unittest.mock import patch

import pytest

from easypost.constant import (
    _FILTERS_KEY,
    _TEST_FAILED_INTENTIONALLY_ERROR,
    NO_MORE_PAGES_ERROR,
)
from easypost.models import Tracker


@pytest.mark.vcr()
def test_tracker_create(test_client):
    tracker = test_client.tracker.create(tracking_code="EZ1000000001")

    assert isinstance(tracker, Tracker)
    assert str.startswith(tracker.id, "trk_")
    assert tracker.status == "pre_transit"


@pytest.mark.vcr()
def test_tracker_retrieve(test_client):
    tracker = test_client.tracker.create(tracking_code="EZ1000000001")

    retrieved_tracker = test_client.tracker.retrieve(tracker.id)

    assert isinstance(retrieved_tracker, Tracker)
    # status changes between creation and retrieval, so we can't compare the whole object
    assert retrieved_tracker.id == tracker.id


@pytest.mark.vcr()
def test_tracker_all(page_size, test_client):
    trackers = test_client.tracker.all(page_size=page_size)

    trackers_array = trackers["trackers"]

    assert len(trackers_array) <= page_size
    assert trackers["has_more"] is not None
    assert all(isinstance(tracker, Tracker) for tracker in trackers_array)


@pytest.mark.vcr()
def test_tracker_retrieve_batch(page_size, test_client):
    tracker = test_client.tracker.create(tracking_code="EZ1000000001")

    trackers = test_client.tracker.retrieve_batch(tracking_codes=[tracker.tracking_code])

    trackers_array = trackers["trackers"]

    assert all(isinstance(tracker, Tracker) for tracker in trackers_array)


@pytest.mark.vcr()
def test_tracker_get_next_page(page_size, test_client):
    try:
        first_page = test_client.tracker.all(page_size=page_size)
        next_page = test_client.tracker.get_next_page(trackers=first_page, page_size=page_size)

        first_id_of_first_page = first_page["trackers"][0].id
        first_id_of_second_page = next_page["trackers"][0].id

        assert first_id_of_first_page != first_id_of_second_page

        # Verify that the filters are being passed along for behind-the-scenes reference
        assert first_page[_FILTERS_KEY] == next_page[_FILTERS_KEY]
    except Exception as e:
        if e.message != NO_MORE_PAGES_ERROR:
            raise Exception(_TEST_FAILED_INTENTIONALLY_ERROR)


@pytest.mark.vcr()
def test_tracker_delete(test_client):
    tracker = test_client.tracker.create(tracking_code="EZ1000000001")

    # Nothing gets returned here, simply ensure no error gets raised
    test_client.tracker.delete(tracker.id)


@pytest.mark.vcr()  # Cassette not needed due to mocking, but used to avoid making real bogus API calls
def test_tracker_get_next_page_keeps_tracking_codes(test_client):
    first_page_response = {"trackers": [{"id": "trk_123"}], "has_more": True}

    with patch("easypost.requestor.Requestor.request", return_value=first_page_response):
        first_page = test_client.tracker.all(tracking_codes=["EZ1000000001"], page_size=1)

    with patch("easypost.requestor.Requestor.request", return_value=first_page_response) as mock_request:
        test_client.tracker.get_next_page(trackers=first_page, page_size=1)

    params = mock_request.call_args.kwargs["params"]
    assert params["tracking_codes[]"] == ["EZ1000000001"]

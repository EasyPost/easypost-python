from unittest.mock import patch

import pytest

from easypost.constant import (
    _FILTERS_KEY,
    _TEST_FAILED_INTENTIONALLY_ERROR,
    NO_MORE_PAGES_ERROR,
)
from easypost.models import Report


@pytest.mark.vcr()
def test_report_create_report(report_type, report_date, test_client):
    report = test_client.report.create(
        type=report_type,
        start_date=report_date,
        end_date=report_date,
    )

    assert isinstance(report, Report)
    assert str.startswith(report.id, "shprep_")


@pytest.mark.vcr()
def test_report_create_with_additional_columns(report_type, report_date, test_client):
    report = test_client.report.create(
        type=report_type,
        start_date=report_date,
        end_date=report_date,
        additional_columns=["from_name", "from_company"],
    )

    # Reports are queued, so we can't wait for completion.
    # Verifying columns would require parsing CSV. Verify correct parameters via URL in cassette
    assert isinstance(report, Report)


@pytest.mark.vcr()
def test_report_create_with_columns(report_type, report_date, test_client):
    report = test_client.report.create(
        type=report_type,
        start_date=report_date,
        end_date=report_date,
        columns=["usps_zone"],
    )

    # Reports are queued, so we can't wait for completion.
    # Verifying columns would require parsing CSV. Verify correct parameters via URL in cassette
    assert isinstance(report, Report)


@pytest.mark.vcr()
def test_report_retrieve_shipment_report(report_type, report_date, test_client):
    report = test_client.report.create(
        type=report_type,
        start_date=report_date,
        end_date=report_date,
    )

    retrieved_report = test_client.report.retrieve(report.id)

    assert isinstance(retrieved_report, Report)
    assert report.start_date == retrieved_report.start_date
    assert report.end_date == retrieved_report.end_date


@pytest.mark.vcr()
def test_report_all(report_type, page_size, test_client):
    reports = test_client.report.all(type=report_type, page_size=page_size)

    reports_array = reports["reports"]

    assert len(reports_array) <= page_size
    assert reports["has_more"] is not None
    assert all(isinstance(report, Report) for report in reports_array)


@pytest.mark.vcr()
def test_report_get_next_page(report_type, page_size, test_client):
    try:
        first_page = test_client.report.all(type=report_type, page_size=page_size)
        next_page = test_client.report.get_next_page(reports=first_page, page_size=page_size)

        first_id_of_first_page = first_page["reports"][0].id
        first_id_of_second_page = next_page["reports"][0].id

        assert first_id_of_first_page != first_id_of_second_page

        # Verify that the filters are being passed along for behind-the-scenes reference
        assert first_page[_FILTERS_KEY] == next_page[_FILTERS_KEY]

        # Verify that the report type is being passed along for behind-the-scenes reference
        assert first_page["filters"]["type"] == report_type
        assert next_page["filters"]["type"] == report_type
    except Exception as e:
        if e.message != NO_MORE_PAGES_ERROR:
            raise Exception(_TEST_FAILED_INTENTIONALLY_ERROR)


@pytest.mark.vcr()  # Cassette not needed due to mocking, but used to avoid making real bogus API calls
def test_report_get_next_page_keeps_date_filters(test_client):
    first_page_response = {"reports": [{"id": "shprep_123"}], "has_more": True}

    with patch("easypost.requestor.Requestor.request", return_value=first_page_response):
        first_page = test_client.report.all(
            type="shipment", start_datetime="2026-01-01", end_datetime="2026-01-31", page_size=1
        )

    with patch("easypost.requestor.Requestor.request", return_value=first_page_response) as mock_request:
        test_client.report.get_next_page(reports=first_page, page_size=1)

    params = mock_request.call_args.kwargs["params"]
    assert params["start_datetime"] == "2026-01-01"
    assert params["end_datetime"] == "2026-01-31"

from typing import (
    Any,
    Optional,
)

from easypost.constant import _FILTERS_KEY
from easypost.easypost_object import convert_to_easypost_object
from easypost.models import Address
from easypost.requestor import (
    RequestMethod,
    Requestor,
)
from easypost.services.base_service import BaseService


class AddressService(BaseService):
    def __init__(self, client):
        self._client = client
        self._model_class = Address.__name__

    def create(
        self,
        verify: Optional[bool] = None,
        verify_strict: Optional[bool] = None,
        verify_carrier: Optional[str] = None,
        **params,
    ) -> Address:
        """Create an Address."""
        url = self._class_url(self._model_class)
        wrapped_params = {self._snakecase_name(self._model_class): params}  # type: dict[str, Any]

        if verify:
            wrapped_params["verify"] = verify
        if verify_strict:
            wrapped_params["verify_strict"] = verify_strict
        if verify_carrier:
            wrapped_params["verify_carrier"] = verify_carrier

        response = Requestor(self._client).request(method=RequestMethod.POST, url=url, params=wrapped_params)

        return convert_to_easypost_object(response=response)

    def all(self, **params) -> dict[str, Any]:
        """Retrieve a list of Addresses."""
        filters = {
            "key": "addresses",
            "start_datetime": params.get("start_datetime"),
            "end_datetime": params.get("end_datetime"),
        }

        return self._all_resources(self._model_class, filters, **params)

    def retrieve(self, id) -> Address:
        """Retrieve an Address."""
        return self._retrieve_resource(self._model_class, id)

    def create_and_verify(self, verify_carrier: Optional[str] = None, **params) -> Address:
        """Create and verify an Address in one call."""
        url = f"{self._class_url('address')}/create_and_verify"
        wrapped_params = {self._snakecase_name(self._model_class): params}  # type: dict[str, Any]

        if verify_carrier:
            wrapped_params["verify_carrier"] = verify_carrier

        response = Requestor(self._client).request(method=RequestMethod.POST, url=url, params=wrapped_params)

        return convert_to_easypost_object(response=response["address"])

    def verify(self, id) -> Address:
        """Verify an already created Address."""
        url = f"{self._instance_url('address', id)}/verify"

        response = Requestor(self._client).request(method=RequestMethod.GET, url=url)

        return convert_to_easypost_object(response=response["address"])

    def get_next_page(
        self,
        addresses: dict[str, Any],
        page_size: int,
        optional_params: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Retrieve the next page of the list Addresses response."""
        self._check_has_next_page(collection=addresses)

        params = {
            "before_id": addresses["addresses"][-1].id,
            "page_size": page_size,
            "start_datetime": addresses.get(_FILTERS_KEY, {}).get("start_datetime"),
            "end_datetime": addresses.get(_FILTERS_KEY, {}).get("end_datetime"),
        }

        if optional_params:
            params.update(optional_params)

        return self.all(**params)

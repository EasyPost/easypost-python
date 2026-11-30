from copy import deepcopy
from typing import (
    Any,
    Optional,
)

from easypost.constant import (
    _FILTERS_KEY,
)
from easypost.easypost_object import convert_to_easypost_object
from easypost.models import User
from easypost.requestor import (
    RequestMethod,
    Requestor,
)
from easypost.services.base_service import BaseService


class ReferralCustomerService(BaseService):
    def __init__(self, client):
        self._client = client
        self._model_class = User.__name__

    def create(self, **params) -> User:
        """Create a referral customer.

        This function requires the Partner User's API key.
        """
        wrapped_params = {"user": params}

        response = Requestor(self._client).request(
            method=RequestMethod.POST,
            url="/referral_customers",
            params=wrapped_params,
        )

        return convert_to_easypost_object(response=response)

    def update_email(self, id: str, email: str) -> None:
        """Update a referral customer.

        This function requires the Partner User's API key.
        """
        url = f"/referral_customers/{id}"
        wrapped_params = {
            "user": {
                "email": email,
            }
        }

        Requestor(self._client).request(
            method=RequestMethod.PUT,
            url=url,
            params=wrapped_params,
        )

    def all(self, **params) -> dict[str, Any]:
        """Retrieve a list of referral customers.

        This function requires the Partner User's API key.
        """
        filters = {
            "key": "referral_customers",
            "start_datetime": params.get("start_datetime"),
            "end_datetime": params.get("end_datetime"),
        }

        url = "/referral_customers"

        response = Requestor(self._client).request(method=RequestMethod.GET, url=url, params=params)

        response[_FILTERS_KEY] = filters  # Save the filters used to reference in potential get_next_page call

        return convert_to_easypost_object(response=response)

    def get_next_page(
        self,
        referral_customers: dict[str, Any],
        page_size: int,
        optional_params: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Retrieve next page of referral customers."""
        self._check_has_next_page(collection=referral_customers)

        params = {
            "before_id": referral_customers["referral_customers"][-1].id,
            "page_size": page_size,
            "start_datetime": referral_customers.get(_FILTERS_KEY, {}).get("start_datetime"),
            "end_datetime": referral_customers.get(_FILTERS_KEY, {}).get("end_datetime"),
        }

        if optional_params:
            params.update(optional_params)

        return self.all(**params)

    def add_credit_card_from_stripe(
        self,
        referral_api_key: str,
        payment_method_id: str,
        priority: str = "primary",
    ) -> dict[str, Any]:
        """Add a credit card to EasyPost for a ReferralCustomer with a payment method ID from Stripe.

        This function requires the ReferralCustomer User's API key.
        """
        params = {
            "credit_card": {
                "payment_method_id": payment_method_id,
                "priority": priority,
            }
        }

        # Override the API key to use the referral's for this single request
        referral_client = deepcopy(self._client)
        referral_client.api_key = referral_api_key

        response = Requestor(referral_client).request(
            method=RequestMethod.POST,
            params=params,
            url="/credit_cards",
        )

        return convert_to_easypost_object(response)

    def add_bank_account_from_stripe(
        self,
        referral_api_key: str,
        financial_connections_id: str,
        mandate_data: dict[str, Any],
        priority: str = "primary",
    ) -> dict[str, Any]:
        """Add a bank account to EasyPost for a ReferralCustomer.

        This function requires the ReferralCustomer User's API key.
        """
        params = {
            "financial_connections_id": financial_connections_id,
            "mandate_data": mandate_data,
            "priority": priority,
        }

        # Override the API key to use the referral's for this single request
        referral_client = deepcopy(self._client)
        referral_client.api_key = referral_api_key

        response = Requestor(referral_client).request(
            method=RequestMethod.POST,
            params=params,
            url="/bank_accounts",
        )

        return convert_to_easypost_object(response)

    def retrieve_easypost_stripe_api_key(self) -> str:
        """Retrieve EasyPost's Stripe public API key."""
        public_key = Requestor(self._client).request(
            method=RequestMethod.GET,
            url="/partners/stripe_public_key",
        )

        return public_key.get("public_key", "")

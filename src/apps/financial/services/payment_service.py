import logging
import uuid
from django.db import transaction
from django.shortcuts import render
from django.urls import reverse
from azbankgateways import bankfactories
from azbankgateways.exceptions import AZBankGatewaysException
from apps.core.services.base_service import BaseService
from ..models import Payment as PaymentModel

logger = logging.getLogger(__name__)


class PaymentService(BaseService):
    requires_model = False
    
    def __init__(
        self,
        request,
        amount,
        callback_url,
        payment_for=None,
        object_id_for=None,
    ):
        super().__init__(user=request.user if request else None, request=request)
        self.amount = amount
        self.callback_url = callback_url
        self.payment_for = payment_for
        self.object_id_for = object_id_for

    def go_to_gateway(self, *, as_json=False):
        try:
            bank = self._build_bank()
            bank_record = bank.ready()
            self._save_payment(bank_record)
        except AZBankGatewaysException as e:
            logger.critical("Bank gateway error: %s", e)
            return self._error(as_json, "خطا در ارتباط با درگاه پرداخت.")

        gateway = bank.get_gateway()
        return self._success(as_json, gateway)

    def _build_bank(self):
        factory = bankfactories.BankFactory()
        bank = factory.auto_create()
        bank.set_request(self.request)
        bank.set_amount(self.amount)
        bank.set_client_callback_url(reverse(self.callback_url))
        if self.user and self.user.mobile:
            bank.set_mobile_number(self.user.mobile)
        return bank

    @transaction.atomic
    def _save_payment(self, bank_record):
        return PaymentModel.objects.create(
            user=self.user,
            result=bank_record,
            final_amount=self.amount,
            payment_for=self.payment_for,
            object_id_for=self.object_id_for,
            tracking_code=bank_record.tracking_code,
        )

    def _success(self, as_json, gateway):
        if as_json:
            return {"success": True, "gateway": gateway}
        return render(self.request, "financial/redirect_to_bank.html", gateway)

    def _error(self, as_json, message):
        if self.user:
            try:
                PaymentModel.objects.create(
                    user=self.user,
                    final_amount=self.amount,
                    payment_for=self.payment_for,
                    object_id_for=self.object_id_for,
                    tracking_code=f"FAILED-{uuid.uuid4().hex[:16]}",
                )
            except Exception as e:
                logger.exception("Failed to log failed payment: %s", e)
        if as_json:
            return {"success": False, "message": message}
        return render(self.request, "financial/redirect_to_bank.html", {})
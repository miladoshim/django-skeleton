from django.db import transaction
from django.utils import timezone
from apps.core.services.base_service import BaseService
from .payment_service import PaymentService
from ..models import Wallet, WalletTransaction, PaymentFor, Payment


class WalletService(BaseService):
    model = Wallet

    def initiate_charge(self, request, user, amount):
        return PaymentService(
            request=request,
            amount=amount,
            payment_for=PaymentFor.WALLET_CHARGE,
            callback_url="apps.accounts:dashboard_financial_wallet_charge_callback",
        ).go_to_gateway()

    @transaction.atomic
    def process_callback(self, user, bank_record):
        payment = Payment.objects.filter(
            tracking_code=bank_record.tracking_code,
            user=user,
        ).first()
        if not payment:
            return False, "این تراکنش متعلق به شما نیست."

        amount = int(bank_record.amount)

        tx, _ = WalletTransaction.objects.select_for_update().get_or_create(
            tracking_code=bank_record.tracking_code,
            defaults={
                "user": user,
                "amount": amount,
                "is_processed": False,
            },
        )

        if tx.is_processed:
            return True, "این تراکنش قبلاً پردازش شده است."

        if not bank_record.is_success:
            return False, (
                "پرداخت با شکست مواجه شده است. اگر پول کم شده است "
                "ظرف مدت ۴۸ ساعت پول به حساب شما بازخواهد گشت."
            )

        user.wallet.charge(amount)
        tx.is_processed = True
        tx.processed_at = timezone.now()
        tx.save(update_fields=["is_processed", "processed_at"])

        return True, f"کیف شما به مبلغ {amount:,} تومان شارژ شد."
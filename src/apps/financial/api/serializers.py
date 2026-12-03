from rest_framework import serializers
from utils import validators
from ..models import GiftCode, IrBank, Payment, Payout, CoachIncome, UserBank


class PaymentSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Payment
        fields = ["price", "url"]


class PayoutSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Payout
        fields = ["price", "url"]


class IrBankSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = IrBank
        fields = ["price", "url"]


class UserBankSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBank
        fields = ["title", "cart_number", "shaba_number", "bank"]

        def validate_cart_number(self, value):
            if validators.validate_card_number(value):
                return value
            raise serializers.ValidationError("Invalid card number")

        def validate_shaba_number(self, value):
            if validators.validate_shaba(value):
                return value
            raise serializers.ValidationError("Invalid shaba number")


class GiftCodeSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = GiftCode
        fields = ["price", "url"]


class CoachIncomeSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = CoachIncome
        fields = ["price", "url"]
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Product
from core.exceptions import ConflictError

from .linking import create_link_code, unlink_discord
from .models import DiscordAccount, StockAlert
from .serializers import DiscordStatusSerializer, LinkCodeSerializer


class LinkCodeView(APIView):
    def post(self, request):
        account = create_link_code(request.user)
        data = LinkCodeSerializer(account).data
        data["invite_url"] = settings.DISCORD_INVITE_URL
        return Response(data, status=status.HTTP_201_CREATED)


class DiscordLinkView(APIView):
    def get(self, request):
        account = DiscordAccount.objects.filter(user=request.user).first()
        if account is None:
            account = DiscordAccount(user=request.user)
        data = DiscordStatusSerializer(account).data
        data["invite_url"] = settings.DISCORD_INVITE_URL
        return Response(data)

    def delete(self, request):
        if not unlink_discord(request.user):
            raise NotFound("Discord не прив'язаний до цього акаунта.")
        return Response(status=status.HTTP_204_NO_CONTENT)


class StockAlertView(APIView):
    def get(self, request, pk):
        get_object_or_404(Product, pk=pk, is_active=True)
        alerts = StockAlert.objects.filter(user=request.user, product_id=pk)
        return Response({"subscribed": alerts.exists(), "linked": self.is_linked(request.user)})

    @transaction.atomic
    def post(self, request, pk):
        product = get_object_or_404(Product.objects.select_for_update(), pk=pk, is_active=True)
        if not self.is_linked(request.user):
            raise ConflictError("Спочатку прив’яжіть Discord у профілі.")
        if product.stock > 0:
            raise ConflictError("Товар уже є в наявності.")
        _, created = StockAlert.objects.get_or_create(user=request.user, product=product)
        return Response({"subscribed": True}, status=201 if created else 200)

    def delete(self, request, pk):
        StockAlert.objects.filter(user=request.user, product_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def is_linked(user):
        return DiscordAccount.objects.filter(user=user, discord_id__isnull=False).exists()

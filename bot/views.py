from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from .linking import create_link_code, unlink_discord
from .models import DiscordAccount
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

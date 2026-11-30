from rest_framework import serializers


class LinkCodeSerializer(serializers.Serializer):
    code = serializers.CharField(source="link_code")
    expires_at = serializers.DateTimeField(source="code_expires_at")


class DiscordStatusSerializer(serializers.Serializer):
    linked = serializers.BooleanField(source="is_linked")
    linked_at = serializers.DateTimeField(allow_null=True)

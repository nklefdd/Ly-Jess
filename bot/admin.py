from django.contrib import admin

from .models import DiscordAccount


@admin.register(DiscordAccount)
class DiscordAccountAdmin(admin.ModelAdmin):
    list_display = ["user", "discord_id", "linked_at"]
    search_fields = ["user__username", "discord_id"]
    readonly_fields = ["link_code", "code_expires_at", "linked_at"]

from django.conf import settings
from django.db import models


class EveCharacter(models.Model):
    character_id = models.BigIntegerField(primary_key=True)
    character_name = models.CharField(max_length=255)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="characters", )
    access_token = models.TextField(blank=True, default="")
    refresh_token = models.TextField(blank=True, default="")
    token_expiry = models.DateTimeField(null=True, blank=True)
    scopes = models.TextField(blank=True, default="")
    corporation_id = models.BigIntegerField(null=True, blank=True)
    corporation_name = models.CharField(max_length=255, blank=True, default="")
    alliance_id = models.BigIntegerField(null=True, blank=True)
    alliance_name = models.CharField(max_length=255, blank=True, default="")
    owner_hash = models.CharField(max_length=255, blank=True, default="")
    is_active = models.BooleanField(default=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["character_name"]
        indexes = [
            models.Index(fields=["owner", "is_active"], name="idx_char_owner_active"),
        ]

    def __str__(self):
        return self.character_name

    @property
    def portrait_url(self):
        return f"{settings.EVE_IMAGE_SERVER}/characters/{self.character_id}/portrait?size=64"

    @property
    def portrait_url_32(self):
        return f"{settings.EVE_IMAGE_SERVER}/characters/{self.character_id}/portrait?size=32"

    @property
    def corporation_logo_url(self):
        if self.corporation_id:
            return f"{settings.EVE_IMAGE_SERVER}/corporations/{self.corporation_id}/logo?size=512"
        return ""

    @property
    def alliance_logo_url(self):
        if self.alliance_id:
            return f"{settings.EVE_IMAGE_SERVER}/alliances/{self.alliance_id}/logo?size=512"
        return ""


class ActiveBooster(models.Model):
    """A booster the user manually flagged as currently in use, with expiry."""

    character = models.OneToOneField(
        EveCharacter, on_delete=models.CASCADE, related_name="active_booster",
    )
    booster_type = models.ForeignKey("universe.EveType", on_delete=models.PROTECT)
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    notified = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["expires_at", "notified"]),
        ]

    def __str__(self):
        return f"{self.booster_type.name} on {self.character.character_name}"

from django.conf import settings
from django.db import models


class CharacterGroup(models.Model):
    """A named group of characters on the dashboard."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="character_groups", )
    name = models.CharField(max_length=100)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class CharacterGroupMembership(models.Model):
    """Assigns a character to a group with a sort position."""

    group = models.ForeignKey(CharacterGroup, on_delete=models.CASCADE, related_name="memberships")
    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="group_memberships", )
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "character__character_name"]
        unique_together = ("group", "character")

    def __str__(self):
        return f"{self.character} in {self.group}"

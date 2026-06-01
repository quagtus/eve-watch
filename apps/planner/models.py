from django.conf import settings
from django.db import models


class SkillPlan(models.Model):
    """A user's skill training plan."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="skill_plans")
    name = models.CharField(max_length=255, default="My Skill Plan")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "-updated_at"], name="idx_plan_owner_updated"),
        ]

    def __str__(self):
        return f"{self.name} ({self.owner})"


class SkillPlanEntry(models.Model):
    """A skill entry in a plan."""

    plan = models.ForeignKey(SkillPlan, on_delete=models.CASCADE, related_name="entries")
    skill_type = models.ForeignKey("universe.EveType", on_delete=models.CASCADE)
    target_level = models.IntegerField(default=5)
    is_prerequisite = models.BooleanField(default=False, help_text="Auto-added as a prerequisite")
    sort_order = models.IntegerField(default=0)

    class Meta:
        unique_together = ("plan", "skill_type", "target_level")
        ordering = ["sort_order", "skill_type__name"]
        indexes = [
            models.Index(fields=["plan", "sort_order"], name="idx_entry_plan_sort"),
        ]

    def __str__(self):
        return f"{self.skill_type.name} {self.target_level}"


class SkillPlanCharacter(models.Model):
    """Binds a character to a skill plan for tracking completion."""

    plan = models.ForeignKey(SkillPlan, on_delete=models.CASCADE, related_name="character_bindings")
    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="skill_plan_bindings")

    class Meta:
        unique_together = ("plan", "character")

    def __str__(self):
        return f"{self.character.character_name} → {self.plan.name}"

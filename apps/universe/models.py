from django.conf import settings
from django.db import models


class EveCategory(models.Model):
    """Top-level grouping of EVE items (e.g., Ship, Module, Skill)."""

    category_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    published = models.BooleanField(default=False)
    icon_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_category"
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EveGroup(models.Model):
    """Sub-grouping within a category (e.g., Frigate, Cruiser within Ship)."""

    group_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    category = models.ForeignKey(EveCategory, on_delete=models.CASCADE, related_name="groups")
    published = models.BooleanField(default=False)
    icon_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_group"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EveMarketGroup(models.Model):
    """Hierarchical market browser tree structure."""

    market_group_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    parent_group = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    icon_id = models.IntegerField(null=True, blank=True)
    has_types = models.BooleanField(default=False)

    class Meta:
        db_table = "eve_market_group"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EveUnit(models.Model):
    """Unit of measurement for dogma attributes (e.g., m/s, HP, MW)."""

    unit_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "eve_unit"
        ordering = ["name"]

    def __str__(self):
        return self.display_name or self.name


class EveMetaGroup(models.Model):
    """Meta grouping (Tech I, Tech II, Faction, etc.)."""

    meta_group_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    icon_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_meta_group"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EveDogmaAttribute(models.Model):
    """Game mechanic attribute definition (e.g., shieldCapacity, maxVelocity)."""

    attribute_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")
    default_value = models.FloatField(null=True, blank=True)
    published = models.BooleanField(default=False)
    stackable = models.BooleanField(default=False)
    high_is_good = models.BooleanField(default=False)
    unit = models.ForeignKey(EveUnit, null=True, blank=True, on_delete=models.SET_NULL)
    icon_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_dogma_attribute"
        ordering = ["name"]

    def __str__(self):
        return self.display_name or self.name


class EveDogmaEffect(models.Model):
    """Game mechanic effect definition."""

    effect_id = models.IntegerField(primary_key=True)
    effect_name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    effect_category = models.IntegerField(null=True, blank=True)
    published = models.BooleanField(default=False)

    class Meta:
        db_table = "eve_dogma_effect"
        ordering = ["effect_name"]

    def __str__(self):
        return self.effect_name


class EveType(models.Model):
    """An EVE Online item type (ship, module, skill, ammo, etc.)."""

    type_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True, default="")
    group = models.ForeignKey(EveGroup, on_delete=models.CASCADE, related_name="types")
    category = models.ForeignKey(EveCategory, on_delete=models.CASCADE, related_name="types")
    market_group = models.ForeignKey(EveMarketGroup, null=True, blank=True, on_delete=models.SET_NULL, related_name="types", )
    meta_group = models.ForeignKey(EveMetaGroup, null=True, blank=True, on_delete=models.SET_NULL)
    published = models.BooleanField(default=False)
    volume = models.FloatField(null=True, blank=True)
    packaged_volume = models.FloatField(null=True, blank=True)
    mass = models.FloatField(null=True, blank=True)
    capacity = models.FloatField(null=True, blank=True)
    base_price = models.FloatField(null=True, blank=True)
    portion_size = models.IntegerField(null=True, blank=True)
    icon_id = models.IntegerField(null=True, blank=True)
    graphic_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_type"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def icon_url(self):
        return f"{settings.EVE_IMAGE_SERVER}/types/{self.type_id}/icon"

    @property
    def render_url(self):
        return f"{settings.EVE_IMAGE_SERVER}/types/{self.type_id}/render"

    @property
    def is_skill(self):
        return hasattr(self, "skill_details")


class EveTypeDogmaAttribute(models.Model):
    """A dogma attribute value for a specific type."""

    eve_type = models.ForeignKey(EveType, on_delete=models.CASCADE, related_name="dogma_attributes")
    attribute = models.ForeignKey(EveDogmaAttribute, on_delete=models.CASCADE)
    value = models.FloatField()

    class Meta:
        db_table = "eve_type_dogma_attribute"
        unique_together = ("eve_type", "attribute")

    def __str__(self):
        return f"{self.eve_type.name}: {self.attribute.name} = {self.value}"


class EveTypeDogmaEffect(models.Model):
    """A dogma effect assigned to a specific type."""

    eve_type = models.ForeignKey(EveType, on_delete=models.CASCADE, related_name="dogma_effects")
    effect = models.ForeignKey(EveDogmaEffect, on_delete=models.CASCADE)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "eve_type_dogma_effect"
        unique_together = ("eve_type", "effect")

    def __str__(self):
        return f"{self.eve_type.name}: {self.effect.effect_name}"


class EveSkill(models.Model):
    """Skill-specific data derived from EVE Ref."""

    eve_type = models.OneToOneField(EveType, primary_key=True, on_delete=models.CASCADE, related_name="skill_details")
    training_time_multiplier = models.FloatField(null=True, blank=True)
    primary_attribute = models.CharField(max_length=50, blank=True, default="")
    secondary_attribute = models.CharField(max_length=50, blank=True, default="")
    can_not_be_trained_on_trial = models.BooleanField(default=False)

    # Dogma attribute IDs for primary/secondary (for SP calculation)
    primary_attribute_id = models.IntegerField(null=True, blank=True)
    secondary_attribute_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "eve_skill"
        ordering = ["eve_type__name"]

    def __str__(self):
        return f"{self.eve_type.name} (x{self.training_time_multiplier})"


class EveTypeRequiredSkill(models.Model):
    """Skill requirement for using/flying a type."""

    eve_type = models.ForeignKey(EveType, on_delete=models.CASCADE, related_name="required_skills")
    skill_type = models.ForeignKey(EveType, on_delete=models.CASCADE, related_name="required_by")
    level = models.IntegerField()

    class Meta:
        db_table = "eve_type_required_skill"
        unique_together = ("eve_type", "skill_type")
        ordering = ["skill_type__name"]

    def __str__(self):
        return f"{self.eve_type.name} requires {self.skill_type.name} {self.level}"

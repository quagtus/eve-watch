from django.db import models


class Colony(models.Model):
    """A character's planetary colony."""

    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="colonies", )
    planet_id = models.IntegerField()
    planet_name = models.CharField(max_length=255, blank=True, default="")
    planet_type = models.CharField(max_length=50)
    solar_system_id = models.IntegerField()
    solar_system_name = models.CharField(max_length=255, blank=True, default="")
    upgrade_level = models.IntegerField(default=0)
    num_pins = models.IntegerField(default=0)
    last_update = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("character", "planet_id")
        verbose_name_plural = "colonies"
        ordering = ["solar_system_name", "planet_name"]

    def __str__(self):
        name = self.planet_name or f"Planet {self.planet_id}"
        return f"{name} ({self.planet_type})"

    @property
    def planet_type_display(self):
        return self.planet_type.replace("_", " ").title()


class ExtractorPin(models.Model):
    """An extractor control unit on a colony."""

    colony = models.ForeignKey(Colony, on_delete=models.CASCADE, related_name="extractors")
    pin_id = models.BigIntegerField()
    type_id = models.IntegerField()
    type_name = models.CharField(max_length=255, blank=True, default="")
    product_type_id = models.IntegerField(null=True, blank=True)
    product_name = models.CharField(max_length=255, blank=True, default="")
    expiry_time = models.DateTimeField(null=True, blank=True)
    install_time = models.DateTimeField(null=True, blank=True)
    cycle_time = models.IntegerField(null=True, blank=True, help_text="Seconds per cycle")
    qty_per_cycle = models.IntegerField(null=True, blank=True)
    head_count = models.IntegerField(default=0)

    class Meta:
        unique_together = ("colony", "pin_id")
        ordering = ["expiry_time"]

    def __str__(self):
        product = self.product_name or f"Type {self.product_type_id}"
        return f"Extractor: {product} on {self.colony}"

    @property
    def is_expired(self):
        if not self.expiry_time:
            return True
        from django.utils import timezone
        return self.expiry_time <= timezone.now()

    @property
    def status(self):
        """Return 'active', 'expiring', or 'expired'."""
        if not self.expiry_time:
            return "expired"
        from django.utils import timezone
        now = timezone.now()
        if self.expiry_time <= now:
            return "expired"
        remaining = (self.expiry_time - now).total_seconds()
        if remaining < 3600:  # < 1 hour
            return "expiring"
        return "active"

from django.core.management.base import BaseCommand

from apps.universe.models import EveDogmaEffect, EveType, EveTypeDogmaEffect

SLOT_EFFECTS = {
    11: "loPower (Low Slot)",
    12: "hiPower (High Slot)",
    13: "medPower (Med Slot)",
    2663: "rigSlot (Rig Slot)",
    3772: "subSystem (Subsystem)",
}

SAMPLE_MODULES = [
    "Damage Control II",
    "800mm Repeating Cannon II",
    "Large Shield Extender II",
    "Hobgoblin II",
]


class Command(BaseCommand):
    help = "Diagnose dogma slot effect import state."

    def handle(self, *args, **options):
        self.stdout.write(self.style.HTTP_INFO("=== EveDogmaEffect (reference) ==="))
        for eid, label in SLOT_EFFECTS.items():
            exists = EveDogmaEffect.objects.filter(effect_id=eid).exists()
            mark = self.style.SUCCESS("OK") if exists else self.style.ERROR("MISSING")
            self.stdout.write(f"  {eid:>5} {label:<30} {mark}")

        self.stdout.write(self.style.HTTP_INFO("\n=== EveTypeDogmaEffect (link rows) ==="))
        for eid, label in SLOT_EFFECTS.items():
            count = EveTypeDogmaEffect.objects.filter(effect_id=eid).count()
            self.stdout.write(f"  {eid:>5} {label:<30} {count:,} rows")

        self.stdout.write(self.style.HTTP_INFO("\n=== Sample modules ==="))
        for name in SAMPLE_MODULES:
            t = EveType.objects.filter(name__iexact=name).first()
            if not t:
                self.stdout.write(f"  {name}: type not found")
                continue
            effs = list(
                EveTypeDogmaEffect.objects.filter(eve_type=t)
                .values_list("effect_id", flat=True)
            )
            slot_effs = [e for e in effs if e in SLOT_EFFECTS]
            self.stdout.write(
                f"  {name} (type_id={t.type_id}, group_id={t.group_id}, "
                f"category_id={t.category_id}): slot_effects={slot_effs}, "
                f"total_effects={len(effs)}"
            )

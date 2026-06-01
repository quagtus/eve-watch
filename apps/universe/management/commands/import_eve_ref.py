import logging
import sys
import time
from django.core.management.base import BaseCommand
from django.db import transaction
from tqdm import tqdm

from apps.universe.models import (EveCategory, EveDogmaAttribute, EveDogmaEffect, EveGroup, EveMarketGroup, EveMetaGroup, EveSkill, EveType, EveTypeDogmaAttribute, EveTypeDogmaEffect, EveTypeRequiredSkill, EveUnit, )
from apps.universe.services import ATTRIBUTE_MAP, EveRefClient, get_en

logger = logging.getLogger(__name__)

RESOURCE_ORDER = ["units", "categories", "groups", "market_groups", "meta_groups", "dogma_attributes", "dogma_effects", "types", "skills", ]


class Command(BaseCommand):
    help = "Import reference data from EVE Ref API into the local database."

    def add_arguments(self, parser):
        parser.add_argument("--workers", type=int, default=None, help="Number of parallel threads for API requests (default: from settings)", )
        parser.add_argument("--resource",
                type=str,
                choices=RESOURCE_ORDER + ["all"],
                default="all",
                help="Import a specific resource type or all (default: all)", )

    def handle(self, *args, **options):
        start_time = time.time()
        self.client = EveRefClient(max_workers=options["workers"])
        resource = options["resource"]

        if resource == "all":
            resources_to_import = RESOURCE_ORDER
        else:
            resources_to_import = [resource]

        total_steps = len(resources_to_import)
        for i, res in enumerate(resources_to_import, 1):
            self.stdout.write(self.style.HTTP_INFO(f"\n[{i}/{total_steps}] Importing {res}..."))
            handler = getattr(self, f"_import_{res}")
            handler()

        elapsed = time.time() - start_time
        minutes, seconds = divmod(int(elapsed), 60)
        self.stdout.write(self.style.SUCCESS(f"\nAll done! Import completed in {minutes}m {seconds}s"))

    def _fetch(self, resource, label):
        """Fetch all items for a resource with a tqdm progress bar."""
        ids = self.client.get_all_ids(resource)
        with tqdm(total=len(ids), desc=f"  Fetching {label}", unit="item", file=sys.stderr, bar_format="{l_bar}{bar:30}{r_bar}", ) as pbar:
            items = self.client.get_items_parallel(resource, ids, progress_bar=pbar)
        return items

    def _save_msg(self, label, count):
        self.stdout.write(self.style.SUCCESS(f"  Saved {count:,} {label}"))

    # ── Units ──────────────────────────────────────────────────────────

    def _import_units(self):
        items = self._fetch("units", "units")

        units = [EveUnit(unit_id=d["unit_id"],
                name=get_en(d.get("name"), ""),
                display_name=get_en(d.get("display_name"), ""),
                description=get_en(d.get("description"), ""), ) for d in items]

        EveUnit.objects.bulk_create(units,
                update_conflicts=True,
                unique_fields=["unit_id"],
                update_fields=["name", "display_name", "description"],
                batch_size=500, )
        self._save_msg("units", len(units))

    # ── Categories ─────────────────────────────────────────────────────

    def _import_categories(self):
        items = self._fetch("categories", "categories")

        categories = [
            EveCategory(category_id=d["category_id"], name=get_en(d.get("name"), ""), published=d.get("published", False), icon_id=d.get("icon_id"), )
            for d in items]

        EveCategory.objects.bulk_create(categories,
                update_conflicts=True,
                unique_fields=["category_id"],
                update_fields=["name", "published", "icon_id"],
                batch_size=500, )
        self._save_msg("categories", len(categories))

    # ── Groups ─────────────────────────────────────────────────────────

    def _import_groups(self):
        items = self._fetch("groups", "groups")

        existing_categories = set(EveCategory.objects.values_list("category_id", flat=True))

        groups = [EveGroup(group_id=d["group_id"],
                name=get_en(d.get("name"), ""),
                category_id=d.get("category_id"),
                published=d.get("published", False),
                icon_id=d.get("icon_id"), ) for d in items if d.get("category_id") in existing_categories]

        EveGroup.objects.bulk_create(groups,
                update_conflicts=True,
                unique_fields=["group_id"],
                update_fields=["name", "category_id", "published", "icon_id"],
                batch_size=500, )
        self._save_msg("groups", len(groups))

    # ── Market Groups ──────────────────────────────────────────────────

    def _import_market_groups(self):
        items = self._fetch("market_groups", "market groups")

        market_groups = []
        parent_map = {}
        for d in items:
            mg_id = d["market_group_id"]
            parent_map[mg_id] = d.get("parent_group_id")

            has_types = bool(d.get("type_ids") or d.get("has_types", False))
            market_groups.append(EveMarketGroup(market_group_id=mg_id,
                    name=get_en(d.get("name"), ""),
                    description=get_en(d.get("description"), ""),
                    parent_group_id=None,
                    icon_id=d.get("icon_id"),
                    has_types=has_types, ))

        EveMarketGroup.objects.bulk_create(market_groups,
                update_conflicts=True,
                unique_fields=["market_group_id"],
                update_fields=["name", "description", "icon_id", "has_types"],
                batch_size=500, )

        # Second pass: set parent references
        existing_ids = set(EveMarketGroup.objects.values_list("market_group_id", flat=True))
        updates = [EveMarketGroup(market_group_id=mg_id, parent_group_id=pid) for mg_id, pid in parent_map.items() if pid and pid in existing_ids]
        if updates:
            EveMarketGroup.objects.bulk_update(updates, ["parent_group_id"], batch_size=500)

        self._save_msg("market groups", len(market_groups))

    # ── Meta Groups ────────────────────────────────────────────────────

    def _import_meta_groups(self):
        items = self._fetch("meta_groups", "meta groups")

        meta_groups = [EveMetaGroup(meta_group_id=d["meta_group_id"],
                name=get_en(d.get("name"), ""),
                description=get_en(d.get("description"), ""),
                icon_id=d.get("icon_id"), ) for d in items]

        EveMetaGroup.objects.bulk_create(meta_groups,
                update_conflicts=True,
                unique_fields=["meta_group_id"],
                update_fields=["name", "description", "icon_id"],
                batch_size=500, )
        self._save_msg("meta groups", len(meta_groups))

    # ── Dogma Attributes ───────────────────────────────────────────────

    def _import_dogma_attributes(self):
        items = self._fetch("dogma_attributes", "dogma attributes")

        existing_units = set(EveUnit.objects.values_list("unit_id", flat=True))

        attributes = []
        for d in items:
            unit_id = d.get("unit_id")
            if unit_id and unit_id not in existing_units:
                unit_id = None

            attributes.append(EveDogmaAttribute(attribute_id=d["attribute_id"],
                    name=d.get("name", ""),
                    display_name=get_en(d.get("display_name"), ""),
                    description=get_en(d.get("description"), ""),
                    default_value=d.get("default_value"),
                    published=d.get("published", False),
                    stackable=d.get("stackable", False),
                    high_is_good=d.get("high_is_good", False),
                    unit_id=unit_id,
                    icon_id=d.get("icon_id"), ))

        EveDogmaAttribute.objects.bulk_create(attributes,
                update_conflicts=True,
                unique_fields=["attribute_id"],
                update_fields=["name",
                    "display_name",
                    "description",
                    "default_value",
                    "published",
                    "stackable",
                    "high_is_good",
                    "unit_id",
                    "icon_id", ],
                batch_size=500, )
        self._save_msg("dogma attributes", len(attributes))

    # ── Dogma Effects ──────────────────────────────────────────────────

    def _import_dogma_effects(self):
        items = self._fetch("dogma_effects", "dogma effects")

        effects = [EveDogmaEffect(effect_id=d["effect_id"],
                effect_name=d.get("effect_name", ""),
                description=get_en(d.get("description"), ""),
                effect_category=d.get("effect_category"),
                published=d.get("published", False), ) for d in items]

        EveDogmaEffect.objects.bulk_create(effects,
                update_conflicts=True,
                unique_fields=["effect_id"],
                update_fields=["effect_name", "description", "effect_category", "published", ],
                batch_size=500, )
        self._save_msg("dogma effects", len(effects))

    # ── Types ──────────────────────────────────────────────────────────

    @transaction.atomic
    def _import_types(self):
        items = self._fetch("types", "types")

        existing_groups = set(EveGroup.objects.values_list("group_id", flat=True))
        existing_categories = set(EveCategory.objects.values_list("category_id", flat=True))
        existing_market_groups = set(EveMarketGroup.objects.values_list("market_group_id", flat=True))
        existing_meta_groups = set(EveMetaGroup.objects.values_list("meta_group_id", flat=True))
        existing_attributes = set(EveDogmaAttribute.objects.values_list("attribute_id", flat=True))
        existing_effects = set(EveDogmaEffect.objects.values_list("effect_id", flat=True))

        types_to_create = []
        dogma_attrs_to_create = []
        dogma_effects_to_create = []
        skill_req_data = []

        self.stdout.write("  Processing type data...")
        for data in tqdm(items, desc="  Processing", unit="type", file=sys.stderr, bar_format="{l_bar}{bar:30}{r_bar}", ):
            group_id = data.get("group_id")
            cat_id = data.get("category_id")
            if not group_id or group_id not in existing_groups:
                continue
            if not cat_id or cat_id not in existing_categories:
                continue

            mg_id = data.get("market_group_id")
            if mg_id and mg_id not in existing_market_groups:
                mg_id = None

            meta_id = data.get("meta_group_id")
            if meta_id and meta_id not in existing_meta_groups:
                meta_id = None

            type_id = data["type_id"]
            types_to_create.append(EveType(type_id=type_id,
                    name=get_en(data.get("name"), ""),
                    description=get_en(data.get("description"), ""),
                    group_id=group_id,
                    category_id=cat_id,
                    market_group_id=mg_id,
                    meta_group_id=meta_id,
                    published=data.get("published", False),
                    volume=data.get("volume"),
                    packaged_volume=data.get("packaged_volume"),
                    mass=data.get("mass"),
                    capacity=data.get("capacity"),
                    base_price=data.get("base_price"),
                    portion_size=data.get("portion_size"),
                    icon_id=data.get("icon_id"),
                    graphic_id=data.get("graphic_id"), ))

            # Dogma attributes: dict {'attr_id_str': {'attribute_id': N, 'value': V}}
            for attr_key, attr_data in (data.get("dogma_attributes") or {}).items():
                attr_id = attr_data.get("attribute_id") or int(attr_key)
                if attr_id in existing_attributes:
                    dogma_attrs_to_create.append(EveTypeDogmaAttribute(eve_type_id=type_id, attribute_id=attr_id, value=attr_data.get("value", 0), ))

            # Dogma effects: dict {'eff_id_str': {'effect_id': N, 'is_default': bool}}
            for eff_key, eff_data in (data.get("dogma_effects") or {}).items():
                eff_id = eff_data.get("effect_id") or int(eff_key)
                if eff_id in existing_effects:
                    dogma_effects_to_create.append(EveTypeDogmaEffect(eve_type_id=type_id,
                            effect_id=eff_id,
                            is_default=eff_data.get("is_default", False), ))

            # Skill requirements: dict {'skill_type_id_str': level}
            for skill_id_str, level in (data.get("required_skills") or {}).items():
                skill_req_data.append({"eve_type_id": type_id, "skill_type_id": int(skill_id_str), "level": level, })

        # Bulk save
        self.stdout.write("  Writing types to database...")
        EveType.objects.bulk_create(types_to_create,
                update_conflicts=True,
                unique_fields=["type_id"],
                update_fields=["name",
                    "description",
                    "group_id",
                    "category_id",
                    "market_group_id",
                    "meta_group_id",
                    "published",
                    "volume",
                    "packaged_volume",
                    "mass",
                    "capacity",
                    "base_price",
                    "portion_size",
                    "icon_id",
                    "graphic_id", ],
                batch_size=1000, )
        self._save_msg("types", len(types_to_create))

        self.stdout.write("  Writing dogma attributes...")
        EveTypeDogmaAttribute.objects.all().delete()
        EveTypeDogmaAttribute.objects.bulk_create(dogma_attrs_to_create, batch_size=5000, ignore_conflicts=True)
        self._save_msg("type dogma attributes", len(dogma_attrs_to_create))

        self.stdout.write("  Writing dogma effects...")
        EveTypeDogmaEffect.objects.all().delete()
        EveTypeDogmaEffect.objects.bulk_create(dogma_effects_to_create, batch_size=5000, ignore_conflicts=True)
        self._save_msg("type dogma effects", len(dogma_effects_to_create))

        self.stdout.write("  Writing skill requirements...")
        existing_types = set(EveType.objects.values_list("type_id", flat=True))
        required_skills = [EveTypeRequiredSkill(eve_type_id=r["eve_type_id"], skill_type_id=r["skill_type_id"], level=r["level"], ) for r in
            skill_req_data if r["skill_type_id"] in existing_types]

        EveTypeRequiredSkill.objects.all().delete()
        EveTypeRequiredSkill.objects.bulk_create(required_skills, batch_size=5000, ignore_conflicts=True)
        self._save_msg("skill requirements", len(required_skills))

    # ── Skills ─────────────────────────────────────────────────────────

    def _import_skills(self):
        items = self._fetch("skills", "skills")

        existing_types = set(EveType.objects.values_list("type_id", flat=True))

        skills = []
        for d in items:
            type_id = d.get("type_id")
            if type_id not in existing_types:
                continue

            primary_attr_id = d.get("primary_character_attribute_id")
            secondary_attr_id = d.get("secondary_character_attribute_id")

            skills.append(EveSkill(eve_type_id=type_id,
                    training_time_multiplier=d.get("training_time_multiplier"),
                    primary_attribute=ATTRIBUTE_MAP.get(primary_attr_id, ""),
                    secondary_attribute=ATTRIBUTE_MAP.get(secondary_attr_id, ""),
                    can_not_be_trained_on_trial=d.get("can_not_be_trained_on_trial", False),
                    primary_attribute_id=primary_attr_id,
                    secondary_attribute_id=secondary_attr_id, ))

        EveSkill.objects.bulk_create(skills,
                update_conflicts=True,
                unique_fields=["eve_type_id"],
                update_fields=["training_time_multiplier",
                    "primary_attribute",
                    "secondary_attribute",
                    "can_not_be_trained_on_trial",
                    "primary_attribute_id",
                    "secondary_attribute_id", ],
                batch_size=500, )
        self._save_msg("skills", len(skills))

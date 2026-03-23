"""Cross-lingual entity alignment knowledge base.

Pre-built mappings for common automotive industry entities across CN/DE/EN.
Used by the synthesizer agent to bootstrap entity alignment before
discovering new entities during research.
"""

from __future__ import annotations

from crossmarket_intel.models.schemas import EntityMapping

# ---------------------------------------------------------------------------
# Pre-built entity mappings — automotive industry
# ---------------------------------------------------------------------------

KNOWN_ENTITIES: list[EntityMapping] = [
    # --- Major Chinese OEMs ---
    EntityMapping(
        canonical_name="BYD",
        names={"zh": "比亚迪", "de": "BYD", "en": "BYD"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="CATL",
        names={"zh": "宁德时代", "de": "CATL", "en": "Contemporary Amperex Technology"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="NIO",
        names={"zh": "蔚来", "de": "NIO", "en": "NIO"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="XPeng",
        names={"zh": "小鹏汽车", "de": "XPeng", "en": "XPeng Motors"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Li Auto",
        names={"zh": "理想汽车", "de": "Li Auto", "en": "Li Auto"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Geely",
        names={"zh": "吉利汽车", "de": "Geely", "en": "Geely Automobile"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Great Wall Motors",
        names={"zh": "长城汽车", "de": "Great Wall Motors", "en": "Great Wall Motors"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Chery",
        names={"zh": "奇瑞汽车", "de": "Chery", "en": "Chery Automobile"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="SAIC Motor",
        names={"zh": "上汽集团", "de": "SAIC Motor", "en": "SAIC Motor"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Huawei Automotive",
        names={"zh": "华为车BU", "de": "Huawei Automotive", "en": "Huawei Intelligent Automotive Solution"},
        entity_type="company",
    ),

    # --- German OEMs & Suppliers ---
    EntityMapping(
        canonical_name="Volkswagen Group",
        names={"zh": "大众集团", "de": "Volkswagen AG", "en": "Volkswagen Group"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="BMW Group",
        names={"zh": "宝马集团", "de": "BMW Group", "en": "BMW Group"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Mercedes-Benz",
        names={"zh": "梅赛德斯-奔驰", "de": "Mercedes-Benz AG", "en": "Mercedes-Benz"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Bosch",
        names={"zh": "博世", "de": "Robert Bosch GmbH", "en": "Bosch"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="Continental",
        names={"zh": "大陆集团", "de": "Continental AG", "en": "Continental"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="ZF Friedrichshafen",
        names={"zh": "采埃孚", "de": "ZF Friedrichshafen AG", "en": "ZF Group"},
        entity_type="company",
    ),
    EntityMapping(
        canonical_name="MAHLE",
        names={"zh": "马勒", "de": "MAHLE GmbH", "en": "MAHLE"},
        entity_type="company",
    ),

    # --- Technologies ---
    EntityMapping(
        canonical_name="Solid-state battery",
        names={"zh": "固态电池", "de": "Feststoffbatterie", "en": "Solid-state battery"},
        entity_type="technology",
    ),
    EntityMapping(
        canonical_name="Sodium-ion battery",
        names={"zh": "钠离子电池", "de": "Natrium-Ionen-Batterie", "en": "Sodium-ion battery"},
        entity_type="technology",
    ),
    EntityMapping(
        canonical_name="LFP battery",
        names={"zh": "磷酸铁锂电池", "de": "Lithium-Eisenphosphat-Batterie", "en": "LFP battery"},
        entity_type="technology",
    ),
    EntityMapping(
        canonical_name="Autonomous driving",
        names={"zh": "自动驾驶", "de": "Autonomes Fahren", "en": "Autonomous driving"},
        entity_type="technology",
    ),
    EntityMapping(
        canonical_name="Vehicle-to-Grid",
        names={"zh": "车网互动 (V2G)", "de": "Vehicle-to-Grid (V2G)", "en": "Vehicle-to-Grid (V2G)"},
        entity_type="technology",
    ),

    # --- Regulations & Policies ---
    EntityMapping(
        canonical_name="Dual Credit Policy",
        names={"zh": "双积分政策", "de": "Doppelkreditsystem", "en": "Dual Credit Policy (NEV mandate)"},
        entity_type="regulation",
    ),
    EntityMapping(
        canonical_name="EU CO2 emission standards",
        names={"zh": "欧盟碳排放标准", "de": "EU-CO₂-Flottengrenzwerte", "en": "EU CO2 fleet emission standards"},
        entity_type="regulation",
    ),
    EntityMapping(
        canonical_name="EU anti-subsidy investigation",
        names={"zh": "欧盟反补贴调查", "de": "EU-Antisubventionsuntersuchung", "en": "EU anti-subsidy investigation on Chinese EVs"},
        entity_type="regulation",
    ),
    EntityMapping(
        canonical_name="EU AI Act",
        names={"zh": "欧盟人工智能法案", "de": "EU AI Act (KI-Verordnung)", "en": "EU Artificial Intelligence Act"},
        entity_type="regulation",
    ),

    # --- Market terms ---
    EntityMapping(
        canonical_name="New Energy Vehicle",
        names={"zh": "新能源汽车 (NEV)", "de": "Elektrofahrzeug / NEV", "en": "New Energy Vehicle (NEV)"},
        entity_type="product",
    ),
    EntityMapping(
        canonical_name="Plug-in Hybrid",
        names={"zh": "插电式混合动力 (PHEV)", "de": "Plug-in-Hybrid (PHEV)", "en": "Plug-in Hybrid Electric Vehicle (PHEV)"},
        entity_type="product",
    ),
]


def get_entity_by_name(name: str) -> EntityMapping | None:
    """Look up an entity by any of its language-specific names."""
    name_lower = name.lower()
    for entity in KNOWN_ENTITIES:
        if entity.canonical_name.lower() == name_lower:
            return entity
        for lang_name in entity.names.values():
            if lang_name.lower() == name_lower:
                return entity
    return None


def get_entities_by_type(entity_type: str) -> list[EntityMapping]:
    """Get all entities of a given type."""
    return [e for e in KNOWN_ENTITIES if e.entity_type == entity_type]

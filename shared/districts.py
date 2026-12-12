"""Reference metadata for major wheat-growing districts in Punjab, Pakistan."""

from __future__ import annotations

from dataclasses import dataclass

from shared.i18n import normalize_lang


@dataclass(frozen=True)
class PunjabDistrict:
    """Geographic and agro-ecological metadata for a Punjab district."""

    id: str
    name_en: str
    name_ur: str
    latitude: float
    longitude: float
    elevation_m: int
    zone_en: str
    zone_ur: str
    typical_system: str  # "irrigated" or "rainfed"

    def display_name(self, lang: str = "en") -> str:
        return self.name_ur if normalize_lang(lang) == "ur" else self.name_en

    def zone_name(self, lang: str = "en") -> str:
        return self.zone_ur if normalize_lang(lang) == "ur" else self.zone_en


PUNJAB_DISTRICTS: dict[str, PunjabDistrict] = {
    "lahore": PunjabDistrict(
        id="lahore",
        name_en="Lahore",
        name_ur="لاہور",
        latitude=31.5204,
        longitude=74.3587,
        elevation_m=217,
        zone_en="Central Punjab (Rice-Wheat)",
        zone_ur="وسطی پنجاب (دھان-گندم)",
        typical_system="irrigated",
    ),
    "faisalabad": PunjabDistrict(
        id="faisalabad",
        name_en="Faisalabad",
        name_ur="فیصل آباد",
        latitude=31.4504,
        longitude=73.1350,
        elevation_m=184,
        zone_en="Central Punjab (Mixed Cropping)",
        zone_ur="وسطی پنجاب (مخلوط کاشت)",
        typical_system="irrigated",
    ),
    "multan": PunjabDistrict(
        id="multan",
        name_en="Multan",
        name_ur="ملتان",
        latitude=30.1575,
        longitude=71.5249,
        elevation_m=122,
        zone_en="Southern Punjab (Cotton-Wheat)",
        zone_ur="جنوبی پنجاب (کپاس-گندم)",
        typical_system="irrigated",
    ),
    "bahawalpur": PunjabDistrict(
        id="bahawalpur",
        name_en="Bahawalpur",
        name_ur="بہاولپور",
        latitude=29.3956,
        longitude=71.6836,
        elevation_m=117,
        zone_en="Southern Punjab (Arid Irrigated)",
        zone_ur="جنوبی پنجاب (نہری/خشک علاقہ)",
        typical_system="irrigated",
    ),
    "sargodha": PunjabDistrict(
        id="sargodha",
        name_en="Sargodha",
        name_ur="سرگودھا",
        latitude=32.0836,
        longitude=72.6711,
        elevation_m=190,
        zone_en="Central-West Punjab (Mixed Irrigated)",
        zone_ur="وسطی مغربی پنجاب (نہری علاقہ)",
        typical_system="irrigated",
    ),
    "gujranwala": PunjabDistrict(
        id="gujranwala",
        name_en="Gujranwala",
        name_ur="گوجرانوالہ",
        latitude=32.1877,
        longitude=74.1945,
        elevation_m=226,
        zone_en="North-Central Punjab (Rice-Wheat)",
        zone_ur="شمال وسطی پنجاب (دھان-گندم)",
        typical_system="irrigated",
    ),
    "sahiwal": PunjabDistrict(
        id="sahiwal",
        name_en="Sahiwal",
        name_ur="ساہیوال",
        latitude=30.6682,
        longitude=73.1114,
        elevation_m=173,
        zone_en="Central-South Punjab (Maize-Wheat)",
        zone_ur="وسطی جنوبی پنجاب (مکئی-گندم)",
        typical_system="irrigated",
    ),
    "rawalpindi": PunjabDistrict(
        id="rawalpindi",
        name_en="Rawalpindi",
        name_ur="راولپنڈی",
        latitude=33.5651,
        longitude=73.0169,
        elevation_m=508,
        zone_en="Northern Punjab (Pothohar Rainfed / Barani)",
        zone_ur="شمالی پنجاب (پوٹھوہار بارانی)",
        typical_system="rainfed",
    ),
    "dera_ghazi_khan": PunjabDistrict(
        id="dera_ghazi_khan",
        name_en="Dera Ghazi Khan",
        name_ur="ڈیرہ غازی خان",
        latitude=30.0489,
        longitude=70.6455,
        elevation_m=129,
        zone_en="South-West Punjab (Canal / Piedmont)",
        zone_ur="جنوب مغربی پنجاب (نہری و کوہِ سلیمان)",
        typical_system="irrigated",
    ),
    "bahawalnagar": PunjabDistrict(
        id="bahawalnagar",
        name_en="Bahawalnagar",
        name_ur="بہاولنگر",
        latitude=29.9987,
        longitude=73.2536,
        elevation_m=163,
        zone_en="South-East Punjab (Cotton-Wheat)",
        zone_ur="جنوب مشرقی پنجاب (کپاس-گندم)",
        typical_system="irrigated",
    ),
}


def get_district(district_id: str) -> PunjabDistrict:
    """Look up a Punjab district by id or English name (case-insensitive)."""
    key = district_id.strip().lower().replace(" ", "_")
    if key in PUNJAB_DISTRICTS:
        return PUNJAB_DISTRICTS[key]
    for district in PUNJAB_DISTRICTS.values():
        if district.name_en.lower() == district_id.strip().lower():
            return district
    available = ", ".join(sorted(PUNJAB_DISTRICTS.keys()))
    raise ValueError(f"Unknown Punjab district '{district_id}'. Available: {available}")


def list_districts(lang: str = "en") -> list[dict[str, object]]:
    """Return all Punjab districts with localized display names and metadata."""
    code = normalize_lang(lang)
    return [
        {
            "id": d.id,
            "name": d.display_name(code),
            "name_en": d.name_en,
            "name_ur": d.name_ur,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "elevation_m": d.elevation_m,
            "zone": d.zone_name(code),
            "typical_system": d.typical_system,
        }
        for d in PUNJAB_DISTRICTS.values()
    ]

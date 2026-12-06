import csv
import re
from collections.abc import Iterator
from functools import lru_cache
from itertools import combinations
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
STATE_NAMES = {
    "the dadra and nagar haveli and daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
}
STATE_CODE_ALIASES = {
    "andhra pradesh": "AP",
    "karnataka": "KA",
    "tamil nadu": "TN",
    "telangana": "TS",
}
DISTRICT_CODE_ALIASES = {
    "bengaluru urban": "BLR",
    "chennai": "CHN",
    "hyderabad": "HYD",
    "mysuru": "MYS",
}


def _code_candidates(name: str, length: int) -> Iterator[str]:
    words = re.findall(r"[A-Z]+", name.upper())
    compact = "".join(words)
    if not compact:
        return

    initials = "".join(word[0] for word in words)
    if len(initials) >= length:
        yield initials[:length]
    if len(compact) >= length:
        yield compact[:length]
    for positions in combinations(range(len(compact)), length):
        yield "".join(compact[position] for position in positions)


def _assign_codes(
    records: list[dict],
    *,
    id_field: str,
    name_field: str,
    length: int,
    overrides: dict[str, str],
    group_field: str | None = None,
) -> dict[str, str]:
    groups: dict[str, list[dict]] = {}
    for record in records:
        group = record.get(group_field, "") if group_field else ""
        groups.setdefault(group, []).append(record)

    codes = {}
    for group_records in groups.values():
        assigned = {}
        used = set()
        for record in group_records:
            code = overrides.get(record[id_field])
            if code:
                if len(code) != length or code in used:
                    raise ValueError(f"Location alias is invalid or duplicated: {code}")
                assigned[record[id_field]] = code
                used.add(code)

        for record in sorted(group_records, key=lambda item: item[id_field]):
            record_id = record[id_field]
            if record_id in assigned:
                continue
            code = next(
                (candidate for candidate in _code_candidates(record[name_field], length) if candidate not in used),
                None,
            )
            if code is None:
                raise ValueError(f"Could not generate a unique location alias for {record[name_field]}")
            assigned[record_id] = code
            used.add(code)
        codes.update(assigned)
    return codes


@lru_cache(maxsize=1)
def healthcare_worker_location_codes() -> tuple[dict[str, str], dict[str, str]]:
    states, districts, taluks = load_location_records()
    state_overrides = {
        record["state_id"]: STATE_CODE_ALIASES[record["name"].casefold()]
        for record in states
        if record["name"].casefold() in STATE_CODE_ALIASES
    }
    district_overrides = {
        record["district_id"]: DISTRICT_CODE_ALIASES[record["name"].casefold()]
        for record in districts
        if record["name"].casefold() in DISTRICT_CODE_ALIASES
    }
    taluk_names_by_district: dict[str, list[str]] = {}
    for taluk in taluks:
        taluk_names_by_district.setdefault(taluk["district_id"], []).append(taluk["name"])
    for district in districts:
        if any(
            name.casefold().startswith("vijayawada")
            for name in taluk_names_by_district.get(district["district_id"], [])
        ):
            district_overrides[district["district_id"]] = "VJA"

    return (
        _assign_codes(
            states,
            id_field="state_id",
            name_field="name",
            length=2,
            overrides=state_overrides,
        ),
        _assign_codes(
            districts,
            id_field="district_id",
            name_field="name",
            length=3,
            overrides=district_overrides,
            group_field="state_id",
        ),
    )


def healthcare_worker_id_matches_location(
    worker_id: str,
    state_id: str,
    district_id: str,
) -> bool:
    match = re.fullmatch(r"([A-Z]{2})-([A-Z]{3})-([0-9]{4})", worker_id, re.IGNORECASE)
    if not match:
        return False
    state_codes, district_codes = healthcare_worker_location_codes()
    return (
        state_codes.get(state_id) == match.group(1).upper()
        and district_codes.get(district_id) == match.group(2).upper()
    )


def _read_csv(filename: str) -> list[dict[str, str]]:
    path = DATA_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Location dataset is missing: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def load_location_records() -> tuple[list[dict], list[dict], list[dict]]:
    states = []
    for row in _read_csv("states.csv"):
        state_id = row["state_code"].strip()
        raw_name = row["state_name"].strip()
        if not state_id or not raw_name:
            continue
        states.append({
            "state_id": state_id,
            "name": STATE_NAMES.get(raw_name.casefold(), raw_name),
        })

    districts = []
    district_ids: dict[tuple[str, str], str] = {}
    for row in _read_csv("districts.csv"):
        state_id = row["state_code"].strip()
        district_code = row["district_code"].strip()
        name = row["district_name"].strip()
        if not state_id or not district_code or not name:
            continue
        district_id = f"{state_id}-{district_code}"
        district_ids[(state_id, district_code)] = district_id
        districts.append({
            "district_id": district_id,
            "state_id": state_id,
            "name": name,
        })

    taluks = []
    for row in _read_csv("subdistricts.csv"):
        state_id = row["state_code"].strip()
        district_code = row["district_code"].strip()
        subdistrict_code = row["subdistrict_code"].strip()
        name = row["subdistrict_name"].strip()
        district_id = district_ids.get((state_id, district_code))
        if not district_id or not subdistrict_code or not name:
            continue
        taluks.append({
            "taluk_id": f"{state_id}-{district_code}-{subdistrict_code}",
            "district_id": district_id,
            "name": name,
        })

    return (
        sorted(states, key=lambda item: item["name"].casefold()),
        sorted(districts, key=lambda item: (item["state_id"], item["name"].casefold())),
        sorted(taluks, key=lambda item: (item["district_id"], item["name"].casefold())),
    )

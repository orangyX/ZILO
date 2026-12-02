import json

from src.backend.enums.hsk_version import HSKVersion
from src.backend.enums.part_of_speech import PartOfSpeech
from src.backend.mappings.part_of_speech_map import POS_MAP
from src.backend.models.meaning import Meaning
from src.backend.models.lexical_entry import LexicalEntry
from src.backend.models.character import Character

import unicodedata
from pathlib import Path

def load_dataset(file_path: str | Path) -> list[dict] | None:
    """Loads the dataset as a json file."""

    try:
        with open(file_path, 'r', encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: {file_path} is invalid")
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format on line {e.lineno}: {e.msg}")

def parse_hsk(hsk_raw: list[str]) -> list[tuple[HSKVersion, int]]:
    """Converts a list of hsk-versions + levels into HSKVersion types and int levels."""

    parsed_hsk: list[tuple[HSKVersion, int]] = []

    if not hsk_raw:
        return [] # If for whatever reason the function is given an empty list

    for hsk_entry in hsk_raw:
        whole = hsk_entry.split("-", maxsplit=1)

        if len(whole) != 2:
            continue # Skip if malformed

        ver, level = whole

        match ver:
            case "newest":
                hsk_ver = HSKVersion.HSK_3_2025
            case "new":
                hsk_ver = HSKVersion.HSK_3_2021
            case "old":
                hsk_ver = HSKVersion.HSK_2
            case _: # Data is missing, skip
                continue

        cleaned_level = level.rstrip("+") # Allow for safe integer conversion
        if cleaned_level.isdigit(): # Skip anything that is malformed (i.e., not a digit)
            parsed_hsk.append((hsk_ver, int(cleaned_level)))

    return parsed_hsk

def parse_pos(pos_raw: list[str]) -> list[PartOfSpeech]:
    """Parse known pos abbreviations, fetch enum objects from the POS_MAP."""

    pos_parsed = []
    seen = set()

    for raw in pos_raw:
        pos = POS_MAP.get(raw, PartOfSpeech.UNKNOWN)

        if pos not in seen:
            pos_parsed.append(pos)
            seen.add(pos)

    return pos_parsed 

def parse_meaning(meaning_raw: list[str]) -> list[Meaning]:
    """Takes a list of meanings, and returns a list of Meaning objects."""

    parsed_meanings: list[Meaning] = []

    if not meaning_raw:
        return [] # If for whatever reason the function is given an empty list

    for meaning in meaning_raw:
        parsed_meanings.append(Meaning(meaning))

    return parsed_meanings

def parse_characters(flat_data: list[dict]) -> dict[str, Character]:
    """Parses the entire dataset where the simplified entry is a single character; this will allow for fast O(1) average lookups
    when building list[Character] for each entry."""

    parsed_characters: dict[str, Character] = {}

    for entry in flat_data:
        character = entry.get("simplified")
        if len(character) != 1:
            continue

        if character not in parsed_characters:
            parsed_characters[character] = Character (
                simplified=character,
                readings=[entry.get("pinyin")],
                meanings=parse_meaning(entry.get("meanings"))
            )
        else:
            reading = entry.get("pinyin")
            these_meanings = parse_meaning(entry.get("meanings"))
            character_obj = parsed_characters[character]

            character_obj.add_reading(reading) # Convert to list type; else iterates through each character
            character_obj.add_meaning(these_meanings) # Already list-type

    return parsed_characters
    

def flatten_data(raw_data: list[dict]) -> list[dict]:
    """Accesses the raw data, and flattens the raw data into a dictionary structure."""
    
    flattened = []
    
    for item in raw_data:
        for form in item.get("forms", []):
            transcriptions = form.get("transcriptions", {})
        
            entry = {
                "simplified": item["simplified"],
                "radical": item.get("radical"),
                "level": item.get("level", []),
                "frequency": item.get("frequency"),
                "pos": item.get("pos", []),
                "traditional": form["traditional"],
                "pinyin": transcriptions.get("pinyin"),
                "numeric": transcriptions.get("numeric"),
                "meanings": form.get("meanings"),
                "classifiers": form.get("classifiers")
            }
            
            flattened.append(entry)
        
    return flattened

def process_data(raw_data: list[dict]) -> dict[str, LexicalEntry]:
    """Input function; the root node of the data processing pipeline."""

    parsed_data: dict[str, LexicalEntry] = {}
    flattened_data = flatten_data(raw_data)
    parsed_chars = parse_characters(flattened_data)

    for entry in flattened_data:
        # The key for parsed_data, comprised of simplified + pinyin + traditional; 0 data collisions, everything unique
        key = entry.get("simplified") + "|" + unicodedata.normalize("NFC", entry.get("pinyin")) + "|" + entry.get("traditional")

        # Character processing
        chars_lst = list(entry.get("simplified")) # Partition the characters each
        char_instances: list[Character] = [] # To store the Character objects, and soon comprise LexicalEntry

        # For each character in the simplified string, fetch the Character object from parsed_chars, if not None, we can then append it
        for ch in chars_lst:
            char_obj = parsed_chars.get(ch)
            if char_obj is not None:
                char_instances.append(char_obj)

        lexical_instance = LexicalEntry (
            entry_id=key,
            simplified=entry.get("simplified"),
            traditional=entry.get("traditional"),
            pinyin=entry.get("pinyin"),
            characters=char_instances,
            meanings=parse_meaning(entry.get("meanings")),
            part_of_speech=parse_pos(entry.get("pos")),
            hsk_memberships=parse_hsk(entry.get("level")),
            examples=None # wired later
        )

        parsed_data[key] = lexical_instance

    return parsed_data

if __name__ == "__main__":
    raw_data = load_dataset(r"data/raw/complete.json")

    if raw_data is not None:
        parsed_data = process_data(raw_data)
        print(f"Successfully loaded {len(parsed_data)} lexical entries.\n")

        first_data_sample = parsed_data[next(iter(parsed_data))]
        print(f"Data sample fields:")
        print(f"Entry ID: {first_data_sample.get_entry_id()}")
        print(f"simplified: {first_data_sample.get_simplified()}")
        print(f"Traditional: {first_data_sample.get_traditional}")
        print(f"Pinyin: {first_data_sample.get_pinyin()}")
        print(f"Characters: {[c.get_simplified() for c in first_data_sample.get_characters()]}")
        print(f"Meanings: {[m.get_meaning() for m in first_data_sample.get_meanings()]}")
        print(f"Parts of speech: {[p for p in first_data_sample.get_part_of_speech()]}")
        print(f"HSK level and membership: {[m for m in first_data_sample.get_hsk_memberships()]}")
from .meaning import Meaning

class Character:
    def __init__(self, simplified: str, readings: list[str], meanings: list[Meaning]) -> None:
        self.simplified = simplified
        self.readings = readings
        self.meanings = meanings

    def get_simplified(self) -> str:
        return self.simplified

    def get_readings(self) -> list[str]:
        return self.readings

    def get_meanings(self) -> list[Meaning]:
        return self.meanings

    def add_reading(self, other_reading: str) -> None:
        if other_reading in self.readings:
            return # Duplicates are not recorded

        self.readings.append(other_reading)

    def add_meaning(self, other_meaning: Meaning) -> None:
        if other_meaning in self.meanings:
            return # Duplicate skipping is needed here, too

        self.meanings.append(other_meaning)

    # To be implemented
    # def stroke_count(self):
        # eturn self.stroke_count

    # def radical(self):
        # return self.radical

    # def components(self):
        # return self.components
"""Only the explicitly selected UK profile is active in v3.1."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Profile:
    region: str = "UK"
    currency: str = "GBP"
    minor_unit: str = "pence"
    platform: str = "windows-desktop"
    multiple_banks: bool = True
    auto_post: bool = False
    live_lookup: bool = False

    def validate_currency(self, currency: str) -> None:
        if currency != self.currency:
            raise ValueError("Only GBP accounts are supported.")


def load_profile(name: str) -> Profile:
    if name != "uk-gbp":
        raise ValueError("Unsupported profile. Select uk-gbp.")
    return Profile()

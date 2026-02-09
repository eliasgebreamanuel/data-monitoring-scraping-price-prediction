"""Normalizer: standardize messy data from multiple supplier websites."""


def normalize_units(raw_records):
    """Standardize units of measurement across sources."""
    ...


def normalize_names_and_descriptions(raw_records):
    """Ensure matching supplies have updated names and descriptions when changed."""
    ...


def normalize(raw_records):
    """Full normalization pipeline: units, names, descriptions."""
    ...

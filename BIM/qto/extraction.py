"""Geometric quantity extraction: linear, area, volume, count."""


def extract_linear_metrics(elements):
    """Extract lengths for beams and columns."""
    ...


def extract_surface_areas(elements):
    """Calculate net and gross areas for walls (subtracting openings) and slabs."""
    ...


def extract_volumetric_data(elements):
    """Compute exact volume of concrete/material for structural elements."""
    ...


def extract_count(elements):
    """Automated tally of discrete units (doors, windows, fixtures)."""
    ...

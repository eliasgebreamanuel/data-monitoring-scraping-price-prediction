from __future__ import annotations

import logging
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Iterator

from psycopg import Connection

from db.connection import get_connection
from ..config import Config as cfg

logger = logging.getLogger(__name__)
logger.setLevel(getattr(logging, cfg.BOQ_PRICING_LOG_LEVEL, logging.WARNING))


@dataclass(frozen=True)
class BOQPricingResult:
    matched: bool
    rate: Decimal | None
    amount: Decimal | None
    source: str
    material_uuid: str | None = None
    candidate: dict[str, Any] | None = None


class BOQPricingResolver:
    def __init__(self, connection: Connection | None = None) -> None:
        """Initialize resolver with optional shared DB connection and empty candidate cache."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "__init__",
            {"connection": type(connection).__name__ if connection is not None else None},
        )
        try:
            self._connection = connection
            self._candidates_cache: list[dict[str, Any]] | None = None
        except Exception as error:
            logger.exception("Failed to initialize BOQPricingResolver: %s", error)
            raise

    @contextmanager
    def _use_connection(self) -> Iterator[Connection]:
        """Yield an existing connection or open a temporary one for pricing lookups."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_use_connection", {})
        try:
            if self._connection is not None:
                yield self._connection
                return

            with get_connection() as conn:
                yield conn
        except Exception as error:
            logger.exception("Failed to open BOQ pricing database connection: %s", error)
            raise

    def _to_decimal(self, value: Any) -> Decimal | None:
        """Convert supported numeric-like values to Decimal."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_to_decimal",
            {"value_type": type(value).__name__},
        )
        try:
            if value is None:
                return None
            if isinstance(value, Decimal):
                return value
            if isinstance(value, (int, float)):
                return Decimal(str(value))
            text = str(value).strip()
            if not text:
                return None
            return Decimal(text)
        except (InvalidOperation, ValueError, TypeError) as error:
            logger.warning("Could not convert value to Decimal in BOQ pricing: value=%r error=%s", value, error)
            return None

    def _normalize_text(self, value: Any) -> str:
        """Normalize text by collapsing whitespace and lowercasing."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_normalize_text",
            {"value_type": type(value).__name__},
        )
        try:
            if value is None:
                return ""
            text = re.sub(cfg.BOQ_PRICING_TEXT_NORMALIZE_REGEX, " ", str(value)).strip().lower()
            return text
        except Exception as error:
            logger.exception("Failed to normalize BOQ pricing text: %s", error)
            return ""

    def _normalize_unit(self, value: Any) -> str:
        """Normalize unit expressions to canonical aliases used in matching."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_normalize_unit",
            {"value_type": type(value).__name__},
        )
        try:
            raw = "" if value is None else str(value)
            unit = self._normalize_text(raw)
            if not unit:
                return ""

            unit = unit.replace("²", "2").replace("³", "3")
            unit = unit.replace("^", "")
            unit = unit.replace(" ", "")
            if unit.startswith("1") and len(unit) > 1:
                unit = unit[1:]

            # Guardrail for mojibake units coming from DB encodings, e.g. "m�" instead of "m³"/"m²".
            # Use lightweight heuristics based on the raw text.
            if "�" in raw and "m" in unit:
                raw_l = raw.lower()
                if any(token in raw_l for token in ("block", "wall", "masonry")):
                    unit = "m2"
                elif "concrete" in raw_l:
                    unit = "m3"

            return cfg.BOQ_PRICING_UNIT_ALIASES.get(unit, unit)
        except Exception as error:
            logger.exception("Failed to normalize BOQ pricing unit: %s", error)
            return ""

    def _tokenize(self, value: Any) -> set[str]:
        """Split normalized text into comparable tokens for overlap scoring."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_tokenize",
            {"value_type": type(value).__name__},
        )
        try:
            text = self._normalize_text(value)
            if not text:
                return set()
            return {token for token in re.split(cfg.BOQ_PRICING_TOKEN_SPLIT_REGEX, text) if token}
        except Exception as error:
            logger.exception("Failed to tokenize BOQ pricing text: %s", error)
            return set()

    def _extract_dimension_mm_values(self, value: Any) -> set[int]:
        """Extract dimensional values from text and convert them to millimeters."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_extract_dimension_mm_values",
            {"value_type": type(value).__name__},
        )
        try:
            text = self._normalize_text(value)
            if not text:
                return set()

            values: set[int] = set()
            for number, unit in re.findall(cfg.BOQ_PRICING_DIMENSION_REGEX, text):
                scalar = float(number)
                unit_norm = unit.lower()
                if unit_norm == "mm":
                    mm_value = scalar
                elif unit_norm == "cm":
                    mm_value = scalar * 10
                else:
                    mm_value = scalar * 1000
                values.add(int(round(mm_value)))
            return values
        except Exception as error:
            logger.exception("Failed to extract BOQ dimensions: %s", error)
            return set()

    def calculate_amount(self, quantity: Decimal | int | float | str, rate: Decimal | int | float | str) -> Decimal:
        """Calculate and money-round quantity multiplied by rate."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "calculate_amount",
            {"quantity_type": type(quantity).__name__, "rate_type": type(rate).__name__},
        )
        try:
            quantity_decimal = self._to_decimal(quantity)
            rate_decimal = self._to_decimal(rate)
            if quantity_decimal is None or rate_decimal is None:
                raise ValueError("quantity and rate must be numeric values")
            return (quantity_decimal * rate_decimal).quantize(Decimal(cfg.BOQ_PRICING_MONEY_QUANTIZE), rounding=ROUND_HALF_UP)
        except Exception as error:
            logger.exception("Failed to calculate BOQ amount: %s", error)
            raise

    def _candidate_sort_key(self, candidate: dict[str, Any]) -> tuple[datetime, str]:
        """Build a deterministic tie-break key using update time and UUID."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_candidate_sort_key",
            {"candidate_type": type(candidate).__name__},
        )
        try:
            updated_at = candidate.get("updated_at")
            if not isinstance(updated_at, datetime):
                updated_at = datetime.min
            material_uuid = str(candidate.get("material_uuid") or "")
            return updated_at, material_uuid
        except Exception as error:
            logger.exception("Failed to build candidate sort key: %s", error)
            return datetime.min, ""

    def _score_candidate(
        self,
        candidate: dict[str, Any],
        *,
        boq_code: str,
        description: str,
        unit: str,
        category: str,
    ) -> int:
        """Compute weighted similarity score between BOQ row data and one material candidate."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_score_candidate",
            {
                "candidate_type": type(candidate).__name__,
                "boq_code": boq_code,
                "unit": unit,
                "category": category,
            },
        )
        try:
            # Start from 0 and accumulate weighted points from multiple matching signals.
            score = 0
            candidate_unit = self._normalize_unit(candidate.get("unit_of_measurement"))
            candidate_category = self._normalize_text(candidate.get("category"))
            candidate_sub_category = self._normalize_text(candidate.get("sub_category"))
            candidate_name = self._normalize_text(candidate.get("name"))
            candidate_description = self._normalize_text(candidate.get("description"))
            candidate_sku = self._normalize_text(candidate.get("sku"))

            unit_norm = self._normalize_unit(unit)
            category_norm = self._normalize_text(category)
            boq_code_norm = self._normalize_text(boq_code)
            desc_tokens = self._tokenize(description)
            # Candidate text pool combines semantic fields so token overlap is robust to noisy descriptions.
            candidate_tokens = self._tokenize(
                " ".join(
                    part
                    for part in [
                        candidate_name,
                        candidate_description,
                        self._normalize_text(candidate.get("dimension")),
                        candidate_category,
                        candidate_sub_category,
                        candidate_sku,
                    ]
                    if part
                )
            )
            # Dimension extraction improves thickness-sensitive matching (e.g., 200mm vs 120mm).
            description_dims = self._extract_dimension_mm_values(description)
            candidate_dims = self._extract_dimension_mm_values(
                " ".join(
                    part
                    for part in [
                        candidate_name,
                        candidate_description,
                        self._normalize_text(candidate.get("dimension")),
                    ]
                    if part
                )
            )

            if unit_norm and candidate_unit == unit_norm:
                score += cfg.BOQ_PRICING_SCORE_UNIT_MATCH
            elif unit_norm and candidate_unit and candidate_unit != unit_norm:
                score += cfg.BOQ_PRICING_SCORE_UNIT_MISMATCH

            # Category and sub-category provide a strong guardrail before token-based scoring.
            if category_norm and candidate_category == category_norm:
                score += cfg.BOQ_PRICING_SCORE_CATEGORY_MATCH
            elif category_norm and candidate_sub_category == category_norm:
                score += cfg.BOQ_PRICING_SCORE_SUBCATEGORY_MATCH
            elif category_norm:
                score += cfg.BOQ_PRICING_SCORE_CATEGORY_MISMATCH

            if boq_code_norm:
                if candidate_sku == boq_code_norm:
                    score += cfg.BOQ_PRICING_SCORE_CODE_EXACT
                elif boq_code_norm in candidate_sku:
                    score += cfg.BOQ_PRICING_SCORE_CODE_CONTAINS
                elif boq_code_norm in candidate_name or boq_code_norm in candidate_description:
                    score += cfg.BOQ_PRICING_SCORE_CODE_TEXT_CONTAINS

            if desc_tokens and candidate_tokens:
                overlap = len(desc_tokens & candidate_tokens)
                score += overlap * cfg.BOQ_PRICING_SCORE_TOKEN_OVERLAP_FACTOR
                if desc_tokens.issubset(candidate_tokens):
                    score += cfg.BOQ_PRICING_SCORE_TOKEN_SUBSET

            if description_dims and candidate_dims:
                if description_dims & candidate_dims:
                    score += cfg.BOQ_PRICING_SCORE_DIMENSION_MATCH
                else:
                    score += cfg.BOQ_PRICING_SCORE_DIMENSION_MISMATCH

            if unit_norm and candidate_unit and unit_norm == candidate_unit:
                score += cfg.BOQ_PRICING_SCORE_UNIT_EXACT_BONUS

            return score
        except Exception as error:
            logger.exception("Failed to score BOQ pricing candidate: %s", error)
            return 0

    def _pick_best_candidate(
        self,
        candidates: list[dict[str, Any]],
        *,
        boq_code: str,
        description: str,
        unit: str,
        category: str,
    ) -> dict[str, Any] | None:
        """Return the highest scoring candidate, breaking ties by recency and UUID."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_pick_best_candidate",
            {"candidates_count": len(candidates) if isinstance(candidates, list) else None},
        )
        try:
            best_candidate: dict[str, Any] | None = None
            best_score = 0
            best_sort_key: tuple[datetime, str] = (datetime.min, "")

            # Select highest score; if tied with positive score, prefer latest updated candidate.
            for candidate in candidates or []:
                if not isinstance(candidate, dict):
                    continue
                score = self._score_candidate(
                    candidate,
                    boq_code=boq_code,
                    description=description,
                    unit=unit,
                    category=category,
                )
                sort_key = self._candidate_sort_key(candidate)
                if score > best_score or (score == best_score and score > 0 and sort_key > best_sort_key):
                    best_candidate = candidate
                    best_score = score
                    best_sort_key = sort_key

            if best_score <= 0:
                return None
            return best_candidate
        except Exception as error:
            logger.exception("Failed to select BOQ pricing candidate: %s", error)
            return None

    def _fetch_candidates(self, conn: Connection) -> list[dict[str, Any]]:
        """Fetch and cache material candidates from the pricing source query."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_fetch_candidates", {})
        try:
            # Cache candidate rows for this resolver instance to avoid repeated DB scans.
            if self._candidates_cache is not None:
                return self._candidates_cache

            with conn.cursor() as cur:
                cur.execute(cfg.BOQ_PRICING_CANDIDATE_QUERY)
                rows = cur.fetchall()
            self._candidates_cache = [dict(row) for row in rows]
            return self._candidates_cache
        except Exception as error:
            logger.exception("Failed to fetch BOQ pricing candidates: %s", error)
            raise

    def lookup_rate_amount(
        self,
        *,
        quantity: Decimal | int | float | str,
        description: str,
        unit: str,
        category: str = "",
        boq_code: str = "",
        country: str = "",
    ) -> BOQPricingResult:
        """Resolve best rate and calculated amount for a BOQ line item."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "lookup_rate_amount",
            {
                "quantity_type": type(quantity).__name__,
                "unit": unit,
                "category": category,
                "boq_code": boq_code,
                "country": country,
            },
        )
        try:
            quantity_decimal = self._to_decimal(quantity)
            if quantity_decimal is None:
                logger.warning("BOQ pricing lookup received a non-numeric quantity: %r", quantity)
                return BOQPricingResult(False, None, None, cfg.BOQ_PRICING_UNMATCHED_SOURCE)

            try:
                with self._use_connection() as conn:
                    candidates = self._fetch_candidates(conn)
            except Exception as error:
                logger.warning("BOQ pricing database lookup unavailable; leaving rate and amount blank: %s", error)
                return BOQPricingResult(False, None, None, cfg.BOQ_PRICING_UNMATCHED_SOURCE)

            # If a country is provided (from IFC postal address), prefer candidates whose
            # `materials.location` matches that country. Fallback to all candidates if none match.
            country_norm = self._normalize_text(country)
            scoped_candidates = candidates
            if country_norm:
                # Step 1: strict match against location text
                filtered = [
                    c
                    for c in (candidates or [])
                    if isinstance(c, dict) and self._normalize_text(c.get("location")) == country_norm
                ]

                # Step 2: controlled aliases for known countries to avoid over-broad fuzzy matching.
                if not filtered:
                    country_aliases: set[str] = {country_norm}
                    if "ital" in country_norm:
                        country_aliases.update({"italy", "italia"})
                    elif "ethiop" in country_norm:
                        country_aliases.update({"ethiopia", "ethiopian"})

                    filtered = [
                        c
                        for c in (candidates or [])
                        if isinstance(c, dict)
                        and any(alias in self._normalize_text(c.get("location")) for alias in country_aliases)
                    ]

                if filtered:
                    scoped_candidates = filtered

            best_candidate = self._pick_best_candidate(
                scoped_candidates,
                boq_code=boq_code,
                description=description,
                unit=unit,
                category=category,
            )
            # No positive-score candidate means we intentionally leave rate and amount blank.
            if best_candidate is None:
                logger.info(
                    "No BOQ pricing match found for description=%r unit=%r category=%r boq_code=%r",
                    description,
                    unit,
                    category,
                    boq_code,
                )
                return BOQPricingResult(False, None, None, cfg.BOQ_PRICING_UNMATCHED_SOURCE)

            rate = self._to_decimal(best_candidate.get("unit_price"))
            if rate is None:
                logger.info(
                    "Selected BOQ pricing candidate had no unit_price material_uuid=%s",
                    best_candidate.get("material_uuid"),
                )
                return BOQPricingResult(False, None, None, cfg.BOQ_PRICING_UNMATCHED_SOURCE, str(best_candidate.get("material_uuid") or ""), best_candidate)

            amount = self.calculate_amount(quantity_decimal, rate)
            return BOQPricingResult(
                True,
                rate.quantize(Decimal(cfg.BOQ_PRICING_MONEY_QUANTIZE), rounding=ROUND_HALF_UP),
                amount,
                cfg.BOQ_PRICING_MATCHED_SOURCE,
                str(best_candidate.get("material_uuid") or ""),
                best_candidate,
            )
        except Exception as error:
            logger.exception("Failed to resolve BOQ pricing: %s", error)
            return BOQPricingResult(False, None, None, cfg.BOQ_PRICING_UNMATCHED_SOURCE)
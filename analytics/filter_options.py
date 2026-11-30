"""Master filter metadata and period-window helpers for analytics modules."""

from __future__ import annotations

from typing import Any
import pandas as pd

from app_core.db import run_query
from app_core.filters import GlobalFilters


def load_filter_options() -> dict[str, pd.DataFrame]:
    """Load legal entities, plants, and product categories for global sidebar filters."""
    entities = run_query(
        """
        SELECT le.legal_entity_id, le.entity_code, le.entity_name, c.country_name
        FROM organization.legal_entities le
        JOIN master_data.countries c ON c.country_id = le.country_id
        ORDER BY le.entity_code
        """
    )
    plants = run_query(
        """
        SELECT p.plant_id, p.plant_code, p.plant_name, p.plant_type, p.legal_entity_id,
               le.entity_name, p.production_capacity_units
        FROM organization.plants p
        JOIN organization.legal_entities le ON le.legal_entity_id = p.legal_entity_id
        ORDER BY p.plant_code
        """
    )
    categories = run_query(
        """
        SELECT category_id, category_code, category_name
        FROM product.product_categories
        ORDER BY category_name
        """
    )
    date_bounds = run_query(
        "SELECT MIN(full_date) AS min_date, MAX(full_date) AS max_date FROM master_data.calendar"
    )
    return {
        "entities": entities,
        "plants": plants,
        "categories": categories,
        "date_bounds": date_bounds,
    }


def mv_where(
    filters: GlobalFilters,
    alias: str = "m",
    has_entity: bool = True,
    has_plant: bool = True,
    has_category: bool = True,
    use_prior: bool = False,
    prefix: str = "mv",
) -> tuple[str, dict[str, Any]]:
    """Build parameterized WHERE clause for monthly analytics materialized views."""
    s_date, e_date = filters.prior_window if use_prior else (filters.start_date, filters.end_date)
    clauses = [
        f"{alias}.month_start >= date_trunc('month', CAST(:{prefix}_s AS date))::date",
        f"{alias}.month_start <= CAST(:{prefix}_e AS date)",
    ]
    params: dict[str, Any] = {f"{prefix}_s": s_date, f"{prefix}_e": e_date}

    if has_entity and filters.legal_entity_ids:
        clauses.append(f"{alias}.legal_entity_id = ANY(:{prefix}_ent)")
        params[f"{prefix}_ent"] = list(filters.legal_entity_ids)
    if has_plant and filters.plant_ids:
        clauses.append(f"{alias}.plant_id = ANY(:{prefix}_plt)")
        params[f"{prefix}_plt"] = list(filters.plant_ids)
    if has_category and filters.category_ids:
        clauses.append(f"{alias}.category_id = ANY(:{prefix}_cat)")
        params[f"{prefix}_cat"] = list(filters.category_ids)
    return " AND ".join(clauses), params


def period_bucket_sql(col: str, granularity: str) -> str:
    """SQL expression truncating a date/month column to Month/Quarter/Year."""
    g = granularity.lower()
    if g == "year":
        return f"date_trunc('year', {col})::date"
    if g == "quarter":
        return f"date_trunc('quarter', {col})::date"
    return f"date_trunc('month', {col})::date"

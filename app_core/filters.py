"""Global filter context and shared parameterized SQL WHERE builder."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any


@dataclass(frozen=True)
class GlobalFilters:
    """Consistent global filter state shared across all 10 workspaces."""

    start_date: date
    end_date: date
    legal_entity_ids: tuple[int, ...] = ()
    plant_ids: tuple[int, ...] = ()
    category_ids: tuple[int, ...] = ()
    granularity: str = "Month"  # Month | Quarter | Year
    comparison_mode: str = "Prior Period"  # Prior Period | Prior Year | None

    @property
    def period_days(self) -> int:
        return max(1, (self.end_date - self.start_date).days + 1)

    @property
    def prior_window(self) -> tuple[date, date]:
        """Compute comparison window based on comparison_mode."""
        if self.comparison_mode == "Prior Year":
            try:
                p_start = self.start_date.replace(year=self.start_date.year - 1)
            except ValueError:
                p_start = self.start_date - timedelta(days=365)
            try:
                p_end = self.end_date.replace(year=self.end_date.year - 1)
            except ValueError:
                p_end = self.end_date - timedelta(days=365)
            return p_start, p_end
        p_end = self.start_date - timedelta(days=1)
        p_start = p_end - timedelta(days=self.period_days - 1)
        return p_start, p_end

    def to_label(self) -> str:
        """Human-readable audit summary of active filters."""
        parts = [f"Window: {self.start_date.isoformat()} to {self.end_date.isoformat()}"]
        parts.append(
            f"Entities: {len(self.legal_entity_ids)} selected"
            if self.legal_entity_ids
            else "Entities: All (12)"
        )
        parts.append(
            f"Plants: {len(self.plant_ids)} selected"
            if self.plant_ids
            else "Plants: All (40)"
        )
        parts.append(
            f"Categories: {len(self.category_ids)} selected"
            if self.category_ids
            else "Categories: All (80)"
        )
        parts.append(f"Grain: {self.granularity}")
        return " | ".join(parts)

    def to_cache_key(self) -> tuple[Any, ...]:
        return (
            self.start_date.isoformat(),
            self.end_date.isoformat(),
            self.legal_entity_ids,
            self.plant_ids,
            self.category_ids,
            self.granularity,
            self.comparison_mode,
        )


def build_where_clauses(
    filters: GlobalFilters,
    date_col: str | None = None,
    entity_col: str | None = None,
    plant_col: str | None = None,
    category_col: str | None = None,
    use_prior_period: bool = False,
    prefix: str = "f",
) -> tuple[str, dict[str, Any]]:
    """Build parameterized SQL WHERE clause (without leading WHERE) and bind dict."""
    clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {}
    s_date, e_date = filters.prior_window if use_prior_period else (filters.start_date, filters.end_date)

    if date_col:
        clauses.append(f"{date_col} >= :{prefix}_start_date AND {date_col} <= :{prefix}_end_date")
        params[f"{prefix}_start_date"] = s_date
        params[f"{prefix}_end_date"] = e_date

    if entity_col and filters.legal_entity_ids:
        clauses.append(f"{entity_col} = ANY(:{prefix}_entity_ids)")
        params[f"{prefix}_entity_ids"] = list(filters.legal_entity_ids)

    if plant_col and filters.plant_ids:
        clauses.append(f"{plant_col} = ANY(:{prefix}_plant_ids)")
        params[f"{prefix}_plant_ids"] = list(filters.plant_ids)

    if category_col and filters.category_ids:
        clauses.append(f"{category_col} = ANY(:{prefix}_category_ids)")
        params[f"{prefix}_category_ids"] = list(filters.category_ids)

    return " AND ".join(clauses), params


def date_trunc_expr(col: str, granularity: str) -> str:
    """Return PostgreSQL date_trunc expression for Month/Quarter/Year."""
    g = granularity.lower()
    if g == "year":
        return f"date_trunc('year', {col})::date"
    if g == "quarter":
        return f"date_trunc('quarter', {col})::date"
    return f"date_trunc('month', {col})::date"

import pandas as pd
from rapidfuzz import fuzz
from dataclasses import dataclass, field
from enum import Enum


class MatchType(Enum):
    EXACT = "Exact Match"
    CASE_INSENSITIVE = "Case-Insensitive Match"
    TRIMMED = "Trimmed Match"
    PARTIAL = "Partial Match"
    FUZZY = "Fuzzy Match"
    NO_MATCH = "No Match"


@dataclass
class MatchResult:
    source_index: int
    target_index: int | None
    source_value: str
    target_value: str | None
    match_type: MatchType
    similarity_score: float
    existing_target_data: str | None = None
    new_source_data: str | None = None


@dataclass
class MatchReport:
    matched: list[MatchResult] = field(default_factory=list)
    unmatched: list[MatchResult] = field(default_factory=list)
    duplicates: list[MatchResult] = field(default_factory=list)

    @property
    def total_source(self):
        return len(self.matched) + len(self.unmatched)

    @property
    def match_rate(self):
        if self.total_source == 0:
            return 0.0
        return len(self.matched) / self.total_source * 100


class DataMatcher:

    def __init__(self, fuzzy_threshold: float = 75.0):
        self.fuzzy_threshold = fuzzy_threshold

    def find_matches(self, source_keys: pd.Series, target_keys: pd.Series,
                     source_data: pd.Series | None = None,
                     target_data: pd.Series | None = None) -> MatchReport:
        report = MatchReport()

        target_exact = {}
        target_lower = {}
        target_stripped = {}
        seen_target_indices = set()

        for idx, val in target_keys.items():
            s = str(val).strip() if pd.notna(val) else ""
            if s not in target_exact:
                target_exact[s] = idx
            lower = s.lower()
            if lower not in target_lower:
                target_lower[lower] = idx
            if s not in target_stripped:
                target_stripped[s] = idx

        target_str_list = [(idx, str(v).strip() if pd.notna(v) else "") for idx, v in target_keys.items()]

        for src_idx, src_val in source_keys.items():
            src_str = str(src_val).strip() if pd.notna(src_val) else ""
            src_data_val = str(source_data.iloc[src_idx]) if source_data is not None and src_idx < len(source_data) else None

            match = self._try_match(src_str, target_exact, target_lower, target_stripped, target_str_list)

            if match is not None:
                t_idx, match_type, score = match

                if t_idx in seen_target_indices:
                    tgt_data_val = str(target_data.iloc[t_idx]) if target_data is not None and t_idx < len(target_data) else None
                    result = MatchResult(
                        source_index=src_idx, target_index=t_idx,
                        source_value=src_str,
                        target_value=str(target_keys.iloc[t_idx]).strip() if pd.notna(target_keys.iloc[t_idx]) else "",
                        match_type=match_type, similarity_score=score,
                        existing_target_data=tgt_data_val, new_source_data=src_data_val
                    )
                    report.duplicates.append(result)
                    report.matched.append(result)
                else:
                    seen_target_indices.add(t_idx)
                    tgt_data_val = str(target_data.iloc[t_idx]) if target_data is not None and t_idx < len(target_data) else None
                    result = MatchResult(
                        source_index=src_idx, target_index=t_idx,
                        source_value=src_str,
                        target_value=str(target_keys.iloc[t_idx]).strip() if pd.notna(target_keys.iloc[t_idx]) else "",
                        match_type=match_type, similarity_score=score,
                        existing_target_data=tgt_data_val, new_source_data=src_data_val
                    )
                    report.matched.append(result)
            else:
                result = MatchResult(
                    source_index=src_idx, target_index=None,
                    source_value=src_str, target_value=None,
                    match_type=MatchType.NO_MATCH, similarity_score=0.0,
                    new_source_data=src_data_val
                )
                report.unmatched.append(result)

        return report

    def _try_match(self, src_str, target_exact, target_lower, target_stripped, target_str_list):
        if src_str in target_exact:
            return target_exact[src_str], MatchType.EXACT, 100.0

        src_lower = src_str.lower()
        if src_lower in target_lower:
            return target_lower[src_lower], MatchType.CASE_INSENSITIVE, 100.0

        src_stripped = src_str.strip()
        if src_stripped in target_stripped:
            return target_stripped[src_stripped], MatchType.TRIMMED, 100.0

        for t_idx, t_str in target_str_list:
            if src_lower in t_str.lower() or t_str.lower() in src_lower:
                if len(src_lower) > 2 and len(t_str) > 2:
                    return t_idx, MatchType.PARTIAL, 90.0

        best_score = 0
        best_idx = None
        for t_idx, t_str in target_str_list:
            if not t_str:
                continue
            score = fuzz.ratio(src_lower, t_str.lower())
            if score > best_score:
                best_score = score
                best_idx = t_idx

        if best_score >= self.fuzzy_threshold and best_idx is not None:
            return best_idx, MatchType.FUZZY, best_score

        return None

    @staticmethod
    def suggest_key_columns(source_cols: list[str], target_cols: list[str],
                            threshold: float = 60.0) -> list[tuple[str, str, float]]:
        suggestions = []
        for s_col in source_cols:
            best_score = 0
            best_match = None
            for t_col in target_cols:
                score = fuzz.ratio(s_col.lower().strip(), t_col.lower().strip())
                if score > best_score:
                    best_score = score
                    best_match = t_col
            if best_score >= threshold and best_match is not None:
                suggestions.append((s_col, best_match, best_score))
        return sorted(suggestions, key=lambda x: x[2], reverse=True)

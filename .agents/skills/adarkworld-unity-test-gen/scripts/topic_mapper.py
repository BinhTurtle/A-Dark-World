#!/usr/bin/env python3
"""
Shared per-topic dependency resolver for adarkworld-unity-test-gen v1.1.0.
Maps each Acceptance Criterion mentioning missing_context to specific S05 decision
topics instead of unlocking the entire spec when a single decision exists.
"""

from __future__ import annotations

import re

STOPWORDS = {
    "cần", "trong", "theo", "từng", "trạng", "thái", "của", "cho", "và", "hay",
    "hoặc", "khi", "với", "tại", "mức", "được", "này", "các", "những", "một",
    "thông", "số", "chi", "tiết", "làm", "rõ", "chốt", "missing_context",
    "unity", "units", "đống", "lửa", "hành", "vi", "từ", "đến", "như", "sau",
    "là", "gì", "bao", "nhiêu", "nếu", "thì", "về", "bản", "nhân", "vật",
}


def tokenize(text: str) -> set[str]:
    raw = re.findall(r"[^\W\d_]{2,}|[a-zA-Z0-9_]{3,}", text.lower())
    return {tok for tok in raw if tok not in STOPWORDS}


def extract_resolved_topics(decisions_data: dict | None) -> set[str]:
    resolved: set[str] = set()
    if not decisions_data:
        return resolved
    for item in decisions_data.get("decisions", []):
        if isinstance(item, dict) and item.get("approved_decision") and item.get("field_or_topic"):
            resolved.add(str(item["field_or_topic"]))
    return resolved


def infer_ac_topics(ac: dict, missing_context_items: list[dict]) -> tuple[list[str], bool]:
    """
    Returns (dependent_topic_names, mentions_missing_context).
    Supports explicit 'depends_on_topics' on AC entries or infers matching topic(s)
    from missing_context, prioritizing the parenthetical around missing_context and 'then'.
    """
    explicit = ac.get("depends_on_topics")
    if isinstance(explicit, list) and explicit:
        return [str(t) for t in explicit], True

    then_text = str(ac.get("then", ""))
    given_text = str(ac.get("given", ""))
    mentions_missing = ("missing_context" in then_text.lower()) or ("missing_context" in given_text.lower())
    if not mentions_missing:
        return [], False

    paren_match = re.search(r"\(([^)]*missing_context[^)]*)\)", then_text, flags=re.IGNORECASE)
    paren_tokens = tokenize(paren_match.group(1)) if paren_match else set()
    then_tokens = tokenize(then_text)
    full_tokens = tokenize(
        f"{ac.get('given', '')} {ac.get('when', '')} {then_text} {ac.get('source_quote', '')}"
    )

    def score_with_tokens(query_tokens: set[str]) -> list[tuple[int, str]]:
        hits: list[tuple[int, str]] = []
        for mc in missing_context_items:
            if not isinstance(mc, dict) or not mc.get("field_or_topic"):
                continue
            topic = str(mc["field_or_topic"])
            title_tokens = tokenize(topic)
            question_tokens = tokenize(str(mc.get("question_for_human", "")))
            score = 3 * len(query_tokens & title_tokens) + len(query_tokens & question_tokens)
            if score > 0:
                hits.append((score, topic))
        return hits

    all_topics = [
        str(mc["field_or_topic"])
        for mc in missing_context_items
        if isinstance(mc, dict) and mc.get("field_or_topic")
    ]

    scored = score_with_tokens(paren_tokens) if paren_tokens else []
    if not scored:
        scored = score_with_tokens(then_tokens)
    if not scored:
        scored = score_with_tokens(full_tokens)

    if not scored:
        return all_topics, True

    top_score = max(s for s, _ in scored)
    matched = [topic for s, topic in scored if s == top_score]
    return matched, True


def ac_needs_ignore_guard(
    ac: dict,
    missing_context_items: list[dict],
    resolved_topics: set[str],
    legacy_coarse_unlock: bool = False,
) -> tuple[bool, list[str]]:
    deps, mentions_missing = infer_ac_topics(ac, missing_context_items)
    if not mentions_missing:
        return False, []
    if legacy_coarse_unlock:
        return len(resolved_topics) == 0, deps
    if not deps:
        return len(resolved_topics) == 0, []
    unresolved = [t for t in deps if t not in resolved_topics]
    return len(unresolved) > 0, unresolved

"""Shared CLI plumbing: handler result shape and listing helpers.

Every command group module parses, calls one domain function, and
formats; the formatting conventions (single record, listing,
pagination arguments, exit status) live here once so a new group
cannot drift from the contract the others follow.
"""

from __future__ import annotations

import argparse
import typing

HandlerResult = tuple[object, int]


class RecordLike(typing.Protocol):
    def as_dict(self) -> dict[str, object]: ...


def record_result(record: RecordLike) -> HandlerResult:
    """Uniform single-record answer: the record as a dict, exit 0."""
    return record.as_dict(), 0


def listing_payload(rows: typing.Sequence[RecordLike]) -> HandlerResult:
    """Uniform list answer: records as dicts, exit 0."""
    return [row.as_dict() for row in rows], 0


def page_arguments(parser: argparse.ArgumentParser) -> None:
    """Shared listing bounds; domain validation rejects bad values."""
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--offset", type=int, default=0)


def sample_test_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments every sampled lot test shares (viability, health)."""
    parser.add_argument("--lot-id", required=True, type=int)
    parser.add_argument("--test-date", required=True)
    parser.add_argument("--seeds-tested", required=True, type=int)
    parser.add_argument("--analyst", required=True)
    parser.add_argument("--notes", default="")

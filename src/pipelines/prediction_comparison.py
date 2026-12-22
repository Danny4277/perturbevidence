"""Compare two verified predictions' outputs, and say what the comparison cannot support.

The methodology is `docs/phase6c/comparison-protocol.md`, written before this module; this is
its implementation and the document is the specification.

What this module does: takes two ``PredictionSelection`` objects, each already verified by
``prediction_selection`` (so an unregistered, modified or invalid artifact never reaches
here), and produces one deterministic, exportable ``ComparisonResult`` describing the
relationship between their ranked token lists.

What it refuses to do, and why each refusal is in the code rather than in a caveat:

* **It never reports biological directional agreement.** Two predictions giving a gene the
  same sign is a string comparison. That the gene's expression moves the same way, against a
  comparable reference, needs each prediction's token semantics to have been independently
  established -- the requirement Phase 6B recorded as blocking. The metric exists in the
  result, permanently unavailable, with that requirement as its reason.
* **It never compares magnitudes.** Equal representation strings do not make two decoded
  arrays comparable: the manifest schema records no units and no normalization, so two
  artifacts can both say ``log2_fold_change`` and mean different things. The requirement list
  is evaluated field by field and reported; today it cannot be satisfied.
* **It never treats missing metadata as matching.** Every comparability field is ``match``,
  ``differ`` or ``unknown``, and two silences are ``unknown``.
* **It never reports an undefined metric as zero.** An empty union, fewer than two shared
  genes, a mean over nothing: each is unavailable with its reason.

Nothing here is time-dependent or randomized: the same two selections always produce the same
result, byte for byte.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Literal

from src.pipelines.prediction_selection import PredictionSelection

#: Bumped when a metric definition changes. Part of every result, so an exported comparison
#: says which definitions produced it.
COMPARISON_VERSION = "prediction-comparison-v1"

#: Default top-k cut-offs. 25 is the length of the committed reference prediction's token
#: list, so it is the point at which that prediction is exhausted.
DEFAULT_TOP_K = (5, 10, 25)

ComparisonClass = Literal[
    "descriptive_only",
    "matched_conditions",
    "cross_context",
]

FieldStatus = Literal["match", "differ", "unknown"]

NOT_RECORDED = "not recorded"

#: Attached verbatim to every result. Six sentences that a reader of an exported comparison
#: needs in front of them, whatever they do with the numbers.
STANDING_LIMITATIONS = (
    "Prediction overlap is not experimental validation: nothing here was measured.",
    "Prediction overlap is not a causal mechanism: nothing was perturbed outside a prompt.",
    "Prediction overlap is not statistical significance: no null distribution was built and "
    "no p-value is computed.",
    "Prediction overlap is not therapeutic effectiveness.",
    "Every metric here describes two generated token lists. Agreement between them may "
    "reflect shared biology, shared training data, shared prompt structure or a shared "
    "gene-frequency prior, and this comparison cannot tell those apart.",
    "The manifest schema records no gene vocabulary, so a symbol absent from one prediction "
    "cannot be distinguished from a symbol that prediction could not emit. Every set metric "
    "below inherits that ambiguity.",
)

#: The reason biological directional agreement is never reported. Phase 6B's blocking
#: requirement, preserved here as the code's own refusal rather than as documentation.
DIRECTIONAL_AGREEMENT_UNAVAILABLE = (
    "Not licensed. Biological directional agreement requires each prediction's token "
    "semantics to have been independently established -- against held-out measurements or a "
    "validated decoder -- and Phase 6B recorded that as blocking: no additional genuine "
    "prediction may be activated before its token semantics have been independently "
    "established. A manifest asserting a direction reference is not evidence of one, and the "
    "committed reference prediction's own sign semantics remain qualified by the unresolved "
    "decoder direction caveat. Signed-token agreement is reported instead, and it is a "
    "string comparison."
)


class ComparisonError(ValueError):
    """A comparison that cannot be made at all, as opposed to a metric that is unavailable."""


# --------------------------------------------------------------------------- inputs


@dataclass(frozen=True)
class RankedToken:
    """One signed token at one rank. The unit every metric is computed from."""

    symbol: str
    direction: Literal["up", "down"]
    rank: int

    @property
    def signed(self) -> str:
        return ("+" if self.direction == "up" else "-") + self.symbol


@dataclass(frozen=True)
class ComparisonConfig:
    """What was asked for. Part of the result, so a comparison can be reproduced."""

    top_k: tuple[int, ...] = DEFAULT_TOP_K
    #: Below this many shared genes a rank correlation is reported with a limitation
    #: attached rather than presented as a finding.
    small_sample_shared: int = 5

    def as_dict(self) -> dict:
        return {"top_k": list(self.top_k), "small_sample_shared": self.small_sample_shared}


def _tokens_of(selection: PredictionSelection) -> tuple[RankedToken, ...]:
    """A selection's ranked tokens, in rank order, with duplicate symbols refused.

    A symbol appearing twice in one list would make "its rank" ambiguous and every rank
    metric arbitrary. The artifact loader already refuses a repeated symbol, so this is a
    guard against a future caller, not a live case.
    """
    tokens = tuple(
        RankedToken(symbol=g.symbol, direction=g.direction, rank=g.rank)
        for g in selection.predictions.genes
    )
    symbols = [t.symbol for t in tokens]
    if len(set(symbols)) != len(symbols):
        duplicates = sorted({s for s in symbols if symbols.count(s) > 1})
        raise ComparisonError(
            f"{selection.prediction_id!r} lists {', '.join(duplicates)} more than once; a "
            "symbol's rank would be ambiguous and every rank metric meaningless"
        )
    return tokens


# --------------------------------------------------------------------------- metrics


@dataclass(frozen=True)
class Unavailable:
    """A metric that was asked for and is not being given, with why.

    Three kinds, kept apart because they mean different things to a reader: ``undefined``
    (the arithmetic has no value), ``insufficient_data`` (there was not enough to compute it
    from) and ``not_licensed`` (it is computable and must not be reported).
    """

    kind: Literal["undefined", "insufficient_data", "not_licensed"]
    reason: str

    def as_dict(self) -> dict:
        return {"available": False, "kind": self.kind, "reason": self.reason}


@dataclass(frozen=True)
class TopKOverlap:
    """Overlap within the first *k* of each list, with the denominator spelled out."""

    requested_k: int
    #: ``min(k, len(left), len(right))``: the largest overlap the two lists could have had.
    denominator: int
    overlap: int
    left_length: int
    right_length: int
    shared: tuple[str, ...]

    @property
    def truncated(self) -> bool:
        return self.denominator < self.requested_k

    def as_dict(self) -> dict:
        return {
            "available": True,
            "requested_k": self.requested_k,
            "effective_k": self.denominator,
            "denominator": self.denominator,
            "overlap": self.overlap,
            "fraction": self.overlap / self.denominator if self.denominator else None,
            "left_length": self.left_length,
            "right_length": self.right_length,
            "shared": list(self.shared),
            "note": (
                f"one prediction is shorter than k={self.requested_k}; the denominator is "
                f"{self.denominator}, the shorter list was not padded"
                if self.truncated
                else ""
            ),
        }


@dataclass(frozen=True)
class RankDifference:
    symbol: str
    left_rank: int
    right_rank: int

    @property
    def difference(self) -> int:
        """Right minus left: positive means the symbol sits later in the right list."""
        return self.right_rank - self.left_rank

    def as_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "left_rank": self.left_rank,
            "right_rank": self.right_rank,
            "difference": self.difference,
        }


@dataclass(frozen=True)
class TokenMetrics:
    """Everything computable from two ranked token lists. Descriptive, every one of them."""

    left_length: int
    right_length: int
    shared: tuple[str, ...]
    unique_left: tuple[str, ...]
    unique_right: tuple[str, ...]
    jaccard: float | Unavailable
    top_k: tuple[TopKOverlap, ...] | Unavailable
    identical_signs: int | Unavailable
    opposite_signs: int | Unavailable
    rank_differences: tuple[RankDifference, ...]
    mean_absolute_rank_difference: float | Unavailable
    spearman: float | Unavailable
    #: Number of shared genes every shared-gene metric above was computed over. Reported
    #: beside the correlation always, since the coefficient alone says nothing about n.
    shared_count: int = 0

    def as_dict(self) -> dict:
        def value(v):
            return v.as_dict() if isinstance(v, Unavailable) else {"available": True, "value": v}

        return {
            "left_length": self.left_length,
            "right_length": self.right_length,
            "shared_symbols": list(self.shared),
            "unique_to_left": list(self.unique_left),
            "unique_to_right": list(self.unique_right),
            "shared_count": self.shared_count,
            "jaccard_similarity": value(self.jaccard),
            "top_k_overlap": (
                self.top_k.as_dict()
                if isinstance(self.top_k, Unavailable)
                else [o.as_dict() for o in self.top_k]
            ),
            "signed_token_agreement": {
                "identical": value(self.identical_signs),
                "opposite": value(self.opposite_signs),
                "denominator": self.shared_count,
                "note": (
                    "A string comparison of token signs. Not biological directional "
                    "agreement; see biological_directional_agreement."
                ),
            },
            "rank_differences": [d.as_dict() for d in self.rank_differences],
            "mean_absolute_rank_difference": value(self.mean_absolute_rank_difference),
            "spearman_rank_correlation": {
                **value(self.spearman),
                "shared_genes": self.shared_count,
                "p_value": None,
                "note": "No significance test is performed; no p-value is computed.",
            },
            "biological_directional_agreement": Unavailable(
                kind="not_licensed", reason=DIRECTIONAL_AGREEMENT_UNAVAILABLE
            ).as_dict(),
        }


def _spearman(pairs: list[tuple[int, int]]) -> float:
    """Spearman's rho over distinct ranks: Pearson's r on the two rank vectors.

    Ranks within one prediction are distinct (a repeated symbol is refused upstream), so the
    shared symbols' ranks have no ties and the rank-difference form is exact. It is still
    computed as Pearson on the within-shared orderings, which is the same number and does not
    assume consecutive ranks.
    """
    n = len(pairs)
    left = _within_order([p[0] for p in pairs])
    right = _within_order([p[1] for p in pairs])
    mean_l = sum(left) / n
    mean_r = sum(right) / n
    cov = sum((a - mean_l) * (b - mean_r) for a, b in zip(left, right, strict=True))
    var_l = sum((a - mean_l) ** 2 for a in left)
    var_r = sum((b - mean_r) ** 2 for b in right)
    if var_l == 0 or var_r == 0:  # impossible with distinct ranks; not silently a zero
        raise ComparisonError("a rank vector has no variance, so no correlation is defined")
    return cov / (var_l * var_r) ** 0.5


def _within_order(ranks: list[int]) -> list[int]:
    """Positions of these ranks among themselves: 1 for the smallest, 2 for the next."""
    order = {r: i for i, r in enumerate(sorted(ranks), start=1)}
    return [order[r] for r in ranks]


def token_metrics(
    left: tuple[RankedToken, ...],
    right: tuple[RankedToken, ...],
    config: ComparisonConfig = ComparisonConfig(),
) -> TokenMetrics:
    """The descriptive comparison of two ranked token lists.

    Pure: two lists in, one value out, no I/O and no state. Every unavailable metric says
    which of the three kinds it is, and none of them is a zero.
    """
    left_by_symbol = {t.symbol: t for t in left}
    right_by_symbol = {t.symbol: t for t in right}
    shared = tuple(sorted(set(left_by_symbol) & set(right_by_symbol)))
    union = set(left_by_symbol) | set(right_by_symbol)
    unique_left = tuple(sorted(set(left_by_symbol) - set(right_by_symbol)))
    unique_right = tuple(sorted(set(right_by_symbol) - set(left_by_symbol)))

    if union:
        jaccard: float | Unavailable = len(shared) / len(union)
    else:
        jaccard = Unavailable(
            kind="undefined",
            reason=(
                "Jaccard similarity is |shared| / |union| and both predictions are empty, so "
                "the denominator is zero. This is undefined, not a similarity of 0."
            ),
        )

    if not left or not right:
        empty = "left" if not left else "right"
        both = "both predictions are" if not left and not right else f"the {empty} prediction is"
        top_k: tuple[TopKOverlap, ...] | Unavailable = Unavailable(
            kind="insufficient_data",
            reason=(
                f"Top-k overlap needs a first k from each list and {both} empty, so there is "
                "no denominator. Not an overlap of 0."
            ),
        )
    else:
        top_k = tuple(_top_k_overlap(left, right, k) for k in sorted(set(config.top_k)) if k > 0)

    if shared:
        identical: int | Unavailable = sum(
            1 for s in shared if left_by_symbol[s].direction == right_by_symbol[s].direction
        )
        opposite: int | Unavailable = len(shared) - identical
        differences = tuple(
            RankDifference(
                symbol=s, left_rank=left_by_symbol[s].rank, right_rank=right_by_symbol[s].rank
            )
            for s in shared
        )
        mean_abs: float | Unavailable = sum(abs(d.difference) for d in differences) / len(
            differences
        )
    else:
        no_shared = (
            "The two predictions share no gene symbol, so there is nothing to compare "
            "per gene. Not an agreement of 0: the metric has no denominator."
        )
        identical = Unavailable(kind="undefined", reason=no_shared)
        opposite = Unavailable(kind="undefined", reason=no_shared)
        differences = ()
        mean_abs = Unavailable(kind="undefined", reason=no_shared)

    if len(shared) >= 2:
        spearman: float | Unavailable = _spearman(
            [(left_by_symbol[s].rank, right_by_symbol[s].rank) for s in shared]
        )
    else:
        spearman = Unavailable(
            kind="insufficient_data",
            reason=(
                f"A rank correlation needs at least two shared genes and there "
                f"{'is 1' if len(shared) == 1 else 'are 0'}. Undefined, not 0."
            ),
        )

    return TokenMetrics(
        left_length=len(left),
        right_length=len(right),
        shared=shared,
        unique_left=unique_left,
        unique_right=unique_right,
        jaccard=jaccard,
        top_k=top_k,
        identical_signs=identical,
        opposite_signs=opposite,
        rank_differences=differences,
        mean_absolute_rank_difference=mean_abs,
        spearman=spearman,
        shared_count=len(shared),
    )


def _top_k_overlap(
    left: tuple[RankedToken, ...], right: tuple[RankedToken, ...], k: int
) -> TopKOverlap:
    """Overlap of the first *k* by rank, with ``min(k, len(left), len(right))`` as the
    denominator: the shorter list is never padded and never divided by a *k* it could not
    reach."""
    left_top = {t.symbol for t in sorted(left, key=lambda t: t.rank)[:k]}
    right_top = {t.symbol for t in sorted(right, key=lambda t: t.rank)[:k]}
    shared = tuple(sorted(left_top & right_top))
    return TopKOverlap(
        requested_k=k,
        denominator=min(k, len(left), len(right)),
        overlap=len(shared),
        left_length=len(left),
        right_length=len(right),
        shared=shared,
    )


# ------------------------------------------------------------------- comparability


#: One comparability field: where each side's value comes from, and whether a difference in it
#: is a confound for the comparison. ``quantitative`` marks the fields that must match before
#: any magnitude comparison, as the protocol's requirement table has them.
@dataclass(frozen=True)
class FieldComparison:
    field_name: str
    left: str
    right: str
    status: FieldStatus
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "field": self.field_name,
            "left": self.left,
            "right": self.right,
            "status": self.status,
            "note": self.note,
        }


def _recorded(value) -> str:
    """A recorded value as a string, or ``not recorded``. ``0`` is recorded; ``None`` is not."""
    if value is None:
        return NOT_RECORDED
    text = str(value).strip()
    return text if text else NOT_RECORDED


#: A dose for a genetic knockdown is not a missing value: the recorded perturbation kind
#: says none applies. Two predictions that both record a genetic perturbation therefore agree
#: about the dose, and this string -- distinct from ``not recorded`` -- is how they say so.
NOT_APPLICABLE = "not applicable"


def _amount(value: float | None, units: str | None, kind: str) -> str:
    """A dose or exposure as recorded. ``not applicable`` where the kind excludes one,
    ``not recorded`` where one could apply and none was given."""
    if value is None:
        # "other" is deliberately unknown rather than not applicable: the manifest does not
        # say whether a dose would have applied, so neither does this.
        return NOT_APPLICABLE if kind == "genetic" else NOT_RECORDED
    return f"{value:g} {units}".strip() if units else f"{value:g} (units not recorded)"


def comparability_fields(selection: PredictionSelection) -> dict[str, str]:
    """Every field the protocol compares, read from what the selection actually records.

    The reference prediction records no organism and no model revision -- its provenance
    carries a model id, an accelerator and a framework, not a revision -- so those come back
    ``not recorded`` rather than being filled in from what everyone knows about K562. Same for
    the gene vocabulary, which the manifest schema has no field for at all: unknown on every
    prediction, including artifacts, until such a field exists.
    """
    m = selection.manifest
    pert = m.perturbation if m else None
    bio = m.context if m else None
    decoder = m.decoder if m else None
    context = selection.context
    # The committed reference run is a CRISPRi knockdown, and an artifact's kind is recorded;
    # either way the kind is known before a dose is asked about.
    kind = pert.kind if pert else "genetic"
    return {
        "organism": _recorded(bio.organism if bio else None),
        "cell_line": _recorded(context.cell_line),
        "dataset": _recorded(context.dataset),
        "control_cell": _recorded(bio.control_cell_id if bio else None),
        "perturbation_kind": _recorded(kind),
        "perturbation_type": _recorded(context.perturbation_type),
        "perturbation_target": _recorded(context.perturbation_target),
        "dose": _amount(
            pert.drug_concentration if pert else None,
            pert.drug_concentration_units if pert else None,
            kind,
        ),
        "exposure": _amount(
            pert.exposure_duration if pert else None,
            pert.exposure_duration_units if pert else None,
            kind,
        ),
        "model_name": _recorded(m.model.name if m else selection.provenance.model_id),
        "model_revision": _recorded(m.model.revision if m else None),
        "decoding": _recorded(m.model.decoding if m else selection.provenance.decoding),
        "generation_settings": _recorded(
            json.dumps(m.model.generation_settings, sort_keys=True)
            if m and m.model.generation_settings
            else (
                json.dumps({"max_new_tokens": selection.provenance.max_new_tokens}, sort_keys=True)
                if selection.provenance.max_new_tokens is not None
                else None
            )
        ),
        "gene_vocabulary": NOT_RECORDED,
        "decoded_values_representation": _recorded(
            m.decoded_values_representation
            if m
            else ("log2_fold_change" if selection.decoded_values_available else None)
        ),
        "decoder_name": _recorded(decoder.name if decoder else None),
        "decoder_revision": _recorded(decoder.revision if decoder else None),
        "baseline_semantics": _recorded(
            decoder.baseline_description
            if decoder
            else (selection.predictions.direction_reference if m is None else None)
        ),
    }


#: Fields whose difference makes a comparison cross-context rather than matched. The
#: remaining fields are about how numbers should be read, not about the experiment.
CONDITION_FIELDS = (
    "organism",
    "cell_line",
    "dataset",
    "control_cell",
    "perturbation_kind",
    "perturbation_type",
    "perturbation_target",
    "dose",
    "exposure",
    "model_name",
    "model_revision",
    "decoding",
    "generation_settings",
)

FIELD_NOTES = {
    "gene_vocabulary": (
        "The manifest schema has no field for the gene vocabulary, so this is unknown for "
        "every prediction. A symbol missing from one list cannot be told from one that "
        "prediction could not emit."
    ),
    "model_revision": (
        "The committed reference run records a model id, an accelerator and a framework, but "
        "no model revision, so a comparison involving it leaves this unknown."
    ),
    "organism": (
        "Recorded only in an artifact manifest's biological context. The committed reference "
        "run has no field for it, so it is unknown rather than assumed."
    ),
}


def compare_fields(
    left: PredictionSelection, right: PredictionSelection
) -> tuple[FieldComparison, ...]:
    """Each comparability field as match, differ or unknown. Two silences are unknown."""
    left_fields = comparability_fields(left)
    right_fields = comparability_fields(right)
    out = []
    for name in left_fields:
        a, b = left_fields[name], right_fields[name]
        if a == NOT_RECORDED or b == NOT_RECORDED:
            status: FieldStatus = "unknown"
        else:
            status = "match" if a == b else "differ"
        out.append(FieldComparison(name, a, b, status, FIELD_NOTES.get(name, "")))
    return tuple(out)


@dataclass(frozen=True)
class Requirement:
    """One precondition for comparing magnitudes, and whether it is satisfied."""

    name: str
    satisfied: bool
    detail: str

    def as_dict(self) -> dict:
        return {"requirement": self.name, "satisfied": self.satisfied, "detail": self.detail}


def magnitude_requirements(
    left: PredictionSelection, right: PredictionSelection, fields: tuple[FieldComparison, ...]
) -> tuple[Requirement, ...]:
    """The protocol's requirement table, evaluated for this pair.

    Units and normalization have no manifest field, so they are unsatisfiable today and the
    requirement says exactly that rather than being omitted. The rest are checked against
    what is recorded, so this returns the real reason a given pair is refused.
    """
    by_name = {f.field_name: f for f in fields}
    both_decoded = left.decoded_values_available and right.decoded_values_available
    quantity = by_name["decoded_values_representation"]
    baseline = by_name["baseline_semantics"]
    conditions = [f for f in fields if f.field_name in CONDITION_FIELDS]
    unmatched = [f.field_name for f in conditions if f.status != "match"]
    return (
        Requirement(
            "decoded values on both sides",
            both_decoded,
            "both predictions record decoded values"
            if both_decoded
            else (
                "at least one prediction records signed tokens only, so there is no "
                "magnitude to compare"
            ),
        ),
        Requirement(
            "same quantity",
            quantity.status == "match",
            f"decoded_values_representation: {quantity.left} vs {quantity.right} "
            f"({quantity.status})",
        ),
        Requirement(
            "documented units",
            False,
            "The manifest schema has no units field. Two artifacts can both declare "
            "log2_fold_change while one is a ratio of normalized counts and the other of raw "
            "counts, and nothing recorded distinguishes them. Unsatisfiable until such a "
            "field exists; see the Phase 6D prerequisites.",
        ),
        Requirement(
            "documented normalization",
            False,
            "The manifest schema has no normalization field, so how each array was scaled is "
            "unrecorded on both sides. Unsatisfiable until such a field exists.",
        ),
        Requirement(
            "same baseline semantics",
            baseline.status == "match",
            f"baseline description: {baseline.left!r} vs {baseline.right!r} "
            f"({baseline.status}). Free text, so equality here is string equality, not "
            "established equivalence.",
        ),
        Requirement(
            "matched biological and generation conditions",
            not unmatched,
            "all recorded conditions match"
            if not unmatched
            else "not matched or not recorded: " + ", ".join(unmatched),
        ),
    )


def classify(fields: tuple[FieldComparison, ...]) -> tuple[ComparisonClass, str]:
    """Which of the protocol's comparison classes this pair falls in, and why."""
    conditions = [f for f in fields if f.field_name in CONDITION_FIELDS]
    differ = [f.field_name for f in conditions if f.status == "differ"]
    unknown = [f.field_name for f in conditions if f.status == "unknown"]
    if not differ and not unknown:
        return (
            "matched_conditions",
            "Every recorded condition matches and none is unknown, so this is a "
            "reproducibility comparison of two runs of the same thing. No condition was "
            "varied, so no difference between the lists can be attributed to one.",
        )
    if differ:
        return (
            "cross_context",
            "Recorded conditions differ in: "
            + ", ".join(differ)
            + ("; and are unknown in: " + ", ".join(unknown) + ". " if unknown else ". ")
            + "With more than one condition unmatched, no difference between the lists can "
            "be attributed to any single one of them.",
        )
    return (
        "descriptive_only",
        "No recorded condition differs, but these are unknown on at least one side: "
        + ", ".join(unknown)
        + ". Unknown is not a match, so this is not a matched comparison; the metrics "
        "describe the two token lists and nothing else.",
    )


# --------------------------------------------------------------------------- result


@dataclass(frozen=True)
class ComparisonResult:
    """One comparison, complete and exportable. Deterministic: no clock, no randomness."""

    comparison_version: str
    config: ComparisonConfig
    left: dict
    right: dict
    metrics: TokenMetrics
    fields: tuple[FieldComparison, ...]
    classification: ComparisonClass
    classification_reason: str
    magnitude: tuple[Requirement, ...]
    limitations: tuple[str, ...] = field(default=STANDING_LIMITATIONS)

    @property
    def magnitude_available(self) -> bool:
        return all(r.satisfied for r in self.magnitude)

    def as_dict(self) -> dict:
        unmet = [r.name for r in self.magnitude if not r.satisfied]
        return {
            "comparison_version": self.comparison_version,
            "protocol": "docs/phase6c/comparison-protocol.md",
            "configuration": self.config.as_dict(),
            "metric_definitions": METRIC_DEFINITIONS,
            "left": self.left,
            "right": self.right,
            "classification": {
                "class": self.classification,
                "reason": self.classification_reason,
            },
            "context_differences": [f.as_dict() for f in self.fields],
            "metrics": self.metrics.as_dict(),
            "quantitative_magnitude_comparison": (
                {"available": True, "requirements": [r.as_dict() for r in self.magnitude]}
                if self.magnitude_available
                else {
                    "available": False,
                    "kind": "not_licensed",
                    "reason": (
                        "Comparability of the decoded numbers is not documented. Unmet "
                        "requirements: " + "; ".join(unmet) + "."
                    ),
                    "requirements": [r.as_dict() for r in self.magnitude],
                }
            ),
            "limitations": list(self.limitations),
        }

    def to_json(self) -> str:
        """Stable JSON: sorted nowhere it would reorder meaning, indented, newline-terminated."""
        return json.dumps(self.as_dict(), indent=2) + "\n"


METRIC_DEFINITIONS = {
    "jaccard_similarity": "|shared symbols| / |union of symbols|; undefined when both lists "
    "are empty.",
    "top_k_overlap": "Symbols shared among the first k by rank, over a denominator of "
    "min(k, len(left), len(right)); the shorter list is never padded.",
    "signed_token_agreement": "Among shared symbols, how many carry the same sign in both "
    "lists and how many carry opposite signs. A string comparison, not a biological claim.",
    "rank_differences": "For each shared symbol, right rank minus left rank, each rank taken "
    "within its own full list.",
    "mean_absolute_rank_difference": "Mean of |right rank - left rank| over shared symbols; "
    "undefined when none are shared.",
    "spearman_rank_correlation": "Pearson correlation of the two within-shared rank "
    "orderings; defined for at least two shared genes, reported with that count, and with no "
    "significance test.",
    "biological_directional_agreement": "Never reported. See its reason field.",
}


def _describe(selection: PredictionSelection) -> dict:
    """One side's identity and complete recorded context, as the result carries it."""
    return {
        "prediction_id": selection.prediction_id,
        "label": selection.label,
        "origin": selection.origin,
        "identity": selection.identity,
        "cache_digest": selection.cache_digest(),
        "synthetic": selection.synthetic,
        "synthetic_note": (selection.manifest.synthetic_note if selection.manifest else ""),
        "token_count": len(selection.predictions.genes),
        "ranked_tokens": [t.signed for t in _tokens_of(selection)],
        "decoded_values_available": selection.decoded_values_available,
        "direction_reference": selection.predictions.direction_reference,
        "direction_reference_known": selection.direction_reference_known,
        "experimental_context": selection.context.model_dump(),
        "provenance": selection.provenance.model_dump(),
        "comparability_fields": comparability_fields(selection),
        "scientific_limitations": list(selection.limitations),
    }


def compare_selections(
    left: PredictionSelection,
    right: PredictionSelection,
    config: ComparisonConfig = ComparisonConfig(),
) -> ComparisonResult:
    """Compare two verified selections. The only entry point a caller needs.

    Both arguments must already have been verified by ``prediction_selection``; nothing here
    loads, re-checks or repairs an artifact, and comparing a prediction with itself is allowed
    and reported as such rather than refused.
    """
    for side, selection in (("left", left), ("right", right)):
        if not isinstance(selection, PredictionSelection):
            raise ComparisonError(
                f"the {side} argument is {type(selection).__name__}, not a verified "
                "PredictionSelection; this module compares selections that something else "
                "has already verified"
            )
    fields = compare_fields(left, right)
    classification, reason = classify(fields)
    limitations = list(STANDING_LIMITATIONS)
    metrics = token_metrics(_tokens_of(left), _tokens_of(right), config)
    if left.identity == right.identity:
        limitations.append(
            "The two selections are the same prediction: every metric below is a "
            "self-comparison and describes nothing about agreement between predictions."
        )
    if 0 < metrics.shared_count < config.small_sample_shared:
        limitations.append(
            f"Only {metrics.shared_count} gene(s) are shared, so the rank correlation is "
            "dominated by sampling; at two shared genes it can only be +1 or -1 and carries "
            "no information."
        )
    if left.synthetic or right.synthetic:
        limitations.append(
            "SYNTHETIC FIXTURE: at least one side is a labelled test fixture with invented "
            "numbers. This comparison is an engineering demonstration and is not evidence "
            "about any gene."
        )
    return ComparisonResult(
        comparison_version=COMPARISON_VERSION,
        config=config,
        left=_describe(left),
        right=_describe(right),
        metrics=metrics,
        fields=fields,
        classification=classification,
        classification_reason=reason,
        magnitude=magnitude_requirements(left, right, fields),
        limitations=tuple(limitations),
    )

from collections import defaultdict

from data_scoring import (
    CAREER_RECOMMENDATIONS,
    DIMENSION_RULES,
    TYPE_CODES,
    TYPE_DESCRIPTIONS,
    TYPE_PAIRS_TO_CAREERS,
)


def calculate_scores(answers):
    scores = defaultdict(int)
    for dimension, rule in DIMENSION_RULES.items():
        for qid in rule["yes"]:
            if answers.get(qid) == "是":
                scores[dimension] += 1
        for qid in rule["no"]:
            if answers.get(qid) == "否":
                scores[dimension] += 1
    return dict(scores)


def rank_dimensions(scores):
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def build_type_code(ranked_dimensions):
    top_three = [name for name, _ in ranked_dimensions[:3]]
    code = "".join(TYPE_CODES[name] for name in top_three)
    return top_three, code


def get_careers(top_three, code):
    careers = []
    if code in TYPE_PAIRS_TO_CAREERS:
        careers.extend(TYPE_PAIRS_TO_CAREERS[code])
    for name in top_three:
        careers.extend(CAREER_RECOMMENDATIONS.get(TYPE_CODES[name], []))
    deduped = []
    for item in careers:
        if item not in deduped:
            deduped.append(item)
    return deduped[:12]


def describe_top_types(top_three):
    return [TYPE_DESCRIPTIONS[name] for name in top_three]

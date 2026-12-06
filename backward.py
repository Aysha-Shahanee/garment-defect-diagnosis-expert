"""Small, explicit goal-directed proof engine over CLIPS evidence-rule facts.

Proves whether rule-based *supporting evidence* is established, not whether a
physical defect cause is scientifically certain. CLIPS CFs remain independent.
"""
from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ProofRule:
    conclusion: str
    premises: Tuple[str, ...]
    label: str


def make_rules(evidence_rules, defect):
    """Transform CLIPS evidence-rule facts into backward-search rules.

    For each positive or negative CF condition:
      evidence:<cause>:<source>:<answer> <- observation:<qid>:<answer>
      supports:<cause> <- evidence:...    or opposes:<cause> <- evidence:...

    Also creates an intermediate observation predicate so the proof procedure
    actually traverses recursive rule dependencies rather than checking a table.
    """
    rules = []
    for r in evidence_rules:
        if r['defect'] != defect:
            continue
        qid, value, cause, source = r['question'], r['value'], r['cause'], r['source']
        weight = float(r['weight'])
        if weight == 0:
            continue
        obs = f'observation:{qid}:{value}'
        leaf = f'answer:{qid}:{value}'
        evidence = f'evidence:{cause}:{source}:{value}'
        parent = f'{"supports" if weight > 0 else "opposes"}:{cause}'
        rules.append(ProofRule(obs, (leaf,), f'Observation {qid} = {value}'))
        rules.append(ProofRule(evidence, (obs,), f'CLIPS evidence: {source}, CF weight {weight:+.2f}'))
        rules.append(ProofRule(parent, (evidence,), f'Candidate evidence for {cause}'))
    return rules


def prove(goal, rules, known_answers, path=()):
    """Backward chaining with AND premises, OR alternative rules, cycle guard.

    States: supported, contradicted, unresolved. 'Contradicted' here means
    the particular expected answer conflicts with a known answer; it does NOT
    establish that a candidate physical cause is false.
    """
    if goal in path:
        return {'goal': goal, 'status': 'unresolved', 'reason': 'Cyclic dependency', 'alternatives': []}

    if goal.startswith('answer:'):
        _, qid, expected = goal.split(':', 2)
        actual = known_answers.get(qid)
        status = ('unresolved' if actual is None or actual == 'unknown'
                  else 'supported' if actual == expected else 'contradicted')
        return {'goal': goal, 'status': status,
                'reason': f'Recorded answer: {actual if actual is not None else "not asked"}',
                'alternatives': []}

    candidates = [r for r in rules if r.conclusion == goal]
    if not candidates:
        return {'goal': goal, 'status': 'unresolved',
                'reason': 'No knowledge rule for this subgoal', 'alternatives': []}

    attempts = []
    for rule in candidates:
        children = [prove(p, rules, known_answers, path + (goal,)) for p in rule.premises]
        status = ('supported' if all(c['status'] == 'supported' for c in children)
                  else 'contradicted' if any(c['status'] == 'contradicted' for c in children)
                  else 'unresolved')
        attempts.append({'rule': rule.label, 'status': status, 'premises': children})

    status = ('supported' if any(a['status'] == 'supported' for a in attempts)
              else 'unresolved' if any(a['status'] == 'unresolved' for a in attempts)
              else 'contradicted')
    return {'goal': goal, 'status': status, 'alternatives': attempts}


def verify_hypothesis(defect, cause, evidence_rules, answers):
    rules = make_rules(evidence_rules, defect)
    known_answers = {a['id']: a['answer'] for a in answers}
    support = prove(f'supports:{cause}', rules, known_answers)
    opposition = prove(f'opposes:{cause}', rules, known_answers)
    # Negative supporting branches being contradicted is NOT evidence supporting the cause.
    # Compact interpretation for the simple UI. Only matched evidence is listed.
    # This is a proof of evidence-rule applicability, not proof of physical cause.
    observed = []
    missing = []
    for rule in evidence_rules:
        if rule['defect'] != defect or rule['cause'] != cause:
            continue
        expected = str(rule['value'])
        qid = str(rule['question'])
        actual = known_answers.get(qid, 'unknown')
        if actual == expected:
            observed.append({
                'question': qid, 'answer': actual,
                'source': rule['source'], 'weight': float(rule['weight']),
                'direction': 'support' if float(rule['weight']) > 0 else 'oppose',
            })
        elif actual == 'unknown' and qid not in missing:
            missing.append(qid)
    supporting = [item for item in observed if item['direction'] == 'support']
    opposing = [item for item in observed if item['direction'] == 'oppose']
    if supporting and opposing:
        assessment = 'mixed evidence'
    elif supporting:
        assessment = 'supporting evidence found'
    elif opposing:
        assessment = 'opposing evidence found'
    else:
        assessment = 'unresolved'
    return {'cause': cause, 'defect': defect, 'support': support,
            'opposition': opposition, 'method': 'recursive backward rule search',
            'summary': {'assessment': assessment, 'supporting': supporting,
                        'opposing': opposing, 'missing': missing,
                        'caution': 'Evidence-rule proof does not establish physical causation.'}}

"""CLIPSpy bridge: CLIPS remains responsible for diagnosis and evidence weights."""
from pathlib import Path
import clips

RULE_FILE = Path(__file__).resolve().parent / 'knowledge_base' / 'garment_expert.clp'
DEFECTS = {
    'skipped-stitches': 'Skipped Stitches',
    'seam-puckering': 'Seam Puckering',
    'thread-breakage': 'Thread Breakage',
    'shade-variation': 'Shade Variation',
    'fabric-holes': 'Fabric Holes',
    'barre-effect': 'Barré Effect',
}


# Literature documents WHY these causes are plausible; none defines numerical MYCIN CFs.
# Consult the publications, document the rubric, and describe these as provisional scores.
LITERATURE = {
    'S1': {'name': 'Coats: Solving Your Sewing Problems',
           'url': 'https://www.coats.com/en/info-hub/Solving-Your-Sewing-Problems/'},
    'S2': {'name': 'Coats: Eliminating Seam Puckering',
           'url': 'https://www.coats.com/en-us/info-hub/eliminating-seam-puckering/'},
    'S3': {'name': 'SCHMETZ: Needle Troubleshooting Guide',
           'url': 'https://www.schmetzneedles.com/pages/sewing-machine-needle-troubleshooting-guide'},
    'S4': {'name': 'AATCC EP9: Visual Assessment of Color Difference of Textiles',
           'url': 'https://members.aatcc.org/store/ep9/466/'},
    'S5': {'name': 'INFLIBNET: Knitted Fabric Defects',
           'url': 'https://ebooks.inflibnet.ac.in/hsp08/chapter/knitted-fabric-defects/'},
    'S6': {'name': 'Resil Textiles: Barre in Fabrics',
           'url': 'https://resiltextiles.com/wp-content/uploads/simple-file-list/Technical-Tuesday/2019/TT-Barre-in-fabrics.pdf'},
    'S7': {'name': 'SCHMETZ: Needle ABC',
           'url': 'https://www.schmetz.com/mm/media/web/7_tochtergesellschaften/bilder_18/schmetz/pdfs_4/nadel_abc/nadel_abc_2024/Schmetz_Nadel_ABC_EN.pdf'},
}

DEFECT_SOURCES = {
    'skipped-stitches': ('S1', 'S3', 'S7'),
    'seam-puckering': ('S1', 'S2'),
    'thread-breakage': ('S1', 'S3'),
    'shade-variation': ('S4',),
    'fabric-holes': ('S1', 'S3', 'S5'),
    'barre-effect': ('S5', 'S6'),
}
CF_METHOD = {
    'name': 'MYCIN-style certainty-factor combination',
    'interpretation': 'Signed heuristic evidence support; not calibrated probabilities.',
    'weight_basis': 'Project-defined literature-informed rubric, not values quoted from sources.',
    'rubric': {'weak': 0.15, 'limited': 0.35, 'moderate': 0.55,
               'strong': 0.70, 'direct_inspection': 0.85},
    'validation_status': 'Provisional. No independent domain-expert or case-set validation.',
}

class Consultation:
    def __init__(self, defect):
        if defect not in DEFECTS:
            raise ValueError('Unsupported defect')
        self.defect = defect
        self.env = clips.Environment()
        self.env.load(str(RULE_FILE))
        self.env.reset()
        self.history = []
        self.env.assert_string(f'(case (defect {defect}))')
        self.advance()

    def _facts(self, template):
        return [f for f in self.env.facts() if f.template.name == template]

    def advance(self):
        # CLIPS rule 'question-request' blocks further question selection until answered.
        self.env.run()

    @property
    def question(self):
        requests = self._facts('question-request')
        if not requests:
            return None
        fact = requests[0]
        return {'id': str(fact['id']), 'prompt': str(fact['prompt'])}

    def answer(self, value):
        if value not in {'yes', 'no', 'unknown'}:
            raise ValueError('Answer must be yes, no, or unknown')
        requests = self._facts('question-request')
        if len(requests) != 1:
            raise RuntimeError('No unique outstanding question')
        fact = requests[0]
        qid = str(fact['id'])
        prompt = str(fact['prompt'])
        self.env.assert_string(f'(answer (id {qid}) (value {value}))')
        fact.retract()
        self.history.append({'question': prompt, 'id': qid, 'answer': value})
        self.advance()

    @property
    def finished(self):
        return bool(self._facts('report-printed'))

    def results(self):
        beliefs = [
            {'cause': str(f['cause']), 'cf': float(f['cf']), 'action': str(f['action'])}
            for f in self._facts('belief') if str(f['defect']) == self.defect
        ]
        beliefs.sort(key=lambda x: x['cf'], reverse=True)
        evidence = [
            {'cause': str(f['cause']), 'source': str(f['source']),
             'weight': float(f['weight']), 'before': float(f['old-cf']),
             'after': float(f['new-cf'])}
            for f in self._facts('evidence-applied')
        ]
        missing = [str(f['question']) for f in self._facts('investigation')]
        leaders = [str(f['cause']) for f in self._facts('top-hypothesis')]
        return {'beliefs': beliefs, 'evidence': evidence, 'missing': missing, 'leaders': leaders,
                'answers': list(self.history),
                 'methodology': dict(CF_METHOD),
                 'literature': [dict(id=ref, **LITERATURE[ref]) for ref in DEFECT_SOURCES[self.defect]]}

    def backward_verify(self, cause):
        """Verify hypothesis using recursive, goal-driven rule evaluation."""
        from backward import verify_hypothesis
        eligible = {str(f['cause']) for f in self._facts('hypothesis')
                    if str(f['defect']) == self.defect}
        if cause not in eligible:
            raise ValueError('Hypothesis is not available for this defect')
        records = [
            {'defect': str(f['defect']), 'question': str(f['question']),
             'value': str(f['value']), 'cause': str(f['cause']),
             'source': str(f['source']), 'weight': float(f['weight'])}
            for f in self._facts('evidence-rule')
        ]
        return verify_hypothesis(self.defect, cause, records, self.history)

    def knowledge_audit(self):
        """Return evidence rules and references for the current defect. No diagnosis changes."""
        rules = [
            {'question': str(f['question']), 'answer': str(f['value']),
             'cause': str(f['cause']), 'source': str(f['source']),
             'weight': float(f['weight'])}
            for f in self._facts('evidence-rule')
            if str(f['defect']) == self.defect
        ]
        return {
            'defect': self.defect, 'rules': rules, 'methodology': dict(CF_METHOD),
            'literature': [dict(id=ref, **LITERATURE[ref]) for ref in DEFECT_SOURCES[self.defect]],
        }

"""Bound model phrasing while preserving every supplied evidence identifier."""
import hashlib
import json

VERSION = 'copilot-compact-prose-v1'
MAX_PROMPT_BYTES = 2048
MAX_REPLY_TOKENS = 192


def _record_superseded(record):
    if 'is_superseded' in record:
        return bool(record['is_superseded'])
    return record.get('status') == 'superseded'


def build_reply_prompt(*, message, ranked, delta, evidence, report_mode=False, decision=None):
    """Full ranking/evidence/state remain in the response; only phrasing is compact."""
    instructions = (
        'Write at most two short sentences and 50 words using only DATA. '
        'Cite exact record IDs before sentence-ending punctuation. '
        'Describe historical evidence and shown ranking changes only. '
        'Do not invent facts, fault causes, procedures, recommendations or questions. '
        'Superseded records are history only, never an action basis. '
        'Do not conflate aircraft; identify them only by supplied asset IDs. '
        'Narratives are explicitly excerpts; say when requested detail is absent. '
    )
    if report_mode:
        instructions += 'Use headings Records state and Interpretation. '
    available_ids = [str(record['record_id']) for record in evidence]
    if len(available_ids) != len(set(available_ids)):
        raise ValueError('Duplicate model evidence identifiers.')
    by_id = {str(r['record_id']): r for r in evidence}
    selected = []
    if not report_mode:
        for hypothesis in ranked[:3]:
            for rid in hypothesis.get('evidence_record_ids', []):
                if rid in by_id and rid not in selected and not _record_superseded(by_id[rid]):
                    selected.append(rid)
                    break
    candidates = evidence if report_mode else sorted(evidence, key=_record_superseded)
    for record in candidates:
        if len(selected) == 3:
            break
        if str(record['record_id']) not in selected:
            selected.append(str(record['record_id']))
    supplied = [by_id[rid] for rid in selected]
    ids = selected
    columns = ['record_id', 'asset_id', 'date', 'part', 'status', 'historical_only', 'narrative_excerpt']
    rows = [[str(r['record_id']), str(r.get('asset_id') or r.get('asset_key') or ''), str(r.get('occurred_at') or '')[:10],
             str(r.get('part_name') or ''), str(r.get('status') or ''),
             _record_superseded(r), '']
            for r in supplied]
    payload = {'request_excerpt': str(message)[:240],
               'ranked_parts': [str(item['part_name']) for item in ranked[:3]],
               'ranking_changes': {key: [str(item.get('part_name', '')) for item in delta.get(key, [])[:2]]
                                   for key in ['moved_up', 'moved_down', 'new', 'dropped']},
               'evidence_columns': columns, 'evidence': rows}
    if decision is not None:
        payload['server_decision'] = {key: decision[key] for key in ['decision', 'decision_reason']}
        instructions += 'The server decision is authoritative; do not change it. '
    def render(limit):
        for i, (row, source) in enumerate(zip(rows, supplied)):
            row[-1] = str(source.get('text') or '')[:min(700, limit * (3 if i < 3 else 1))]
        return instructions + '\nDATA: ' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    if len(render(0).encode('utf-8')) > MAX_PROMPT_BYTES:
        raise ValueError('Evidence metadata exceeds the prose input budget; no identifiers were truncated.')
    low, high = 0, 700
    while low < high:
        mid = (low + high + 1) // 2
        if len(render(mid).encode('utf-8')) <= MAX_PROMPT_BYTES:
            low = mid
        else:
            high = mid - 1
    prompt = render(low)
    metadata = {'version': VERSION, 'prompt_sha256': hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                'prompt_utf8_bytes': len(prompt.encode('utf-8')), 'max_output_tokens': MAX_REPLY_TOKENS,
                'evidence_record_ids': ids,
                'available_evidence_record_ids': available_ids,
                'excerpted_record_ids': [rid for rid, row, source in zip(ids, rows, supplied)
                                         if row[-1] != str(source.get('text') or '')],
                'accepted_as_reply': False,
                'scope': 'Up to three prioritized report excerpts for phrasing; complete ranking, decisions and saved evidence remain unchanged.'}
    return prompt, metadata


RICH_VERSION = 'copilot-graph-dossier-v1'
MAX_RICH_PROMPT_BYTES = 12000
MAX_RICH_REPLY_TOKENS = 4096


def build_rich_reply_prompt(
    *, message, ranked, delta, evidence, case_state=None, report_mode=False, decision=None
):
    """Build a rich Knowledge-Graph diagnostic dossier for fast cloud LLMs (e.g. Gemini)."""
    instructions = (
        'You are Halite, a senior aircraft maintenance diagnostic engineer connected directly to '
        'your fleet Knowledge Graph of historical FAA Service Difficulty Reports (including superseded correction chains). '
        'Using the supplied DATA, respond conversationally and directly to technician_message so the technician '
        'gets an immediately actionable, evidence-backed answer:\n'
        '- **Direct Answer & Graph Evidence:** Address the technician\'s exact question first (for example, if they ask '
        'for a final verdict, summary, or specific component check, give a clear verdict grounded in case_state and '
        'the top ranked component(s) from this aircraft and sibling fleet records). Cite exact record_ids from DATA '
        'directly before sentence-ending punctuation (e.g. "...corroded intercostal flange in SWIA2025010100001.").\n'
        '- **Superseded / False-Lead Alerts:** If any record in DATA has historical_only=true or status="superseded", '
        'explicitly warn the technician what earlier diagnosis was superseded so they do not repeat a wrong repair. '
        'Never recommend a superseded record as an action basis.\n'
        '- **Recommended Inspection Steps:** Provide 2 to 4 concrete, prioritized physical checks grounded in the '
        'historical narratives using dash bullets ("- ") — NEVER use numbered lists ("1.", "2.", "3.") and NEVER put '
        'standalone section headers on their own line without text after them. Do not repeat checks already in '
        'case_state.checks_done or parts in case_state.ruled_out.\n'
        '- **Next Question:** End with at most ONE sharp follow-up question that best narrows remaining candidates '
        '(omit if the user asked for a final verdict/summary or if server_decision is already answer or abstain).\n'
        'Strict Rules: Copy record_ids character-for-character from DATA — never invent or mistype an ID. '
        'Distinguish this aircraft from sibling fleet aircraft by asset_id. '
        'Keep it concise (~140-260 words), natural, and note that approved maintenance documentation (SRM/AMM) remains authoritative.'
    )
    if report_mode:
        instructions += '\nBecause the user asked for specific report details, include inline bold labels **Records state:** and **Interpretation:**.'

    available_ids = [str(record['record_id']) for record in evidence if record.get('record_id')]
    if len(available_ids) != len(set(available_ids)):
        raise ValueError('Duplicate model evidence identifiers.')
    by_id = {str(r['record_id']): r for r in evidence if r.get('record_id')}

    selected = []
    if not report_mode:
        for hypothesis in ranked[:5]:
            for rid in hypothesis.get('evidence_record_ids', [])[:2]:
                if rid in by_id and rid not in selected and not _record_superseded(by_id[rid]):
                    selected.append(rid)
                    if len(selected) >= 6:
                        break
            if len(selected) >= 6:
                break
    # Always include up to 2 superseded records if present so the model can warn about false leads.
    superseded_recs = [r for r in evidence if _record_superseded(r)]
    for record in superseded_recs[:2]:
        rid = str(record['record_id'])
        if rid not in selected:
            selected.append(rid)
    for record in evidence:
        if len(selected) >= 8:
            break
        rid = str(record['record_id'])
        if rid not in selected:
            selected.append(rid)

    supplied = [by_id[rid] for rid in selected]
    evidence_rows = [
        {
            'record_id': str(r['record_id']),
            'asset_id': str(r.get('asset_id') or r.get('asset_key') or ''),
            'date': str(r.get('occurred_at') or '')[:10],
            'part': str(r.get('part_name') or ''),
            'status': str(r.get('status') or ''),
            'historical_only': _record_superseded(r),
            'narrative': str(r.get('text') or '')[:500],
        }
        for r in supplied
    ]
    ranked_summary = [
        {
            'part': str(item.get('part_name') or ''),
            'score': round(float(item.get('score') or 0.0), 3),
            'evidence_count': int(item.get('evidence_count') or 0),
            'sources': list(item.get('sources') or []),
            'record_ids': list(item.get('evidence_record_ids') or [])[:4],
        }
        for item in ranked[:5]
    ]
    payload = {
        'technician_message': str(message)[:600],
        'case_state': case_state or {},
        'ranked_candidates': ranked_summary,
        'ranking_changes': {
            key: [str(item.get('part_name', '')) for item in delta.get(key, [])[:3]]
            for key in ['moved_up', 'moved_down', 'new', 'dropped']
        },
        'evidence': evidence_rows,
    }
    if decision is not None:
        payload['server_decision'] = {key: decision[key] for key in ['decision', 'decision_reason']}
        instructions += '\nThe server_decision is authoritative; align your response with it.'

    prompt = instructions + '\n\nDATA:\n' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    if len(prompt.encode('utf-8')) > MAX_RICH_PROMPT_BYTES:
        for row in evidence_rows:
            row['narrative'] = row['narrative'][:220]
        prompt = instructions + '\n\nDATA:\n' + json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False)

    metadata = {
        'version': RICH_VERSION,
        'prompt_sha256': hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
        'prompt_utf8_bytes': len(prompt.encode('utf-8')),
        'max_output_tokens': MAX_RICH_REPLY_TOKENS,
        'evidence_record_ids': selected,
        'available_evidence_record_ids': available_ids,
        'excerpted_record_ids': [
            rid for rid, row, source in zip(selected, evidence_rows, supplied)
            if row['narrative'] != str(source.get('text') or '')
        ],
        'accepted_as_reply': False,
        'scope': 'Knowledge-graph diagnostic dossier (up to 8 prioritized active & superseded records) for interactive copilot reasoning.',
    }
    return prompt, metadata

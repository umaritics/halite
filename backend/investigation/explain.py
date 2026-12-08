"""Deterministic explanations for model outages and instant mode, grounded only in shown records."""

_SIGNAL_LABELS = {
    'asset_history': "this aircraft's history",
    'fleet_match': 'fleet matches',
    'same_model': 'same aircraft model reports',
    'fleet': 'fleet reports',
    'bm25': 'lexical BM25',
    'assoc': 'symptom-to-part graph association',
    'hybrid_v2': 'hybrid retrieval v2',
    'graph': 'graph scope',
}


def _clean_excerpt(text: str, limit: int = 140) -> str:
    collapsed = ' '.join(str(text or '').split()).replace('. ', '; ')
    if len(collapsed) > limit:
        collapsed = collapsed[: limit - 3].rstrip() + '...'
    return collapsed.rstrip('.!?')


def templated_explanation(ranked: list[dict], evidence: list[dict]) -> str:
    by_id = {str(r['record_id']): r for r in evidence if r.get('record_id')}
    active_ids = {rid for rid, r in by_id.items() if not r.get('is_superseded')}
    current = [r for r in ranked if active_ids.intersection(r.get('evidence_record_ids', []))]
    lines = []
    if current:
        top = current[0]
        ids = [rid for rid in top.get('evidence_record_ids', []) if rid in active_ids]
        lines.append(f"Most supported check: {top['part_name']} ({len(ids)} records: {', '.join(ids)}).")
        signals = [_SIGNAL_LABELS[s] for s in top.get('sources', []) if s in _SIGNAL_LABELS]
        if signals:
            lines.append('Ranking signals: ' + ' and '.join(signals[:2]) + '.')
        if len(current) > 1:
            others = []
            for item in current[1:3]:
                o_ids = [rid for rid in item.get('evidence_record_ids', []) if rid in active_ids]
                if o_ids:
                    others.append(f"{item['part_name']} ({len(o_ids)} active: {o_ids[0]})")
            if others:
                lines.append('Additional candidates to verify: ' + '; '.join(others) + '.')
        excerpt_lines = []
        seen_excerpt_ids = set()
        for item in current[:3]:
            for rid in item.get('evidence_record_ids', []):
                if rid in active_ids and rid not in seen_excerpt_ids:
                    snippet = _clean_excerpt(by_id[rid].get('text', ''))
                    if snippet:
                        excerpt_lines.append(f'Prior report note: "{snippet}".')
                        seen_excerpt_ids.add(rid)
                    break
            if len(excerpt_lines) >= 2:
                break
        lines.extend(excerpt_lines)
        lines.append('This ranking is provisional; it does not establish a fault cause.')
    else:
        ids = ', '.join(r['record_id'] for r in evidence) or 'none'
        lines.append(f'The history is too thin to rank a cause. Records found: {ids}.')
    for record in evidence:
        if record.get('is_superseded'):
            lines.append(f"Record {record['record_id']} was superseded; it is shown as history only.")
    lines.append('Language model unavailable: this text was generated from the ranking, not written by a model.')
    return '\n'.join(lines)

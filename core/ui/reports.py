"""Deterministic execution and performance layouts; no host or storage access."""


def clean(value, limit=160):
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in str(value)).split())[:limit]


def report(title, lines):
    return '\n'.join([title, *lines])


def usage_rows(samples):
    """Samples are (total input, output, cache, reasoning, total).

    Percentages use total tokens; incomplete subsets are marked as observed shares.
    Uncached input is derived per call, never from independent aggregates.
    """
    def bucket(values):
        return sum(v for v in values if v is not None) if any(v is not None for v in values) else None

    totals = [s[4] for s in samples]
    total = bucket(totals)
    categories = (
        ('Total input', [s[0] for s in samples]),
        ('Cached input', [s[2] for s in samples]),
        ('Uncached input', [i-c if i is not None and c is not None and c <= i else None
                            for i, _, c, _, _ in samples]),
        ('Output', [s[1] for s in samples]),
    )

    def category(label, values):
        value = bucket(values)
        if value is None:
            return label + ': not reported'
        aligned = all((a is None) == (b is None) for a, b in zip(values, totals))
        partial = all(t is not None for t in totals) and not aligned
        share = (f' ({"observed " if partial else ""}{value / total:.1%})'
                 if total and value <= total and (aligned or partial) else '')
        return f'{label}: {value:,}{share}'

    count = len(samples)
    measured = sum(t is not None for t in totals)
    rows = [f'Total: {total:,} tokens (100%)' if total else
            'Total: 0 tokens' if total == 0 else 'Total: not reported',
            ' | '.join(category(*entry) for entry in categories)]
    if not count:
        rows.append('Usage coverage: no model calls were reported.')
    elif measured != count or any(any(v is None for v in values) for _, values in categories):
        rows.append(f'Usage coverage: {measured}/{count} calls measured for totals; some token categories may be incomplete.')
    return rows


def execution(title, samples, participants, seconds, duration_label='Duration', notes=(), footer=None):
    duration = f'{seconds:.2f}s' if seconds is not None else 'not reported'
    rows = [f'Model calls: {len(samples)} observed | {duration_label}: {duration}', *usage_rows(samples)]
    for participant in participants:
        name, routes, feedback = participant[:3]
        observed = ', '.join(f'{clean(model or "not reported")} (effort {clean(effort or "not reported")})'
                             for model, effort in sorted(set(routes), key=lambda r: (r[0] or '', r[1] or '')))
        metrics = ''
        if len(participant) > 3:
            agent_samples, agent_seconds = participant[3:5]
            agent_duration = f'{agent_seconds:.2f}s' if agent_seconds is not None else 'not reported'
            # Keep coverage explicit without repeating the aggregate coverage heading.
            agent_rows = [r.replace('Usage coverage: ', '') for r in usage_rows(agent_samples)]
            metrics = f' | Model calls: {len(agent_samples)} observed | Duration: {agent_duration} | ' + ' | '.join(agent_rows)
        rows.append(f'{clean(name)}: {observed or "model and effort not reported"}' + metrics + (f' | {feedback}' if feedback else ''))
    return report(title, [*rows, *notes, *([footer] if footer else [])])


def satisfaction(votes, eligible):
    rated = sum(votes.values())
    positive = votes.get(1, 0) + votes.get(2, 0)
    score = f'{positive / rated:.1%}' if rated else 'not rated'
    return f'Satisfaction: {score} | Feedback: {rated}/{eligible}'

"""Adapt raw OpenAI and Hermes canonical token receipts without adding subsets."""


def field(usage, name):
    return usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)


def number(usage, *names):
    for name in names:
        value = field(usage, name)
        if type(value) is int and value >= 0:
            return value
    return None


def breakdown(usage):
    canonical = field(usage, 'request_count') is not None and field(usage, 'cache_write_tokens') is not None
    i = number(usage, 'prompt_tokens', 'input_tokens')
    o = number(usage, 'output_tokens', 'completion_tokens')
    c = number(usage, 'cached_tokens', 'cached_input_tokens', 'cache_read_input_tokens', 'cache_read_tokens')
    r = number(usage, 'reasoning_tokens')
    for name in ('input_tokens_details', 'prompt_tokens_details'):
        if c is None:
            c = number(field(usage, name), 'cached_tokens')
    for name in ('output_tokens_details', 'completion_tokens_details'):
        if r is None:
            r = number(field(usage, name), 'reasoning_tokens')
    # Hermes canonical detail buckets default to zero even when absent upstream.
    if canonical:
        c, r = c or None, r or None
    t = number(usage, 'total_tokens')
    return i, o, c, r, t if t is not None else i + o if i is not None and o is not None else None


def uncached(i, c):
    return i - c if i is not None and c is not None and c <= i else None

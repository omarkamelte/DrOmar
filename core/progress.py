"""Small, argument-free activity labels for plugin-owned status messages."""

MODES = {'normal', 'detailed', 'debug'}
_PHASES = {
    'read_file': 'Inspecting source material', 'search_files': 'Inspecting source material',
    'web_search': 'Reading public sources', 'web_extract': 'Reading public sources',
    'write_file': 'Applying changes', 'patch': 'Applying changes',
    'terminal': 'Running a local operation',
}


def activity(tool, _args, mode):
    phase = _PHASES.get(tool)
    if not phase or (tool == 'terminal' and mode == 'normal'):
        return None
    message = f'{phase} — DrOmar'
    return message if mode == 'normal' else f'{message} ({tool})'


def publish(ctx, mission, message):
    if not message or message in mission.progress_seen:
        return
    mission.progress_seen.add(message)
    try:
        previous = mission.progress_handle
        text = f'Mission #{mission.ledger_id} · {message}' if mission.ledger_id else message
        if previous is not None:
            edit = getattr(previous, 'edit', None)
            if edit and (edit(text) or {}).get('ok'):
                return
        receipt = ctx.post_message(text)
        if getattr(receipt, 'ok', False) or getattr(receipt, 'pending', False):
            mission.progress_handle = receipt
    except (AttributeError, RuntimeError, TypeError):
        # Older hosts need no model-visible or stdout fallback.
        return

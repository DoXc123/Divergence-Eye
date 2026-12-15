from .money import stamp

def record(store, action: str, number: str, now, **extra) -> dict:
    entry = {'action': action, 'number': number, 'at': stamp(now), **extra}
    store.audit.append(entry)
    return entry

def history(store, number: str) -> list:
    raise NotImplementedError

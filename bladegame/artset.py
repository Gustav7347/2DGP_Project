"""Choose between the legacy character art and the unified v14 set without touching the originals."""
import copy,json
from pathlib import Path


def overlay(data, kind, json_name, art_set, root):
    """Return `data` with animations from root/<kind>/v14/<json_name> layered on top when art_set is 'v14'.
    v14 JSON stores image paths relative to root/<kind> (e.g. 'v14/attack-v14.png')."""
    path=Path(root)/kind/'v14'/json_name
    if art_set!='v14' or not path.exists():
        return data
    extra=json.loads(path.read_text('utf-8'))
    merged=copy.deepcopy(data)
    if 'animations' in merged:
        merged['animations'].update(extra.get('animations',extra))
    else:
        merged.update(extra)
    return merged

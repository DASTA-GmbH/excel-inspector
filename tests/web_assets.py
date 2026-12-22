"""Rebuild local browser fixtures. No remote resources required."""
import base64,json
from pathlib import Path
base=Path(__file__).resolve().parents[1]
samples={k:base64.b64encode((base/'examples'/f'{k}.xlsx').read_bytes()).decode() for k in ('example','values')}
(base/'web/samples.js').write_text('window.DastaWorkbookSamples=Object.freeze('+json.dumps(samples)+');\n')

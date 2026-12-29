"""Voices for the lines of a page: who speaks how, and the service that makes the sound. The takes are kept in voices/, so a line is made once.

  AI33_API_KEY       the key of the service (ai33.pro), in the environment or in the file that PEGBAR_KEYS names. It is sent there and nowhere else.
  a recording of your own: put voices/NAME.mp3 and voices/NAME.json (its words and their times) in place of a take; the names are in the message."""
import hashlib, json, os, re, time, urllib.error, urllib.request, uuid
API = 'https://api.ai33.pro'; TAKES = 3
SAY = dict(calm='', content='[warmly]', happy='[happily]', delighted='[excited]', surprised='[surprised]', suspicious='[suspicious]', worried='[worried]', sad='[softly]', cross='[angry]', tired='[tired]', asleep='[sleepily]', laughing='[laughing]')
def words(text): return re.sub(r'\s+', ' ', re.sub(r'\[.*?\]', ' ', text)).strip()
def script(text, feel): return text if text.lstrip().startswith('[') else f'{SAY.get(feel, "")} {text}'.strip()
def name(who, V, text, feel, take=1): return f'voices/{who}_' + hashlib.md5(f'{V.id}|{V.speed}|{script(text, feel)}'.encode()).hexdigest()[:8] + f'_{take}'
def kept(who, V, text, feel, take):
    """The take a page asks for, or the first good one there is."""
    N = [name(who, V, text, feel, n) for n in ([take] if take else range(1, TAKES + 1))]; return next((n for n in N if os.path.exists(n + '.mp3')), N[0])
def key():
    k = os.environ.get('AI33_API_KEY'); fn = os.environ.get('PEGBAR_KEYS')
    if not k and fn and os.path.exists(os.path.expanduser(fn)): k = next((m[1].strip().strip('"\'') for l in open(os.path.expanduser(fn)) if (m := re.match(r'\s*(?:export )?AI33_API_KEY\s*=\s*(.+)', l))), None)
    if not k: raise SystemExit('No key for the voices. Set AI33_API_KEY, or PEGBAR_KEYS to the file it stands in.')
    return k
def call(k, path, form=None):
    h = {'xi-api-key': k, 'User-Agent': 'python-client', 'Accept': 'application/json'}; d = None
    if form: b = uuid.uuid4().hex; d = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{q}"\r\n\r\n{v}\r\n'.encode() for q, v in form.items()) + f'--{b}--\r\n'.encode(); h['Content-Type'] = 'multipart/form-data; boundary=' + b
    for left in range(12, -1, -1):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, d, h), timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if left and (e.code in (429, 503) or e.code >= 500 and not form): time.sleep(8); continue          # its queue is full, or it is busy: wait. Asking after a take again costs nothing
            raise RuntimeError(f'the voice service says {e.code}: ' + e.read().decode('utf8', 'replace')[:200].replace(k, '***'))
        except OSError:
            if form or not left: raise
            time.sleep(8)
def make(V, text, feel, out, k):
    """One take. Returns None, or what is wrong with it."""
    t = call(k, '/v3/text-to-speech', dict(text=script(text, feel), voice_id=V.id, speed=V.speed, with_transcript='true'))['task_id']; t0 = time.time()
    while (r := call(k, f'/v1/task/{t}')).get('status') not in ('done', 'error'):
        if time.time() - t0 > 180: return 'the voice service did not answer in three minutes'
        time.sleep(3)
    m = r.get('metadata') or {}
    if r['status'] == 'error' or not m.get('audio_url') or not m.get('json_url'): return r.get('error_message') or 'the voice service gave no sound'
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read(); a, j = get(m['audio_url']), get(m['json_url']); q = json.loads(j); q = q if isinstance(q, dict) else q[0]
    norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower()).split(); said, meant = norm(q['text']), norm(words(text))
    if said != meant: return f'it says "{q["text"]}"'
    os.makedirs('voices', exist_ok=True); open(out + '.mp3', 'wb').write(a); open(out + '.json', 'wb').write(j)

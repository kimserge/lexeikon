"""Turn Lane's 'He hid it, concealed it' into 'to hide, conceal' (max 3 meanings)."""
import re, json, os, collections
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
IRR = dict(x.split(':') for x in '''was:be were:be became:become went:go wrote:write knew:know began:begin fought:fight hid:hide sought:seek
spat:spit ate:eat saw:see said:say made:make took:take gave:give came:come ran:run sat:sit lay:lie stood:stand held:hold kept:keep
brought:bring bought:buy thought:think taught:teach caught:catch fell:fall felt:feel fled:flee led:lead left:leave lost:lose met:meet
paid:pay sent:send spent:spend spoke:speak stole:steal struck:strike swore:swear threw:throw told:tell understood:understand woke:wake
wore:wear wove:weave won:win wound:wind bore:bear beat:beat bit:bite blew:blow broke:break built:build burnt:burn chose:choose
clung:cling crept:creep dealt:deal dug:dig did:do drew:draw drank:drink drove:drive dwelt:dwell fed:feed flew:fly forbade:forbid
forgot:forget forsook:forsake froze:freeze got:get grew:grow hung:hang heard:hear hurt:hurt knelt:kneel laid:lay leapt:leap lent:lend
let:let lit:light meant:mean put:put quit:quit rode:ride rang:ring rose:rise sang:sing sank:sink shook:shake shone:shine shot:shoot
shut:shut slept:sleep slew:slay slid:slide slung:sling smote:smite sowed:sow sped:speed spun:spin split:split spread:spread sprang:spring
stung:sting stank:stink strove:strive swam:swim swept:sweep swung:swing tore:tear trod:tread cast:cast cut:cut set:set shed:shed
thrust:thrust upset:upset withdrew:withdraw overcame:overcome undertook:undertake bound:bind ground:grind found:find had:have
learnt:learn dreamt:dream bent:bend wept:weep fought:fight sold:sell stuck:stick slit:slit spoilt:spoil girt:gird abode:abide'''.split())
NOTPAST = set('need seed speed bleed breed feed bed red bred shed hundred sacred naked wicked rugged ragged crooked aged learned beloved blessed cursed winged legged footed headed horned'.split())
_vocab = None
def vocab():
    global _vocab
    if _vocab is None:
        c = collections.Counter()
        for e in json.load(open(f'{D}/lane.json', encoding='utf8'))['entries']:
            c.update(re.findall(r'\b[a-z]{2,}\b', e[1]))
        _vocab = c
    return _vocab
def base(w):
    lw = w.lower()
    if lw in IRR: return IRR[lw]
    if lw in NOTPAST or not lw.endswith('ed') or len(lw) < 4: return None
    V = vocab(); st = lw[:-2]; c = []
    if lw.endswith('ied'): c.append(lw[:-3] + 'y')
    c += [lw[:-1], st]
    if len(st) > 2 and st[-1] == st[-2] and st[-1] not in 'lsfz': c.append(st[:-1])
    c = [x for x in c if V.get(x, 0) >= 1]
    if not c: return lw[:-1] if re.search(r'(?:[^aeiou][aeiou][zvcgsr]|[aeiou]{2}[zvcgsrdl]|[^aeiouz]z|ng|rg|rs|ns|ps|ls|rv|lv|dg)$', st) else st
    if lw[:-1] in c and V[lw[:-1]] >= V.get(st, 0) / 4: return lw[:-1]
    return max(c, key=lambda x: V[x])
PRON = {'it', 'him', 'her', 'them', 'me', 'us', 'he', 'she', 'they', 'it him', 'him it'}
SUBJ = re.compile(r'^(?:(?:He|She|It|They|he|she|it|they)(?:,? (?:or )?(?:he|she|it|they))*,?\s+)')
AR = re.compile(r'[؀-ۿ]')
def item(x):
    x = SUBJ.sub('', x.strip(' ,.…')).strip()
    x = re.sub(r'\s+(?:it|him|her|them)(?:,?\s*(?:it|him|her|them))*$', '', x)
    x = re.sub(r'\bhimself\b|\bherself\b|\bitself\b', 'oneself', x)
    x = re.sub(r'\bhis\b(?=\s)', "one's", x)
    return x.strip(' ,')
def vb(p):
    """Convert every past-tense verb that starts the item or follows 'or'/'and'."""
    w = p.split(); out = []
    for k, x in enumerate(w):
        b = base(x) if (k == 0 or w[k-1] in ('or', 'and')) else None
        out.append(b or x)
    return ' '.join(out), base(w[0]) if w else None
def sense(sg):
    """One Lane sense -> list of infinitive items."""
    raw = [item(p) for p in sg.split(', ')]
    raw = [p for p in raw if p and p.lower() not in PRON and not p.endswith('…') and 'hath' not in p and 'thou' not in p]
    out, cop, seenverb = [], None, False
    for p in raw:
        q, b = vb(p)
        if b in ('be', 'become') and len(p.split()) == 1:
            cop = 'become' if b == 'become' or cop == 'become' else 'be'; continue
        if b:
            seenverb = True
            q = re.split(r'\s+(?:what|that|which|who|such|when|so)\b', q)[0]
            q = ' '.join(q.split()[:4])
            for _ in range(3): q = re.sub(r'\s+(?:a|an|the|of|to|in|by|with|from|for|upon|on|at|into|against|what|that|he|his|one\'s|or|and|it|him)$', '', q)
            if len(q.split()) <= 4: out.append(q)
        elif cop and not seenverb:
            p = ' '.join(re.split(r'\s+(?:what|that|which|who|such|when|so)\b', p)[0].split()[:3])
            if p and 'termed' not in p: out.append((cop + ' ' + p) if not out else p)
        # other non-verb items are objects or qualifiers: skip
    if not out and cop: out = [cop]
    return out
def convert(g):
    pre = ''
    m = re.match(r'^((?:\S*[\u0600-\u06FF]\S*\s+)+)(.*)$', g)
    if m: pre, g = m.group(1), m.group(2)
    g = g.rstrip('…').strip()
    verbal = bool(SUBJ.match(g))
    if not verbal:
        w0 = g.split()[0] if g.split() else ''
        verbal = base(w0) is not None and not w0[:1].isupper()
    if not verbal:
        out = []
        for p in [p for s_ in g.split('; ') for p in s_.split(', ')]:
            p = p.strip(' ,')
            if p and p not in out and not p.endswith('…'): out.append(p)
        return (pre + ', '.join(out[:3])).strip()
    S = [[x for x in sense(sg) if not re.search(r'\bsuch\b|termed|\b(?:is|was|be)$', x)] for sg in g.split('; ')]
    out = []
    for k in range(4):
        for L_ in S:
            if k < len(L_) and L_[k] not in out and len(out) < 3: out.append(L_[k])
    if not out: return (pre + g).strip()
    return (pre + 'to ' + ', '.join(out[:3])).strip()

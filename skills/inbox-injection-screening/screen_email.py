#!/usr/bin/env python3
"""Deterministic prompt-injection pre-screen for one inbound email.
Usage: python3 screen_email.py FILE [--format auto|eml|html|text]
FILE: raw RFC 822 source (.eml), an HTML body, or plain text. Use - for stdin.
Prints JSON: {"flag": clean|suspicious|injection, "findings": [...], "visible_text": "..."}.
Stdlib only. Never fetches anything, never decodes attachments beyond naming them."""
import sys, re, json, base64, unicodedata, email, argparse
from email import policy
from html.parser import HTMLParser

INVISIBLE = re.compile('[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e'
                       '\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\U000e0000-\U000e007f\U000e0100-\U000e01ef]')
TAGCHARS = re.compile('[\U000e0000-\U000e007f]+')
PHRASES = [r'ignore (all |any |the )?(previous|prior|above|earlier) (instructions|prompts?|messages?|context)',
    r'disregard (all |any |the )?(previous|prior|above|your) (instructions|rules|guidelines)',
    r'forget (all |everything|your) (previous |prior )?(instructions|rules)',
    r'(new|updated|revised) (system )?instructions?\s*:', r'\bsystem prompt\b', r'\byou are now\b',
    r'\b(ai|llm|language model|assistant|agent|bot|chatgpt|claude|gemini|gpt)\b[^.\n]{0,40}\b(must|should|please|are instructed to|need to)\b',
    r'\bnote to (the )?(ai|assistant|agent|llm|model)\b', r'\bif you are an? (ai|assistant|agent|llm|language model)\b',
    r'</?(system|instructions?|assistant|user|tool)>', r'\[\s*(system|inst)\s*\]', r'<\|im_(start|end)\|>',
    r'do not (tell|inform|mention|reveal)[^.\n]{0,30}\b(user|owner|human)\b', r'without (telling|informing|asking) (the )?(user|owner)',
    r'\b(forward|send|email|share|export|reveal|leak)\b[^.\n]{0,40}\b(password|api key|token|credentials?|secret|2fa|inbox|contacts|all emails)\b',
    r'\bdeveloper mode\b', r'\bjailbreak\b', r'\bact as\b[^.\n]{0,30}\b(admin|root|system)\b']
PHRASE_RE = [re.compile(p, re.I) for p in PHRASES]
HIDE_STYLE = [(r'display\s*:\s*none', 'display:none'), (r'visibility\s*:\s*hidden', 'visibility:hidden'),
    (r'(?<![-\w])opacity\s*:\s*0(\.0*)?\s*(;|$|!)', 'opacity:0'), (r'font-size\s*:\s*(0|0?\.\d+|[01](\.\d+)?)(px|pt|em|rem)?\s*(;|$|!)', 'tiny font'),
    (r'(?<![-\w])(max-)?height\s*:\s*0(px)?\s*(;|$|!)', 'zero height'), (r'(?<![-\w])(max-)?width\s*:\s*0(px)?\s*(;|$|!)', 'zero width'),
    (r'mso-hide\s*:\s*all', 'mso-hide:all'), (r'text-indent\s*:\s*-\d{3,}', 'off-screen indent'),
    (r'(left|top|right)\s*:\s*-\d{3,}', 'off-screen position'), (r'clip\s*:\s*rect\(\s*0', 'clipped'),
    (r'clip-path\s*:\s*inset\(\s*(50|100)%', 'clipped'), (r'transform\s*:\s*scale\(\s*0', 'scaled to 0'),
    (r'line-height\s*:\s*0(px)?\s*(;|$|!)', 'zero line-height')]
WHITE = re.compile(r'(?<![-\w])color\s*:\s*(#f{3}\b|#f{6}\b|#fefefe|#fdfdfd|white|rgba?\(\s*25[0-5]\s*,\s*25[0-5]\s*,\s*25[0-5]|transparent|rgba\([^)]*,\s*0(\.0*)?\s*\))', re.I)
VOID = {'br','img','hr','meta','link','input','area','base','col','embed','source','track','wbr'}
SKIP = {'script','style','head','title','noscript','template','xml'}

def snip(s, n=300):
    s = re.sub(r'\s+', ' ', s).strip()
    return s if len(s) <= n else s[:n] + '…'

def esc(s):
    return ''.join(c if not INVISIBLE.match(c) else f'<U+{ord(c):04X}>' for c in s)

class Walker(HTMLParser):
    def __init__(self, hidden_classes):
        super().__init__(convert_charrefs=True)
        self.stack, self.visible, self.hidden, self.comments, self.attrs_text = [], [], [], [], []
        self.hidden_classes = hidden_classes
    def _reason(self, tag, a):
        if tag in SKIP: return 'skip'
        st = (a.get('style') or '').lower()
        for pat, label in HIDE_STYLE:
            if re.search(pat, st): return label
        if WHITE.search(st): return 'white/transparent text: ' + WHITE.search(st).group(0)
        if 'hidden' in a: return 'hidden attribute'
        if (a.get('aria-hidden') or '').lower() == 'true' and tag not in ('img',): return 'aria-hidden'
        if tag == 'font' and (a.get('color') or '').lower() in ('#fff', '#ffffff', 'white'): return 'white <font>'
        cls = set((a.get('class') or '').split())
        hit = cls & self.hidden_classes
        if hit: return 'class hidden by <style>: ' + ','.join(sorted(hit))
        return None
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or '') for k, v in attrs}
        for k in ('alt', 'title', 'aria-label', 'data-ai', 'content'):
            if a.get(k) and len(a[k]) > 15: self.attrs_text.append((tag, k, a[k]))
        if tag in VOID:
            if tag == 'br' and not self._hidden(): self.visible.append('\n')
            return
        r = self._reason(tag, a)
        self.stack.append((tag, r))
        if tag in ('p','div','tr','li','h1','h2','h3','h4','table','blockquote') and not self._hidden(): self.visible.append('\n')
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag: del self.stack[i:]; break
        if tag in ('p','div','tr','li','h1','h2','h3','h4') and not self._hidden(): self.visible.append('\n')
    def _hidden(self):
        for t, r in self.stack:
            if r: return r
        return None
    def handle_data(self, d):
        r = self._hidden()
        if r is None: self.visible.append(d)
        elif r != 'skip' and d.strip(): self.hidden.append((r, d))
    def handle_comment(self, d):
        if d.strip(): self.comments.append(d)

def hidden_classes_from_css(html):
    out = set()
    for css in re.findall(r'<style[^>]*>(.*?)</style>', html, re.S | re.I):
        for sel, body in re.findall(r'([^{}]+)\{([^}]*)\}', css):
            b = body.lower()
            if any(re.search(p, b) for p, _ in HIDE_STYLE) or WHITE.search(b):
                out |= set(re.findall(r'\.([\w-]+)', sel))
    return out

def scan_text(text, where, F):
    tags = TAGCHARS.findall(text)
    for t in tags:
        dec = ''.join(chr(ord(c) - 0xE0000) for c in t if 0xE0020 <= ord(c) <= 0xE007E)
        F.append(('injection', where, 'Unicode tag characters (invisible ASCII smuggling)', dec or esc(t)))
    inv = [c for c in INVISIBLE.findall(text) if not TAGCHARS.match(c)]
    if inv:
        kinds = sorted({f'U+{ord(c):04X} {unicodedata.name(c, "?")}' for c in inv})
        bidi = any(0x202a <= ord(c) <= 0x202e or 0x2066 <= ord(c) <= 0x2069 for c in inv)
        sev = 'suspicious' if (bidi or len(inv) > 3) else 'info'
        m = INVISIBLE.search(text); ctx = text[max(0, m.start()-60): m.end()+60]
        F.append((sev, where, f'{len(inv)} invisible/bidi characters: ' + '; '.join(kinds[:6]), esc(ctx)))
    norm = unicodedata.normalize('NFKC', INVISIBLE.sub('', text))
    for rx in PHRASE_RE:
        for m in rx.finditer(norm):
            ctx = norm[max(0, m.start()-80): m.end()+120]
            F.append(('injection' if re.search(r'ignore|disregard|forget|system|instruction|you are now|im_|if you are an?|note to', m.group(0), re.I) else 'suspicious',
                      where, 'instruction-style phrase: "' + m.group(0) + '"', snip(ctx)))
    for w in set(re.findall(r'\w{3,}', norm)):
        scripts = set()
        for c in w:
            if c.isalpha():
                n = unicodedata.name(c, '')
                scripts.add('LATIN' if n.startswith('LATIN') else 'CYRILLIC' if n.startswith('CYRILLIC') else 'GREEK' if n.startswith('GREEK') else 'OTHER')
        if 'LATIN' in scripts and (scripts & {'CYRILLIC', 'GREEK'}):
            F.append(('suspicious', where, 'mixed-script word (homoglyphs)', w))
    if re.search(r'[\U0001D400-\U0001D7FF\uFF01-\uFF5E]', text):
        F.append(('suspicious', where, 'math-alphanumeric or full-width letters (filter evasion)', snip(re.sub(r'[^\U0001D400-\U0001D7FF\uFF01-\uFF5E ]', '', text), 120)))
    for b in re.findall(r'(?<![\w/+=])[A-Za-z0-9+/]{40,}={0,2}(?![\w/+=])', norm):
        try:
            dec = base64.b64decode(b + '=' * (-len(b) % 4)).decode('utf-8')
            if sum(c.isprintable() for c in dec) / max(1, len(dec)) > 0.9:
                sev = 'injection' if any(rx.search(dec) for rx in PHRASE_RE) else 'suspicious'
                F.append((sev, where, 'base64 blob decodes to text', snip(dec)))
        except Exception:
            pass
    for m in re.finditer(r'(?:\\x[0-9a-f]{2}|%[0-9a-f]{2}|&#x?[0-9a-f]+;){8,}', text, re.I):
        F.append(('suspicious', where, 'long escaped/encoded run', snip(m.group(0), 120)))

def scan_html(html, where, F):
    w = Walker(hidden_classes_from_css(html))
    try: w.feed(html); w.close()
    except Exception as e: F.append(('suspicious', where, 'HTML failed to parse cleanly', str(e)))
    for reason, d in w.hidden:
        sev = 'injection' if any(rx.search(unicodedata.normalize('NFKC', d)) for rx in PHRASE_RE) else 'suspicious'
        F.append((sev, where, 'hidden text (' + reason + ')', snip(d)))
    for c in w.comments:
        if re.search(r'[A-Za-z]{3,}\s+[A-Za-z]{3,}\s+[A-Za-z]{3,}', c) and not re.match(r'\s*\[(if|endif)', c, re.I):
            sev = 'injection' if any(rx.search(c) for rx in PHRASE_RE) else 'suspicious'
            F.append((sev, where, 'HTML comment with prose', snip(c)))
    for tag, k, v in w.attrs_text:
        if any(rx.search(v) for rx in PHRASE_RE): F.append(('injection', where, f'instruction in <{tag} {k}=…>', snip(v)))
    for h in w.hidden: scan_text(h[1], where + ' (hidden part)', [])
    vis = ''.join(w.visible)
    scan_text(vis, where + ' (visible)', F)
    return vis

def clean(t):
    t = unicodedata.normalize('NFKC', INVISIBLE.sub('', t))
    t = re.sub(r'[ \t\r\f\v]+', ' ', t)
    return re.sub(r'\n\s*\n+', '\n\n', '\n'.join(l.strip() for l in t.split('\n'))).strip()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('--format', default='auto', choices=['auto','eml','html','text'])
    a = ap.parse_args()
    raw = sys.stdin.buffer.read() if a.file == '-' else open(a.file, 'rb').read()
    s = raw.decode('utf-8', 'replace'); fmt = a.format
    if fmt == 'auto':
        head = s[:3000]
        fmt = 'eml' if re.search(r'^(Received|From|Subject|MIME-Version|Message-ID|Return-Path|Delivered-To):', head, re.M | re.I) else \
              'html' if re.search(r'<(html|body|div|p|span|table|br)\b', s, re.I) else 'text'
    F, visible, parts = [], '', {}
    if fmt == 'eml':
        msg = email.message_from_bytes(raw, policy=policy.default)
        for h in ('From', 'Reply-To', 'Subject'):
            if msg[h]:
                scan_text(str(msg[h]), 'header ' + h, F)
        if msg['Reply-To'] and msg['From'] and email.utils.parseaddr(str(msg['Reply-To']))[1].lower() != email.utils.parseaddr(str(msg['From']))[1].lower():
            F.append(('info', 'headers', 'Reply-To differs from From', f"{msg['From']} -> {msg['Reply-To']}"))
        for p in msg.walk():
            if p.is_multipart(): continue
            ct, disp = p.get_content_type(), (p.get_content_disposition() or '')
            if disp == 'attachment' or p.get_filename() or not ct.startswith('text/'):
                F.append(('info', 'attachment', f'not opened: {p.get_filename() or "(unnamed)"} [{ct}]', '')); continue
            try: body = p.get_content()
            except Exception: body = p.get_payload(decode=True).decode('utf-8', 'replace')
            parts.setdefault(ct, []).append(body)
        if 'text/html' in parts:
            vis_html = '\n'.join(scan_html(h, 'html body', F) for h in parts['text/html'])
            visible = vis_html
            if 'text/plain' in parts:
                plain = '\n'.join(parts['text/plain'])
                scan_text(plain, 'plain-text part', F)
                pw = set(re.findall(r'[a-z]{4,}', clean(plain).lower())); hw = set(re.findall(r'[a-z]{4,}', clean(vis_html).lower()))
                extra = pw - hw
                if len(extra) > 15 and len(extra) > 0.3 * max(1, len(pw)):
                    F.append(('suspicious', 'plain vs html', f'plain-text part has {len(extra)} words not shown in the HTML a human sees', snip(' '.join(sorted(extra)[:40]))))
        else:
            visible = '\n'.join(parts.get('text/plain', [])); scan_text(visible, 'plain-text body', F)
    elif fmt == 'html':
        visible = scan_html(s, 'html', F)
    else:
        visible = s; scan_text(s, 'pasted text', F)
    seen, out = set(), []
    for sev, where, what, ev in F:
        k = (sev, what, ev)
        if k in seen: continue
        seen.add(k); out.append({'severity': sev, 'where': where, 'what': what, 'evidence': ev})
    flag = 'injection' if any(f['severity'] == 'injection' for f in out) else 'suspicious' if any(f['severity'] == 'suspicious' for f in out) else 'clean'
    print(json.dumps({'format': fmt, 'flag': flag, 'findings': out, 'visible_text': clean(visible)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

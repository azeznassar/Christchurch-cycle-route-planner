import re
p='/home/claude/restyle/index.html'; s=open(p,encoding='utf8').read()
SYS="-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, system-ui, sans-serif"
LIGHT={'--bg':'#EEF3F0','--surface':'#FFFFFF','--raised':'#FFFFFF','--sunk':'#EEF3F0','--ink':'#14241C','--ink2':'#44554B','--ink3':'#6B7B72','--line':'#DCE5DF','--line2':'#EAF0EC',
 '--accent':'#0A8A47','--accent-soft':'#E3F5EA','--on-accent':'#FFFFFF','--r1':'#0E9F55','--r2':'#1A73E8','--r3':'#E8710A','--r4':'#9334E6',
 '--good':'#137333','--good-soft':'#E6F4EA','--warn':'#B06000','--warn-soft':'#FEF3D7','--bad':'#C5221F','--bad-soft':'#FCE8E6',
 '--asphalt':'#0A8A47','--paint':'#FFFFFF','--stripe':'#CFF3DD','--glass':'rgba(255, 255, 255, .86)','--hair':'rgba(20, 36, 28, .10)',
 '--sh1':'0 1px 2px rgba(20, 36, 28, .08), 0 1px 3px rgba(20, 36, 28, .08)','--sh2':'0 1px 3px rgba(20, 36, 28, .10), 0 6px 20px rgba(20, 36, 28, .12)','--sh3':'0 2px 6px rgba(20, 36, 28, .10), 0 16px 44px rgba(20, 36, 28, .18)',
 '--font':SYS,'--cond':SYS,'--semi':SYS}
DARK={'--bg':'#0F1411','--surface':'#171D19','--raised':'#1F2622','--sunk':'#121713','--ink':'#E8EFEA','--ink2':'#B2BFB6','--ink3':'#87958B','--line':'#2C3630','--line2':'#232B26',
 '--accent':'#3DDC84','--accent-soft':'#163A27','--on-accent':'#06210F','--r1':'#3DDC84','--r2':'#7CB2FF','--r3':'#FFB04D','--r4':'#C58AF9',
 '--good':'#81C995','--good-soft':'#17301F','--warn':'#FDD663','--warn-soft':'#33290F','--bad':'#F28B82','--bad-soft':'#3A1B17',
 '--asphalt':'#1FAA62','--paint':'#FFFFFF','--stripe':'#CFF3DD','--glass':'rgba(23, 29, 25, .88)','--hair':'rgba(220, 240, 228, .11)'}
def recolor(block,mp):
    n=0
    def f(m):
        nonlocal n
        k=m.group(1)
        if k in mp: n+=1; return f'{k}: {mp[k]};'
        return m.group(0)
    return re.sub(r'(--[a-z0-9-]+):\s*([^;]+);',f,block),n
# ---- light tokens
i=s.index(':root {\n  --bg:'); j=s.index('\n}\n',i)+3; blk,n=recolor(s[i:j],LIGHT); assert n==len(LIGHT),(n,len(LIGHT)); s=s[:i]+blk+s[j:]
# ---- dark token blocks (media query + manual toggle)
for head in (':root:not([data-theme="light"]) {',':root[data-theme="dark"] {'):
    i=s.index(head); j=s.index('}',i)+1; blk,n=recolor(s[i:j],DARK); assert n==len(DARK),(head,n,len(DARK)); s=s[:i]+blk+s[j:]
# ---- typography: drop condensed uppercase, use sentence case in a system font
def rule_edit(sel_start,fn):
    global s
    i=s.index(sel_start); j=s.index('}',i)+1; new=fn(s[i:j]); s=s[:i]+new+s[j:]
rule_edit('.brand h1 { font: 700 23px/1 var(--cond);',lambda r:'.brand h1 { font: 700 21px/1.1 var(--font); letter-spacing: -.02em; margin: 0; }')
def plain(r,size=None):
    r=re.sub(r'\s*letter-spacing:[^;]+;','',r); r=r.replace('text-transform: uppercase;','text-transform: none;')
    if size: r=re.sub(r'font:\s*(\d+) \d+(?:\.\d+)?px',lambda m:f'font: {m.group(1)} {size}px',r,count=1)
    return r
for sel,sz in (('.lab { font:',13),('.sugg i { margin-left: auto;',11),('.target .big small {',None),('.nums div small {',13),('#ctx .where {',12.5),('#loading h2 {',None),('.sheet h2 {',None)):
    rule_edit(sel,lambda r,sz=sz:plain(r,sz))
assert s.count('text-transform: uppercase')==0, s.count('text-transform: uppercase')
# ---- remove web-font requests (system fonts now); map labels keep the embedded Barlow glyphs
s,k=re.subn(r'<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*','',s); assert k==2,k
# ---- basemap palette
def pal(name,mp):
    global s
    i=s.index(f'  {name}: {{'); j=s.index('},\n',i) if name=='light' else s.index('},\n};',i); seg=s[i:j]; c=0
    def f(m):
        nonlocal c
        if m.group(1) in mp: c+=1; return f"{m.group(1)}: '{mp[m.group(1)]}'"
        return m.group(0)
    seg=re.sub(r"\b([a-zA-Z0-9]+): '(#[0-9A-Fa-f]{6})'",f,seg); assert c==len(mp),(name,c,len(mp)); s=s[:i]+seg+s[j:]
pal('light',dict(land='#F2F5F0',water='#AAD3F0',waterline='#8DC0E6',park='#C8E8CE',wood='#B8DEC0',beach='#F6EBC9',wet='#CBE5D8',misc='#E4E9E2',hwy='#FBE49B',hwyc='#E2C15F',major='#FFFFFF',majorc='#D3DAD5',minor='#FFFFFF',minorc='#E1E6E2',path='#0E9F55',trail='#B09566',rail='#B7BDB9',ferry='#58A6DA',label='#1D2A23',label2='#52625A',halo='#FFFFFF',wlabel='#3A7DB5',plabel='#2B7A4B',rlabel='#5B6A62',shade='#415A4C',hilite='#FFFFFF',accentShade='#2E4438',casing='#FFFFFF',ink='#14241C',sky='#D5E8F6',fog='#EAF2F6',horizon='#E1EDF4',net='#0E9F55',netLane='#2F8FE8'))
pal('dark',dict(land='#141A16',park='#173020',wood='#14291B',path='#3DDC84',net='#3DDC84',netLane='#6CB6FF'))
open(p,'w',encoding='utf8').write(s); print('restyled; size',len(s))

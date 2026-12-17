p='/home/claude/restyle/index.html'; s=open(p,encoding='utf8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:70]); s=s.replace(old,new)
rep("#scroll > * { flex: none; }","""#scroll > * { flex: none; }
@media (max-width: 820px) {
  /* phone: the name and Rides button scroll away with the content; only the handle and route summary stay pinned */
  #scroll > .brand { padding: 0 0 6px; box-shadow: none !important; }
  #panel.scrolled .grab { position: relative; z-index: 2; box-shadow: 0 1px 0 var(--hair), 0 8px 14px -12px rgba(8, 20, 23, .5); }
}""")
rep("""    if (isPhone()) { if (prof.parentNode !== $('#profslot')) $('#profslot').appendChild(prof); setSheet(ui.sheet === 2 ? 1 : ui.sheet, false); }
    else { if (prof.parentNode !== $('#mapwrap')) $('#mapwrap').insertBefore(prof, $('#loading')); p.style.height = ''; delete p.dataset.snap; }""",
"""    const brand = p.querySelector('.brand'), sc = $('#scroll');
    if (isPhone()) { if (prof.parentNode !== $('#profslot')) $('#profslot').appendChild(prof); if (brand.parentNode !== sc) sc.insertBefore(brand, sc.firstChild); setSheet(ui.sheet === 2 ? 1 : ui.sheet, false); }
    else { if (prof.parentNode !== $('#mapwrap')) $('#mapwrap').insertBefore(prof, $('#loading')); if (brand.parentNode !== p) p.insertBefore(brand, sc); p.style.height = ''; delete p.dataset.snap; }""")
open(p,'w',encoding='utf8').write(s); print('ok')

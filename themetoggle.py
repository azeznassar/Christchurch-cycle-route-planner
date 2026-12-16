import re
p='/home/claude/restyle/index.html'; s=open(p,encoding='utf8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:70]); s=s.replace(old,new)
# 1. light by default, with no flash of a dark theme before the script runs
rep('<html>','<html data-theme="light">')
# 2. control in the layers menu
rep('''<label><input type="checkbox" id="ly-peak">Peaks &amp; viewpoints<i class="dot" style="background:#4B5D3A"></i></label>
    </div>''','''<label><input type="checkbox" id="ly-peak">Peaks &amp; viewpoints<i class="dot" style="background:#4B5D3A"></i></label>
      <span class="lab ap">Appearance</span>
      <div class="seg sm" id="themeseg" role="group" aria-label="Appearance">
        <button type="button" data-th="light" aria-pressed="true">Light</button>
        <button type="button" data-th="dark" aria-pressed="false">Dark</button>
        <button type="button" data-th="system" aria-pressed="false">System</button>
      </div>
    </div>''')
rep('#layers .lab { padding: 0 6px 8px; }','#layers .lab { padding: 0 6px 8px; }\n#layers .lab.ap { padding-top: 12px; }\n#layers .seg { margin: 0 6px 4px; }')
# 3. preference: light unless the person picks Dark or System; applied before the map is built
rep("  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } },\n};",
"""  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } },
};

// ------------------------------------------------------------------ appearance: Light (default), Dark, or follow the System
const THEME_KEY = 'fogline:theme';
function applyThemePref(pref) {
  const el = document.documentElement;
  if (pref === 'dark') el.setAttribute('data-theme', 'dark');
  else if (pref === 'system') el.removeAttribute('data-theme');
  else el.setAttribute('data-theme', 'light');
}
let themePref = store.get(THEME_KEY, 'light');
if (themePref !== 'dark' && themePref !== 'system') themePref = 'light';
applyThemePref(themePref);""")
rep("cb.onchange = () => { state.layers[k] = cb.checked; applyLayers(); persist(); }; }",
"""cb.onchange = () => { state.layers[k] = cb.checked; applyLayers(); persist(); }; }
  $$('#themeseg button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.th === themePref));
  $('#themeseg').addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    themePref = b.dataset.th; applyThemePref(themePref); store.set(THEME_KEY, themePref);
    $$('#themeseg button').forEach((x) => x.setAttribute('aria-pressed', x === b));
  });""")
open(p,'w',encoding='utf8').write(s); print('ok',len(s))

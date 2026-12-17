p='/home/claude/restyle/index.html'; s=open(p,encoding='utf8').read()
def rep(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old[:70]); s=s.replace(old,new)
rep("maxBounds: [[w, s], [e, n]],","maxBounds: [[w - 0.05, s - 0.16], [e + 0.05, n + 0.04]],")
rep("      const v = Math.max(0, e) + 32768, hi = Math.floor(v / 256);",
"""      const ox = cols[i] < 0 ? -cols[i] : cols[i] > W - 1 ? cols[i] - (W - 1) : 0, oy = rows[j] < 0 ? -rows[j] : rows[j] > H - 1 ? rows[j] - (H - 1) : 0, od = ox > oy ? ox : oy;
      if (od > 0) e *= od >= 40 ? 0 : (1 - od / 40) * (1 - od / 40);   // past the edge of the elevation data: fade to flat instead of smearing the edge row outwards
      const v = Math.max(0, e) + 32768, hi = Math.floor(v / 256);""")
open(p,'w',encoding='utf8').write(s); print('ok')

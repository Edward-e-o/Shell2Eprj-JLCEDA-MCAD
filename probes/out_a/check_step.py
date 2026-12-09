import build123d as bd
shp = bd.import_step(r'<REPO_ROOT>\probes\out_a\probe_step.step')
solids = shp.solids()
bb = shp.bounding_box()
print('SOLIDS:', len(solids), 'GLOBAL_BBOX:', (round(bb.min.X,3), round(bb.min.Y,3), round(bb.min.Z,3)), 'to', (round(bb.max.X,3), round(bb.max.Y,3), round(bb.max.Z,3)))
for i, s in enumerate(solids):
    b = s.bounding_box()
    print(f"  [{i:02d}] label={s.label!r} X=[{b.min.X:.2f},{b.max.X:.2f}] Y=[{b.min.Y:.2f},{b.max.Y:.2f}] Z=[{b.min.Z:.2f},{b.max.Z:.2f}] vol={s.volume:.2f}")
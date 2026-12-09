import zipfile, io, pathlib
import build123d as bd

out = pathlib.Path(r'<REPO_ROOT>\probes\out_bc')
for fn in ('native_shell.stl', 'native_shell.step'):
    p = out / fn
    raw = p.read_bytes()
    is_zip = raw[:2] == b'PK'
    print(fn, 'bytes=', len(raw), 'is_zip=', is_zip, 'head=', raw[:60])
    if is_zip:
        z = zipfile.ZipFile(io.BytesIO(raw))
        print('  zip names:', z.namelist())
        z.extractall(out / ('unzip_' + fn.split('.')[1]))
    elif fn.endswith('.step'):
        shp = bd.import_step(str(p))
        bb = shp.bounding_box()
        print('  STEP solids=', len(shp.solids()), 'bbox=', (round(bb.min.X,2),round(bb.min.Y,2),round(bb.min.Z,2)), 'to', (round(bb.max.X,2),round(bb.max.Y,2),round(bb.max.Z,2)))

for sp in (out / 'unzip_step').glob('*.step') if (out / 'unzip_step').exists() else []:
    shp = bd.import_step(str(sp))
    bb = shp.bounding_box()
    print('  UNZIPPED STEP', sp.name, 'solids=', len(shp.solids()), 'bbox=', (round(bb.min.X,2),round(bb.min.Y,2),round(bb.min.Z,2)), 'to', (round(bb.max.X,2),round(bb.max.Y,2),round(bb.max.Z,2)))
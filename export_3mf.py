#!/usr/bin/env python3
"""把 parts.js 里的角色版 Clawd 导出成 Bambu Studio 多色 3MF。

用法：python3 export_3mf.py            （为 parts.js 里每个角色生成 print/clawd_<id>.3mf）
依赖：node（读取 parts.js），原作者的 3MF 作为工程设置模板（3mf/clawd_3D_AMS.3mf）。

- 每个方块是一个 part，按 parts.js 里的耗材编号分配 AMS 料位 1-4
- 主体平躺打印：背面 z=-10 贴底板
- 洛天依的 8 字辫单独一个文件，翻面后（粘贴面朝下）打印，打完粘到背面
"""
import json, subprocess, zipfile, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / '3mf' / 'clawd_3D_AMS.3mf'
OUT = ROOT / 'print'
PLATE_CENTER = (90.0, 90.0)   # A1 mini 180x180；换其他机型在 Bambu Studio 里会自动居中/可手动挪
GAP = 8.0
VARIANT = {}   # 命令行：python3 export_3mf.py miku=A tianyi=C；不填用 parts.js 里的 DEFAULT_VARIANT


def load_parts(who):
    js = ("import('./parts.js').then(m => console.log(JSON.stringify(m.resolve(%r, %s))))"
          % (who, json.dumps(VARIANT.get(who))))
    out = subprocess.check_output(['node', '--input-type=module', '-e', js], cwd=ROOT, stderr=subprocess.DEVNULL)
    return json.loads(out)


def box_mesh(x, y, z):
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    # 外法线、逆时针
    t = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v, t


def bbox(parts):
    lo = [min(p[k][0] for p in parts) for k in 'xyz']
    hi = [max(p[k][1] for p in parts) for k in 'xyz']
    return lo, hi


def project_settings(colors, names):
    z = zipfile.ZipFile(TEMPLATE)
    d = json.loads(z.read('Metadata/project_settings.config'))
    n0, n = len(d['filament_colour']), len(colors)
    skip = {'start_end_points'}
    for k, v in list(d.items()):
        if isinstance(v, list) and len(v) == n0 and not k.startswith('machine_') and k not in skip:
            d[k] = (v + [v[0]] * n)[:n]
    d['filament_colour'] = colors
    d['filament_multi_colour'] = colors
    d['filament_self_index'] = [str(i + 1) for i in range(n)]
    d['flush_volumes_matrix'] = [('0' if i == j else '300') for i in range(n) for j in range(n)]
    d['flush_volumes_vector'] = ['140'] * (2 * n)
    return json.dumps(d, indent=4, ensure_ascii=False)


def build(who, title, obj='main', suffix=''):
    data = load_parts(who)
    palette = data['palette']
    groups = {}
    for p in data['parts']:
        if p['obj'] == obj:
            groups.setdefault(p['obj'], []).append(p)
    if not groups:
        return None

    # 8 字辫：绕 Y 轴转 180°（x→-x, z→-z），让粘贴面（原 z=-10）朝下
    if 'braid8' in groups:
        for p in groups['braid8']:
            p['x'] = sorted([-p['x'][0], -p['x'][1]])
            p['z'] = sorted([-p['z'][0], -p['z'][1]])

    # 每个 object 平移到 z=0 落地、自身 xy 居中；记录摆放位置
    placed = []
    for name, ps in groups.items():
        lo, hi = bbox(ps)
        c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
        for p in ps:
            for i, k in enumerate('xyz'):
                p[k] = [p[k][0] - c[i], p[k][1] - c[i]]
        placed.append((name, ps, hi[1] - lo[1]))
    total_h = sum(h for _, _, h in placed) + GAP * (len(placed) - 1)
    y = PLATE_CENTER[1] + total_h / 2
    offsets = []
    for name, ps, h in placed:
        offsets.append((PLATE_CENTER[0], y - h / 2))
        y -= h + GAP

    # ---- 3D/Objects/object_1.model：所有 part 的网格 ----
    pid = 0
    sub, comps, settings = [], [], []
    for oi, (name, ps, _) in enumerate(placed):
        clist, plist = [], []
        for p in ps:
            pid += 1
            v, t = box_mesh(p['x'], p['y'], p['z'])
            sub.append(
                f'  <object id="{pid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n'
                + ''.join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>\n' for a, b, c in v)
                + '    </vertices>\n    <triangles>\n'
                + ''.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in t)
                + '    </triangles>\n   </mesh>\n  </object>\n')
            clist.append(f'    <component p:path="/3D/Objects/object_1.model" objectid="{pid}" '
                         f'p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n')
            plist.append(
                f'    <part id="{pid}" subtype="normal_part">\n'
                f'      <metadata key="name" value="{p["name"]}"/>\n'
                f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="extruder" value="{p["f"]}"/>\n'
                f'    </part>\n')
        comps.append((name, clist, plist))

    ns = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
          'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
    object_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
                    ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                    + ''.join(sub) + ' </resources>\n <build/>\n</model>\n')

    obj_names = {'main': f'{title} 主体', 'braid8': f'{title} 8字辫（粘背面）'}
    res, items, cfg_objs, insts = [], [], [], []
    for k, (name, clist, plist) in enumerate(comps):
        oid = pid + 1 + k
        ox, oy = offsets[k]
        res.append(f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                   + ''.join(clist) + '   </components>\n  </object>\n')
        items.append(f'  <item objectid="{oid}" p:UUID="{uuid.uuid4()}" '
                     f'transform="1 0 0 0 1 0 0 0 1 {ox:.4f} {oy:.4f} 0" printable="1"/>\n')
        cfg_objs.append(f'  <object id="{oid}">\n    <metadata key="name" value="{obj_names[name]}"/>\n'
                        f'    <metadata key="extruder" value="1"/>\n' + ''.join(plist) + '  </object>\n')
        insts.append(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n'
                     f'      <metadata key="instance_id" value="0"/>\n'
                     f'      <metadata key="identify_id" value="{1000 + k}"/>\n    </model_instance>\n')

    main_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
                  ' <metadata name="Application">BambuStudio-02.04.00.70</metadata>\n'
                  ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                  f' <metadata name="Title">{title} Clawd</metadata>\n <resources>\n'
                  + ''.join(res) + f' </resources>\n <build p:UUID="{uuid.uuid4()}">\n' + ''.join(items)
                  + ' </build>\n</model>\n')

    model_settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + ''.join(cfg_objs)
                      + '  <plate>\n    <metadata key="plater_id" value="1"/>\n'
                      '    <metadata key="plater_name" value=""/>\n    <metadata key="locked" value="false"/>\n'
                      + ''.join(insts) + '  </plate>\n</config>\n')

    content_types = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
                     ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
                     ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
                     ' <Default Extension="png" ContentType="image/png"/>\n'
                     ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    rel = lambda target: ('<?xml version="1.0" encoding="UTF-8"?>\n'
                          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                          f' <Relationship Target="{target}" Id="rel-1" '
                          'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')

    OUT.mkdir(exist_ok=True)
    path = OUT / f'clawd_{who}{suffix}.3mf'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content_types)
        z.writestr('_rels/.rels', rel('/3D/3dmodel.model'))
        z.writestr('3D/3dmodel.model', main_model)
        z.writestr('3D/_rels/3dmodel.model.rels', rel('/3D/Objects/object_1.model'))
        z.writestr('3D/Objects/object_1.model', object_model)
        z.writestr('Metadata/model_settings.config', model_settings)
        z.writestr('Metadata/project_settings.config',
                   project_settings([c for _, c in palette], [n for n, _ in palette]))
    print(f'{path.name}: 方案{data["key"]} {data["label"]}, {pid} 个零件, {len(comps)} 个物体, 耗材 ' +
          ' / '.join(f'{i + 1}={n}{c}' for i, (n, c) in enumerate(palette)))
    return path


if __name__ == '__main__':
    import sys
    for a in sys.argv[1:]:
        k, v = a.split('=')
        VARIANT[k] = v
    ids = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e',
         "import('./parts.js').then(m => console.log(JSON.stringify(Object.keys(m.CHARACTERS))))"],
        cwd=ROOT, stderr=subprocess.DEVNULL))
    for who in ids:
        build(who, load_parts(who)['name'])

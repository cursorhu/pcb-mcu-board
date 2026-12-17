import copy
import json
import math
import re
import zipfile
from pathlib import Path


TOLERANCE_MM = 0.002


def objects(text):
    if '%FSLAX45Y45*%' not in text or '%MOMM*%' not in text:
        raise ValueError('U2 guard requires absolute 4:5 millimeter Gerber')
    result = []
    for block in re.findall(r'G36\*(.*?)G37\*', text, re.S):
        points = [(int(horizontal) / 100000, int(vertical) / 100000)
                  for horizontal, vertical in re.findall(r'X(-?\d+)Y(-?\d+)', block)]
        if not points:
            continue
        horizontal, vertical = zip(*points)
        rectangle = len(points) == 5 and points[0] == points[-1] and all(
            (start[0] == end[0]) != (start[1] == end[1]) for start, end in zip(points, points[1:]))
        result.append({'box': [min(horizontal), min(vertical), max(horizontal), max(vertical)],
                       'shape': 'rectangle' if rectangle and not re.search(r'G0[23]', block) else 'unsupported_region'})
    apertures = {}
    for number, kind, dimensions in re.findall(r'%ADD(\d+)([^,]+),([^%]+)\*%', text):
        values = [float(value) for value in dimensions.split('X')]
        if kind == 'R' and len(values) == 2:
            apertures[int(number)] = (values[0], values[1], 'rectangle')
        elif kind == 'RoundRect' and len(values) == 5:
            horizontal = [values[1], values[3], -values[1], -values[3]]
            vertical = [values[2], values[4], -values[2], -values[4]]
            apertures[int(number)] = (max(horizontal) - min(horizontal) + values[0],
                                      max(vertical) - min(vertical) + values[0], 'round_rectangle')
    active = None
    outside_regions = re.sub(r'G36\*.*?G37\*', '', text, flags=re.S)
    for token in outside_regions.splitlines():
        select = re.fullmatch(r'(?:G54)?D(\d+)\*', token)
        if select:
            active = int(select[1])
        flash = re.fullmatch(r'(?:G01)?X(-?\d+)Y(-?\d+)D03\*', token)
        if flash:
            horizontal, vertical = int(flash[1]) / 100000, int(flash[2]) / 100000
            width, height, shape = apertures.get(active, (0, 0, 'unsupported_aperture'))
            result.append({'box': [horizontal - width / 2, vertical - height / 2,
                                   horizontal + width / 2, vertical + height / 2], 'shape': shape})
    return result


def box(horizontal, vertical, width, height):
    return [horizontal - width / 2, vertical - height / 2, horizontal + width / 2, vertical + height / 2]


def match_boxes(actual, expected, allowed_shapes):
    unmatched = copy.deepcopy(actual)
    missing = []
    for target in expected:
        index = next((index for index, item in enumerate(unmatched)
                      if item['shape'] in allowed_shapes and
                      max(abs(first - second) for first, second in zip(item['box'], target)) <= TOLERANCE_MM), None)
        if index is None:
            missing.append(target)
        else:
            unmatched.pop(index)
    return {'passed': not missing and not unmatched, 'actualCount': len(actual), 'expectedCount': len(expected),
            'missingBoxesMm': missing, 'unexpectedObjects': unmatched, 'coordinateToleranceMm': TOLERANCE_MM}


def shifted_box(target,old_center,new_center,rotation):
    angle=math.radians(rotation)
    points=[]
    for horizontal,vertical in [(target[0],target[1]),(target[2],target[1]),(target[2],target[3]),(target[0],target[3])]:
        horizontal-=old_center[0]
        vertical-=old_center[1]
        points.append((new_center[0]+horizontal*math.cos(angle)-vertical*math.sin(angle),
                       new_center[1]+horizontal*math.sin(angle)+vertical*math.cos(angle)))
    return [min(point[0] for point in points),min(point[1] for point in points),max(point[0] for point in points),max(point[1] for point in points)]


def qualify_u2_layers(paste_text, mask_text, center=(-32,16), rotation=0):
    def local(text):
        return [item for item in objects(text)
                if abs((item['box'][0] + item['box'][2]) / 2-center[0])<3.1
                and abs((item['box'][1] + item['box'][3]) / 2-center[1])<3.1]

    perimeter = []
    for offset in [-1.5, -1, -0.5, 0, 0.5, 1, 1.5]:
        for horizontal in [-34.4, -29.6]:
            perimeter.append((horizontal, 16 + offset, 0.95, 0.3))
        for vertical in [13.6, 18.4]:
            perimeter.append((-32 + offset, vertical, 0.3, 0.95))
    windows = [box(horizontal, vertical, 1.2, 1.2)
               for horizontal in [-32.75, -31.25] for vertical in [15.25, 16.75]]
    transform=lambda target:shifted_box(target,(-32,16),center,rotation)
    windows=[transform(window) for window in windows]
    paste = match_boxes(local(paste_text), [transform(box(*pad)) for pad in perimeter] + windows, {'rectangle'})
    paste.update({'epWindowsMm': windows, 'epPasteCoverageRatio': 4 * 1.2 ** 2 / 3.35 ** 2,
                  'requiredStencilThicknessMm': 0.125,
                  'source': 'CP2102N Rev1.5 Table6.2 p35 and notes p36; QFN28'})
    mask = match_boxes(local(mask_text), [transform(box(horizontal, vertical, width + 0.12, height + 0.12))
                                        for horizontal, vertical, width, height in perimeter + [(-32, 16, 3.35, 3.35)]],
                       {'rectangle', 'round_rectangle'})
    mask['nominalExpansionPerSideMm'] = 0.06
    return {'u2_qfn28_paste_geometry': paste, 'u2_qfn28_nsmd_geometry': mask}


def qualify_u6_paste(paste_text,center=(-19,27),rotation=0):
    horizontal_limit,vertical_limit=(1.3,1) if rotation%180==0 else (1,1.3)
    actual = [item for item in objects(paste_text)
              if abs((item['box'][0] + item['box'][2]) / 2-center[0])<horizontal_limit
              and abs((item['box'][1] + item['box'][3]) / 2-center[1])<vertical_limit]
    expected = [box(horizontal, vertical, 0.5, 0.25)
                for horizontal in [-19.95, -18.05] for vertical in [26.25, 26.75, 27.25, 27.75]]
    expected += [box(-19, vertical, 0.9, 0.7) for vertical in [26.55, 27.45]]
    expected=[shifted_box(target,(-19,27),center,rotation) for target in expected]
    result = match_boxes(actual, expected, {'rectangle'})
    result.update({'epWindowCount': 2, 'epWindowSizeMm': [0.9, 0.7], 'epWindowPitchMm': 0.9,
                   'epPasteCoverageRatio': 0.875, 'requiredStencilThicknessMm': 0.125,
                   'source': 'TPS62162 SLVSAM2E DSG0008A example stencil design, drawing4218900/E08/2022'})
    return result


def qualify_u2_qfn20_layers(paste_text, mask_text, part):
    mil = .0254
    center = (part['x'] * mil, part['y'] * mil)
    pads = part['geometry']['pads']
    if (len(pads) != 21 or {pad['padNumber'] for pad in pads} != {str(pin) for pin in range(1, 22)} or
            any(pad['shape'] != 'RECT' or pad['rotation'] for pad in pads)):
        raise ValueError('Unexpected CP2102N QFN20 land pattern')

    def transform(pad, expansion=0):
        return shifted_box(box(pad['x'] * mil, pad['y'] * mil,
                               pad['width'] * mil + expansion, pad['height'] * mil + expansion),
                           (0, 0), center, part['rot'])

    def local(text):
        return [item for item in objects(text)
                if all(abs((item['box'][axis] + item['box'][axis + 2]) / 2 - center[axis]) < 1.7 for axis in range(2))]

    exposed = next(pad for pad in pads if pad['padNumber'] == '21')
    ep_x, ep_y = exposed['x'] * mil, exposed['y'] * mil
    windows = [shifted_box(box(ep_x + horizontal, ep_y + vertical, .75, .75), (0, 0), center, part['rot'])
               for horizontal in (-.475, .475) for vertical in (-.475, .475)]
    paste = match_boxes(local(paste_text), [transform(pad) for pad in pads if pad is not exposed] + windows, {'rectangle'})
    paste.update(epWindowsMm=windows, requiredStencilThicknessMm=.125,
                 source='CP2102N Rev1.5 Table 8.2 notes, QFN20')
    mask = match_boxes(local(mask_text), [transform(pad, .12) for pad in pads], {'rectangle', 'round_rectangle'})
    mask['nominalExpansionPerSideMm'] = .06
    return {'u2_qfn20_paste_geometry': paste, 'u2_qfn20_nsmd_geometry': mask}


def self_test():
    with zipfile.ZipFile('output/manufacturing-review/MCU_RevB_REVIEW_ONLY_Gerber.zip') as archive:
        paste = archive.read('Gerber_TopPasteMaskLayer.GTP').decode()
        mask = archive.read('Gerber_TopSolderMaskLayer.GTS').decode()
    baseline = qualify_u2_layers(paste, mask)
    u6 = qualify_u6_paste(paste)
    old_block = 'G36*\nG01X-3335000Y1465000D02*\nG01X-3065000Y1465000D01*\nG01X-3065000Y1735000D01*\nG01X-3335000Y1735000D01*\nG01X-3335000Y1465000D01*\nG37*\n'
    window = next(block for block in re.findall(r'G36\*.*?G37\*', paste, re.S)
                  if 'X-3335000Y1585000' in block and 'X-3215000Y1465000' in block)
    cases = {
        'current_export_passes': all(item['passed'] for item in baseline.values()) and u6['passed'],
        'old_central_block_rejected': not qualify_u2_layers(paste.replace('M02*', old_block + 'M02*'), mask)['u2_qfn28_paste_geometry']['passed'],
        'missing_window_rejected': not qualify_u2_layers(paste.replace(window, '', 1), mask)['u2_qfn28_paste_geometry']['passed'],
        'duplicate_window_rejected': not qualify_u2_layers(paste.replace('M02*', window + '\nM02*'), mask)['u2_qfn28_paste_geometry']['passed'],
        'undersize_mask_rejected': not qualify_u2_layers(paste, re.sub(r'(%ADD\d+RoundRect,)0\.12X-0\.475X0\.15X0\.475X0\.15', r'\g<1>0.06X-0.475X0.15X0.475X0.15', mask))['u2_qfn28_nsmd_geometry']['passed'],
        'u6_missing_windows_rejected': not qualify_u6_paste(re.sub(r'G36\*.*?G37\*', '', paste, flags=re.S))['passed']
    }
    result = {'passed': all(cases.values()), 'fixtures': cases, 'checks': {**baseline, 'u6_wson8_paste_geometry': u6},
              'scope': 'Current EasyEDA QFN28/WSON8 rectangular paste regions and QFN28 RoundRect mask flashes; physical stencil and human review pending'}
    Path('reports/u2-manufacturing-guard.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'passed': result['passed'], 'fixtures': cases}, indent=2))
    raise SystemExit(not result['passed'])


if __name__ == '__main__':
    self_test()

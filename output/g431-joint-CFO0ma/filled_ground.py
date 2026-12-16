import math

from shapely.geometry import Polygon


def fill_ring(source):
    scale = .254
    points = [tuple(value*scale for value in source[:2])]
    index = 2
    while index < len(source):
        operation = source[index]
        if operation == 'L':
            index += 1
            continue
        if operation != 'ARC':
            points.append(tuple(value*scale for value in source[index:index+2]))
            index += 2
            continue
        angle = math.radians(source[index+1])
        finish = tuple(value*scale for value in source[index+2:index+4])
        start_x, start_y = points[-1]
        delta_x, delta_y = finish[0]-start_x, finish[1]-start_y
        if abs(angle) > 1e-6 and math.hypot(delta_x,delta_y)>1e-6:
            offset = .5 / math.tan(angle / 2)
            center_x = (start_x+finish[0])/2 - delta_y*offset
            center_y = (start_y+finish[1])/2 + delta_x*offset
            radius = math.hypot(start_x-center_x,start_y-center_y)
            start_angle = math.atan2(start_y-center_y,start_x-center_x)
            steps = max(2,math.ceil(abs(angle)/.05))
            for step in range(1,steps):
                direction = start_angle+angle*step/steps
                points.append((center_x+radius*math.cos(direction),center_y+radius*math.sin(direction)))
        points.append(finish)
        index += 4
    return Polygon(points) if len(set(points))>=3 else Polygon()


def polygons(shape):
    if shape.geom_type == 'Polygon' and not shape.is_empty:
        yield shape
    elif hasattr(shape,'geoms'):
        for member in shape.geoms:
            yield from polygons(member)

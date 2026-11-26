"""Independent feasibility and cost verification; does not import the solver."""
import math
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET


def read_customers(filename):
    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(filename) as archive:
        root = ET.fromstring(archive.read('xl/worksheets/sheet1.xml'))
    data = {}
    for row in root.findall('s:sheetData/s:row', ns)[1:]:
        cells = {}
        for cell in row.findall('s:c', ns):
            value = cell.find('s:v', ns)
            if value is not None:
                cells[''.join(c for c in cell.get('r') if c.isalpha())] = float(value.text)
        data[int(cells['A'])] = (cells['B'], cells['C'], cells['D'])
    return data


def verify(customers, routes):
    if not routes or any(not route for route in routes):
        raise ValueError('Empty solution or route')
    visits = [c for route in routes for c in route]
    counts = Counter(visits)
    if set(counts) != set(customers) or any(n != 1 for n in counts.values()):
        raise ValueError('Customers missing, repeated or out of range')
    coordinates = {0: (30.5, 15.5), **{c: v[:2] for c, v in customers.items()}}
    details = []
    for route in routes:
        load = sum(customers[c][2] for c in route)
        if load > 300:
            raise ValueError('Capacity exceeded')
        points = [0] + route + [0]
        # Integer thousandths: truncate each edge before summing.
        distance_units = sum(math.floor(math.hypot(
            coordinates[a][0] - coordinates[b][0],
            coordinates[a][1] - coordinates[b][1]) * 1000)
            for a, b in zip(points, points[1:]))
        details.append({'route': route, 'load': load, 'distance': distance_units / 1000,
                        'distance_units': distance_units})
    fixed = sum(100 + 50 * offset for offset in range(max(0, len(routes) - 10)))
    distance_units = sum(row['distance_units'] for row in details)
    demand = sum(v[2] for v in customers.values())
    return {'valid': True, 'customers': len(visits), 'vehicles': len(routes),
            'total_demand': demand, 'vehicle_lower_bound': math.ceil(demand / 300),
            'distance': distance_units / 1000, 'fixed_cost': fixed,
            'objective': distance_units / 1000 + fixed, 'details': details}

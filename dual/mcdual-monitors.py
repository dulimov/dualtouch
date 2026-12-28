#!/usr/bin/env python3
"""Логические мониторы Mutter для Dual Minecraft Touch.

Единственный источник истины — Gio/GetCurrentState (как в bc250-touch-proxy).
Любая ошибка = fail-closed: код возврата 1 и сообщение, без «угадывания».

Вывод (по одному монитору, сортировка по y, затем x):
    <x> <y> <connector> <primary:0|1>

--sizes печатает "<x> <y> <logical_w> <logical_h> <connector> <primary>", где
логический размер получен из текущего режима монитора и его scale.
--self-test проверяет чистые функции разбора на подставном состоянии Gio
(синтетическая двухмониторная фикстура).
"""
import sys

DBUS_NAME = 'org.gnome.Mutter.DisplayConfig'
DBUS_PATH = '/org/gnome/Mutter/DisplayConfig'
DBUS_IFACE = 'org.gnome.Mutter.DisplayConfig'


def _current_mode_size(physical_monitor):
    """Размер текущего режима физического монитора: (w, h) или (0, 0)."""
    for mode in physical_monitor[1]:
        props = mode[6] if len(mode) > 6 else {}
        if props.get('is-current'):
            return int(mode[1]), int(mode[2])
    return 0, 0


def sizes_from_state(state):
    """(x, y, logical_w, logical_h, connector, primary) по логическим мониторам.

    Логический размер = физический текущий режим / scale логического монитора
    (на BC-250: 2560x1600 / 1.3333 = 1920x1200). Трансформация 90/270 меняет
    местами ширину и высоту.
    """
    physical = {}
    for mon in state[1]:
        physical[mon[0][0]] = mon

    rows = []
    for entry in state[2]:
        x, y, scale, transform, primary, monitors, _props = entry
        connector = monitors[0][0] if monitors else '?'
        width, height = _current_mode_size(physical.get(connector))
        if width <= 0 or scale <= 0:
            continue
        logical_w = int(round(width / float(scale)))
        logical_h = int(round(height / float(scale)))
        if int(transform) in (1, 3):
            logical_w, logical_h = logical_h, logical_w
        rows.append((int(y), int(x), logical_w, logical_h, connector, 1 if primary else 0))
    rows.sort()
    if not rows:
        raise ValueError('Mutter не вернул ни одного логического монитора с размером')
    return rows


def monitors_from_state(state):
    """state — результат GVariant.unpack() для GetCurrentState.

    (serial, [physical], [logical], props). Логический монитор:
    (x, y, scale, transform, primary, [(connector, vendor, product, serial)], props)
    """
    logical = state[2]
    rows = []
    for entry in logical:
        x, y, _scale, _transform, primary, monitors, _props = entry
        connector = monitors[0][0] if monitors else '?'
        rows.append((int(y), int(x), connector, 1 if primary else 0))
    rows.sort()
    if not rows:
        raise ValueError('Mutter не вернул ни одного логического монитора')
    origins = [(x, y) for y, x, _c, _p in rows]
    if len(set(origins)) != len(origins):
        raise ValueError('дубликаты origin в раскладке: %r' % (origins,))
    return rows


def collect():
    import gi
    gi.require_version('Gio', '2.0')
    from gi.repository import Gio

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    res = bus.call_sync(DBUS_NAME, DBUS_PATH, DBUS_IFACE, 'GetCurrentState',
                        None, None, 0, -1, None)
    return monitors_from_state(res.unpack())


def selftest():
    def state(logical):
        return (4, [], logical, {'layout-mode': 1})

    def mon(x, y, primary, conn):
        return (x, y, 1.3333333730697632, 0, primary,
                [(conn, 'SYNTHETIC', 'TEST-MONITOR', '0x00000000')], {})

    live = state([mon(0, 0, True, 'DP-4'), mon(0, 1200, False, 'DP-5')])
    assert monitors_from_state(live) == [(0, 0, 'DP-4', 1), (1200, 0, 'DP-5', 0)]

    swapped = state([mon(0, 1200, False, 'DP-5'), mon(0, 0, True, 'DP-4')])
    assert monitors_from_state(swapped) == [(0, 0, 'DP-4', 1), (1200, 0, 'DP-5', 0)]

    single = state([mon(0, 0, True, 'DP-4')])
    assert monitors_from_state(single) == [(0, 0, 'DP-4', 1)]

    for bad, why in (
        (state([]), 'пустая раскладка'),
        (state([mon(0, 0, True, 'DP-4'), mon(0, 0, False, 'DP-5')]), 'дубликат origin'),
    ):
        try:
            monitors_from_state(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('не отвергнуто: %s' % why)
    def full_state(logical, physical):
        return (4, physical, logical, {'layout-mode': 1})

    def phys(conn, w, h):
        return ((conn, 'SYNTHETIC', 'TEST-MONITOR', '0x00000000'),
                [('%dx%d@60.0' % (w, h), w, h, 60.0, 1.3333333730697632, [1.0, 1.3333333730697632],
                  {'is-current': True, 'is-preferred': True}),
                 ('1024x768@60.0', 1024, 768, 60.0, 1.0, [1.0], {})],
                {})

    both = full_state([mon(0, 0, True, 'DP-4'), mon(0, 1200, False, 'DP-5')],
                      [phys('DP-4', 2560, 1600), phys('DP-5', 2560, 1600)])
    got = sizes_from_state(both)
    assert got == [(0, 0, 1920, 1200, 'DP-4', 1), (1200, 0, 1920, 1200, 'DP-5', 0)], got
    print('selftest OK')


def collect_sizes():
    import gi
    gi.require_version('Gio', '2.0')
    from gi.repository import Gio

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    res = bus.call_sync(DBUS_NAME, DBUS_PATH, DBUS_IFACE, 'GetCurrentState',
                        None, None, 0, -1, None)
    return sizes_from_state(res.unpack())


def main(argv):
    if '--self-test' in argv:
        selftest()
        return 0
    want_sizes = '--sizes' in argv
    try:
        if want_sizes:
            for y, x, w, h, connector, primary in collect_sizes():
                print(x, y, w, h, connector, primary)
            return 0
        rows = collect()
    except Exception as exc:  # fail-closed: никаких догадок о раскладке
        print('mcdual: не удалось получить раскладку Mutter: %s' % exc, file=sys.stderr)
        return 1
    for y, x, connector, primary in rows:
        print(x, y, connector, primary)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

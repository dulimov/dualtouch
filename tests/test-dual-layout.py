#!/usr/bin/env python3
"""Unit-тесты раскладки профилей minetouch-dual (без живой сессии).

Проверяют ровно то, что защищает данные:
  * Player1 — symlink РОВНО на канонический профиль (не копия, не merge);
  * Player2 — собственный физический каталог, другой inode/realpath;
  * lib/x86_64/*.so резолвятся под общим read-only game/, broken = ошибка;
  * проверка ничего не создаёт и не меняет.
"""
import importlib.util
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, '..', 'dual', 'mcdual_layout.py')
if not os.path.exists(MODULE):  # установленный minetouch-dual: скрипты лежат прямо в корне
    MODULE = os.path.join(HERE, '..', 'mcdual_layout.py')


def load():
    spec = importlib.util.spec_from_file_location('mcdual_layout', MODULE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tree_state(root):
    rows = []
    for base, dirs, files in os.walk(root):
        for name in sorted(dirs + files):
            path = os.path.join(base, name)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                rows.append('%s L %s' % (rel, os.readlink(path)))
            else:
                st = os.lstat(path)
                rows.append('%s %s %s %s' % (rel, st.st_ino, st.st_size, st.st_mtime_ns))
    return sorted(rows)


def build_fixture(tmp, layout):
    mt = os.path.join(tmp, 'minetouch')
    base = os.path.join(tmp, 'minetouch-dual')
    game = os.path.join(mt, 'game')
    canonical = os.path.join(mt, 'xdg-share', 'mcpelauncher')
    os.makedirs(os.path.join(game, 'lib', 'x86_64'))
    os.makedirs(os.path.join(canonical, 'minecraftpe'))
    os.makedirs(os.path.join(canonical, 'lib', 'x86_64'))
    with open(os.path.join(game, 'lib', 'x86_64', 'libminecraftpe.so'), 'wb') as fh:
        fh.write(b'\x7fELF fake')
    open(os.path.join(canonical, 'minecraftpe', 'world.marker'), 'w').write('canonical')
    os.symlink(os.path.join(game, 'lib', 'x86_64', 'libminecraftpe.so'),
               os.path.join(canonical, 'lib', 'x86_64', 'libminecraftpe.so'))
    p1 = os.path.join(base, 'player1', 'data')
    p2profile = os.path.join(base, 'player2', 'data', 'mcpelauncher')
    os.makedirs(p1)
    os.makedirs(os.path.join(p2profile, 'minecraftpe'))
    os.makedirs(os.path.join(p2profile, 'lib', 'x86_64'))
    os.symlink(os.path.join(game, 'lib', 'x86_64', 'libminecraftpe.so'),
               os.path.join(p2profile, 'lib', 'x86_64', 'libminecraftpe.so'))
    open(os.path.join(p2profile, 'minecraftpe', 'world.marker'), 'w').write('player2')
    if layout == 'ok':
        os.symlink(canonical, os.path.join(p1, 'mcpelauncher'))
    elif layout == 'p1-dir':
        os.makedirs(os.path.join(p1, 'mcpelauncher'))
    elif layout == 'p1-wrong':
        other = os.path.join(tmp, 'other-profile')
        os.makedirs(other)
        os.symlink(other, os.path.join(p1, 'mcpelauncher'))
    elif layout == 'p2-link':
        os.symlink(canonical, os.path.join(base, 'player2', 'data', 'mcpelauncher') + '.link')
        shutil.rmtree(p2profile)
        os.symlink(canonical, p2profile)
    elif layout == 'broken-lib':
        os.unlink(os.path.join(p2profile, 'lib', 'x86_64', 'libminecraftpe.so'))
        os.symlink('/nonexistent/libmissing.so',
                   os.path.join(p2profile, 'lib', 'x86_64', 'libminecraftpe.so'))
    elif layout == 'foreign-lib':
        os.unlink(os.path.join(p2profile, 'lib', 'x86_64', 'libminecraftpe.so'))
        foreign = os.path.join(tmp, 'foreign.so')
        open(foreign, 'w').write('x')
        os.symlink(foreign, os.path.join(p2profile, 'lib', 'x86_64', 'libminecraftpe.so'))
    return mt, base, game, canonical, p1, p2profile


def main():
    mod = load()
    fails = 0

    def check(cond, label):
        nonlocal fails
        if cond:
            print('PASS: %s' % label)
        else:
            print('FAIL: %s' % label)
            fails += 1

    # 1. Корректная раскладка: symlink ровно в canonical, P2 отдельный.
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'ok')
        before = tree_state(tmp)
        errors, warnings, facts = mod.validate(base, mt, game)
        after = tree_state(tmp)
        check(not errors, 'ok-layout: ошибок нет (%s)' % ('; '.join(errors) or 'ok'))
        check(os.path.realpath(p1 + '/mcpelauncher') == os.path.realpath(canonical),
              'player1 realpath == canonical')
        check(os.stat(p1 + '/mcpelauncher').st_ino == os.stat(canonical).st_ino,
              'player1 делит inode с canonical (symlink)')
        check(os.path.realpath(p2) != os.path.realpath(canonical),
              'player2 realpath != canonical')
        check(os.stat(p2).st_ino != os.stat(canonical).st_ino,
              'player2 отдельный inode')
        check(before == after, 'validate не создаёт и не меняет файлы')

    # 2. Player1 физический каталог -> отказ (никакого merge).
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'p1-dir')
        errors, _w, _f = mod.validate(base, mt, game)
        check(any('ФИЗИЧЕСКИЙ' in e for e in errors),
              'p1-dir: физический каталог отклонён')

    # 3. Player1 symlink в другое место -> отказ.
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'p1-wrong')
        errors, _w, _f = mod.validate(base, mt, game)
        check(any('не в canonical' in e for e in errors),
              'p1-wrong: symlink не в canonical отклонён')

    # 4. Player2 symlink на canonical -> отказ (merge/зависимость).
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'p2-link')
        errors, _w, _f = mod.validate(base, mt, game)
        check(any('player2' in e and 'symlink' in e for e in errors),
              'p2-link: symlink player2 отклонён')

    # 5. Broken symlink в lib -> ошибка.
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'broken-lib')
        errors, _w, _f = mod.validate(base, mt, game)
        check(any('broken symlink' in e for e in errors),
              'broken-lib: broken symlink найден')

    # 6. Ссылка на .so вне game/ -> ошибка.
    with tempfile.TemporaryDirectory() as tmp:
        mt, base, game, canonical, p1, p2 = build_fixture(tmp, 'foreign-lib')
        errors, _w, _f = mod.validate(base, mt, game)
        check(any('вне game/' in e for e in errors),
              'foreign-lib: ссылка вне game отклонена')

    print()
    print('ИТОГ: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
    return 0 if fails == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

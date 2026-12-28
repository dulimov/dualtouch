#!/usr/bin/env python3
"""Проверка раскладки профилей minetouch-dual (без записи).

Инварианты:
  * canonical — реальный каталог профиля основного minetouch;
  * player1/data/mcpelauncher — СИМЛИНК ровно на canonical (не копия, не merge);
  * player2/data/mcpelauncher — собственный физический каталог, другой inode;
  * все symlink'и lib/x86_64/*.so резолвятся под общим read-only game/.

Ошибки печатаются как "ERROR: ..." (код 1), предупреждения — "WARN: ...".
Используется лаунчером (fail-closed), менеджером и тестами.
"""
import argparse
import os
import sys

LIB_REL = os.path.join('lib', 'x86_64')
GAME_LIB_REL = os.path.join('lib', 'x86_64')


def canonical_profile(mt_home):
    return os.path.join(mt_home, 'xdg-share', 'mcpelauncher')


def player_dir(base, player):
    return os.path.join(base, 'player%s' % player)


def player_profile(base, player):
    return os.path.join(player_dir(base, player), 'data', 'mcpelauncher')


def _real(path):
    return os.path.realpath(path)


def inspect_lib_dir(profile, game):
    """Возвращает (errors, warnings) по симлинкам lib/x86_64 профиля."""
    errors, warnings = [], []
    libdir = os.path.join(profile, LIB_REL)
    game_lib = _real(os.path.join(game, GAME_LIB_REL))
    if not os.path.isdir(libdir):
        warnings.append('нет каталога %s (клиент может не найти .so)' % libdir)
        return errors, warnings
    for name in sorted(os.listdir(libdir)):
        path = os.path.join(libdir, name)
        if not os.path.islink(path):
            continue
        if not os.path.exists(path):
            errors.append('broken symlink: %s -> %s' % (path, os.readlink(path)))
            continue
        target = _real(path)
        base = os.path.commonpath([target, game_lib]) if target.startswith(game_lib) else ''
        if base != game_lib:
            errors.append('symlink вне game/: %s -> %s' % (path, target))
    return errors, warnings


def validate(base, mt_home, game, check_libs=True):
    """Возвращает (errors, warnings, facts). Ничего не создаёт и не меняет."""
    errors, warnings, facts = [], [], {}
    canonical = canonical_profile(mt_home)
    p1 = player_profile(base, 1)
    p2 = player_profile(base, 2)

    facts['canonical'] = canonical
    facts['player1_profile'] = p1
    facts['player2_profile'] = p2
    facts['canonical_realpath'] = _real(canonical)

    if not os.path.isdir(canonical):
        errors.append('нет канонического профиля %s' % canonical)
    if os.path.islink(canonical):
        errors.append('канонический профиль сам является symlink: %s' % canonical)

    # --- player1: symlink на canonical ---
    p1_data = os.path.dirname(p1)
    if not os.path.isdir(p1_data):
        errors.append('нет каталога данных player1: %s' % p1_data)
    if os.path.islink(p1):
        target = _real(p1)
        facts['player1_realpath'] = target
        if target != _real(canonical):
            errors.append('player1 symlink ведёт не в canonical: %s -> %s' % (p1, target))
        missing = [p for p in (p1, os.path.join(p1, 'minecraftpe')) if not os.path.exists(p)]
        for p in missing:
            errors.append('player1 symlink не резолвится: %s' % p)
    elif os.path.isdir(p1):
        errors.append(
            'player1/data/mcpelauncher — ФИЗИЧЕСКИЙ каталог, а не symlink: %s\n'
            '  refuse: миграция должна перенести его в player1/temp и создать symlink '
            'на %s' % (p1, canonical))
    else:
        errors.append('player1 профиль отсутствует или не symlink/каталог: %s' % p1)

    if os.path.isdir(canonical) and os.path.exists(p1):
        try:
            if os.stat(p1).st_ino == os.stat(canonical).st_ino:
                facts['player1_inode_shared'] = True
        except OSError:
            pass

    # --- player2: отдельный физический каталог ---
    p2_data = os.path.dirname(p2)
    if not os.path.isdir(p2_data):
        errors.append('нет каталога данных player2: %s' % p2_data)
    if os.path.islink(p2):
        errors.append('player2/data/mcpelauncher — symlink (%s), требуется физический каталог'
                      % os.readlink(p2))
    elif not os.path.isdir(p2):
        errors.append('player2 профиль отсутствует: %s' % p2)
    else:
        facts['player2_realpath'] = _real(p2)
        if _real(p2) == _real(canonical):
            errors.append('player2 и canonical — один и тот же каталог (merge запрещён)')
        try:
            if os.stat(p2).st_ino == os.stat(canonical).st_ino:
                errors.append('player2 и canonical имеют один inode (merge запрещён)')
        except OSError:
            pass

    # --- общие игровые ресурсы ---
    libpe = os.path.join(game, GAME_LIB_REL, 'libminecraftpe.so')
    if not os.path.isfile(libpe):
        errors.append('нет игровых ресурсов: %s' % libpe)

    if check_libs:
        for label, profile, must_exist in (('canonical', canonical, True),
                                           ('player1', p1, True),
                                           ('player2', p2, False)):
            if not os.path.isdir(profile):
                continue
            e, w = inspect_lib_dir(profile, game)
            errors.extend('%s: %s' % (label, x) for x in e)
            warnings.extend('%s: %s' % (label, x) for x in w)
    return errors, warnings, facts


def main(argv=None):
    ap = argparse.ArgumentParser(description='проверка раскладки профилей minetouch-dual')
    ap.add_argument('--base', required=True)
    ap.add_argument('--mt-home', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--no-libs', action='store_true')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args(argv)
    errors, warnings, facts = validate(args.base, args.mt_home, args.game,
                                       check_libs=not args.no_libs)
    if not args.quiet:
        for key in ('canonical', 'player1_profile', 'player2_profile'):
            print('%s=%s' % (key.upper(), facts.get(key, '')))
        print('PLAYER1_REALPATH=%s' % facts.get('player1_realpath', ''))
        print('PLAYER2_REALPATH=%s' % facts.get('player2_realpath', ''))
        for w in warnings:
            print('WARN: %s' % w, file=sys.stderr)
        for e in errors:
            print('ERROR: %s' % e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())

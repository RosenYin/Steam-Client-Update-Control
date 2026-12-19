#!/usr/bin/env python3
"""Manage Steam client bootstrapper preferences for the current Linux user."""

import argparse
import fcntl
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

TITLE = 'Steam Client Update Control'
FLAGS = {b'BootStrapperInhibitAll': b'enable', b'BootStrapperForceSelfUpdate': b'disable'}
KEYS = {key.lower(): key for key in FLAGS}
BOM = b'\xef\xbb\xbf'


def tr(en, zh):
    lang = os.getenv('LC_ALL') or os.getenv('LC_MESSAGES') or os.getenv('LANG', '')
    return zh if lang.lower().startswith('zh') else en


def steam_dir():
    override = os.getenv('STEAM_DIR')
    home = Path.home()
    paths = [Path(override).expanduser()] if override else [
        home / '.local/share/Steam', home / '.steam/steam', home / '.steam/root',
        home / '.steam/debian-installation',
    ]
    roots = {p.resolve() for p in paths if p.is_dir()}
    if len(roots) != 1:
        raise ValueError(tr('Cannot identify a single Steam directory. Start Steam once or set STEAM_DIR.',
                            '无法确定唯一的 Steam 目录。请先运行一次 Steam，或指定 STEAM_DIR。'))
    return roots.pop()


def config_path(root):
    files = [root / name for name in ('steam.cfg', 'Steam.cfg') if os.path.lexists(root / name)]
    if len(files) > 1:
        raise ValueError(tr('Both steam.cfg and Steam.cfg exist. Resolve the duplicate first.',
                            '同时存在 steam.cfg 和 Steam.cfg，请先确认要保留的文件。'))
    return files[0] if files else root / 'steam.cfg'


def read_config(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(tr('Refusing a link or non-regular configuration file: ',
                            '拒绝操作符号链接、硬链接或非普通配置文件：') + str(path))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        data = stream.read()
    if b'\0' in data:
        raise ValueError(tr('Not a plain text configuration: ', '配置不是普通文本：') + str(path))
    return data, info


def parse(data):
    """Keep unrelated lines byte-for-byte. Never guess at conflicting user values."""
    prefix = BOM if data.startswith(BOM) else b''
    other = []
    found = set()
    for line in data[len(prefix):].splitlines(keepends=True):
        key, _, value = line.partition(b'=')
        name = KEYS.get(key.strip().lower())
        if not name:
            other.append(line)
        elif value.strip().lower() != FLAGS[name]:
            raise ValueError(tr('Conflicting setting; review this key manually: ',
                                '已有不同的设置，请手动核对：') + name.decode())
        else:
            found.add(name)
    return prefix, found, b''.join(other)


def write_config(path, new, original, info):
    if info and (info.st_uid != os.geteuid() or not os.access(path, os.W_OK)):
        raise PermissionError(tr('Not owned or writable by this user: ', '当前用户不是文件所有者或不可写：') + str(path))
    # Never truncate the original. Stage on the same filesystem, then replace.
    with tempfile.TemporaryDirectory(dir=path.parent, prefix='.steam-cfg-') as tmp:
        staged = Path(tmp) / path.name
        if new is not None:
            staged.write_bytes(new)
            staged.chmod(info.st_mode & 0o777 if info else 0o600)
        if config_path(path.parent) != path or read_config(path)[0] != original:
            raise ValueError(tr('Configuration changed. Retry.', '配置已被其他程序更改，请重试。'))
        if new is None:
            path.unlink()
        elif original is None:
            os.link(staged, path)  # Fail rather than overwrite a newly appeared file.
        else:
            staged.replace(path)
    if read_config(path)[0] != new:
        raise OSError(tr('Could not verify steam.cfg after saving.', '保存后核对配置失败。'))


def result_message(action, path, found, changed):
    if action == 'block' and changed:
        state = tr('Update pause settings saved', '已成功写入暂停更新配置')
        note = tr('Fully exit and restart Steam, then manually confirm that client updates are paused.',
                  '请完全退出并重新启动 Steam 客户端，然后手动确认更新限制是否生效。')
    elif action == 'unblock' and changed:
        state = tr('Update pause settings removed', '已成功移除暂停更新配置')
        note = tr('Fully exit and restart Steam, then manually confirm that client updates work again.',
                  '请完全退出并重新启动 Steam 客户端，然后手动确认更新功能是否恢复正常。')
    else:
        if action == 'block':
            state = tr('Pause flags already present. No changes made.', '暂停更新配置已存在，无需更改。')
        elif action == 'unblock':
            state = tr('No pause flags to remove. No changes made.', '未设置暂停更新，无需更改。')
        elif len(found) == len(FLAGS):
            state = tr('Pause flags present', '已设置暂停更新')
        elif found:
            state = tr('Partial configuration', '仅有部分暂停配置')
        else:
            state = tr('No pause flags', '未设置暂停更新')
        note = tr('This status reflects only the configuration file. Manually verify how Steam handles updates.',
                  '当前状态仅反映配置文件中的设置，实际更新行为需手动确认。')
    return f'{state}\n{path}\n\n{note}'


def control(action):
    root = steam_dir()
    # Serialize actions across CLI and desktop launches without a persistent lock file.
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = config_path(root)
        original, info = read_config(path)
        data = original or b''
        prefix, found, other = parse(data)
        new = original
        if action == 'block' and len(found) != len(FLAGS):
            nl = b'\r\n' if b'\r\n' in data else b'\n'
            # Prepend missing lines so even a missing final newline is preserved.
            added = b''.join(k + b'=' + v + nl for k, v in FLAGS.items() if k not in found)
            new = prefix + added + data[len(prefix):]
        elif action == 'unblock' and found:
            new = prefix + other if other else None
        changed = new != original
        if changed:
            write_config(path, new, original, info)
        return result_message(action, path, found, changed)
    finally:
        os.close(fd)


def dialog(kind, text, *options):
    return subprocess.run(['zenity', '--' + kind, '--title=' + TITLE, '--no-markup',
                           '--width=500', '--text=' + text, *options],
                          stdout=subprocess.PIPE, text=True)


def gui():
    while True:
        menu = dialog('list', tr('Steam client only. Exit Steam before making changes.',
                                 '只管理 Steam 客户端。更改配置前请完全退出 Steam。'),
                      '--radiolist', '--height=330', '--hide-header', '--column=Select', '--column=ID',
                      '--column=Action', '--hide-column=2', '--print-column=2',
                      'TRUE', 'status', tr('Check configuration', '查看配置状态'),
                      'FALSE', 'block', tr('Pause client updates', '暂停客户端更新'),
                      'FALSE', 'unblock', tr('Allow client updates', '恢复客户端更新'),
                      'FALSE', 'info', tr('About', '关于'))
        action = menu.stdout.strip()
        if menu.returncode or not action:
            return 0 if menu.returncode in (0, 1) else 1
        if action == 'info':
            dialog('info', tr('Only two Steam client preferences in steam.cfg are managed. '
                              'Steam may ignore them. Pausing can delay security fixes.',
                              '仅管理 steam.cfg 里的两项客户端更新配置。Steam 可能忽略它们，暂停更新也会延迟安全修复。'))
            continue
        if action not in ('status', 'block', 'unblock'):
            return 1
        try:
            message = control(action)
        except (OSError, ValueError) as error:
            dialog('error', str(error))
        else:
            dialog('info', message)


def main():
    parser = argparse.ArgumentParser(prog='steam-client-update-control', description=TITLE)
    parser.add_argument('--gui', action='store_true', help='open the Zenity menu')
    parser.add_argument('action', nargs='?', choices=('status', 'block', 'unblock', 'enable', 'disable'),
                        help='default: status; enable/disable refer to the block, not updates')
    args = parser.parse_args()
    if args.gui and args.action:
        parser.error('--gui does not take an action')
    try:
        if os.geteuid() == 0:
            raise ValueError(tr('Run as your regular Steam user, not root.', '请使用运行 Steam 的普通用户，不要使用 root。'))
        if args.gui:
            return gui()
        action = {'enable': 'block', 'disable': 'unblock'}.get(args.action, args.action or 'status')
        print(control(action))
        return 0
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

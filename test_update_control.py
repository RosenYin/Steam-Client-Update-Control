"""End-to-end tests using disposable user homes, never a real Steam directory."""
import base64
import os
from pathlib import Path
import shlex
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
CLI = ROOT / 'steam-client-update-control.sh'
GUI = ROOT / 'steam-client-update-gui.sh'
LAUNCHER = ROOT / 'SteamClientUpdateControl.desktop'
FLAGS = b'BootStrapperInhibitAll=enable\nBootStrapperForceSelfUpdate=disable\n'


@unittest.skipIf(os.geteuid() == 0, 'Run as the regular Steam user')
class ControlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='Steam test ')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.steam = self.home / '.local/share/Steam'
        self.steam.mkdir(parents=True)
        self.cfg = self.steam / 'steam.cfg'
        self.env = {'HOME': str(self.home), 'PATH': f'{self.home}:/usr/bin:/bin', 'LANG': 'C.UTF-8'}

    def run_tool(self, *args, success=True, program=(CLI,)):
        result = subprocess.run([*program, *args], cwd=self.home, env=self.env,
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode == 0, success, result)
        return result

    def test_status_and_repeated_actions(self):
        self.assertIn('No pause flags', self.run_tool('status').stdout)
        self.run_tool('unblock')
        self.assertFalse(self.cfg.exists())
        self.run_tool('enable')
        self.assertEqual(self.cfg.read_bytes(), FLAGS)
        self.assertIn('Pause flags present', self.run_tool('status').stdout)
        old = self.cfg.stat()
        self.run_tool('block')
        self.assertEqual(self.cfg.stat().st_ino, old.st_ino)
        self.run_tool('disable')
        self.run_tool('unblock')
        self.assertEqual(list(self.steam.iterdir()), [])

    def test_localized_result_messages(self):
        for lang, status_note, restart, unchanged, paused, resumed in [
            ('C.UTF-8', 'Manually verify', 'restart Steam', 'No changes made',
             'manually confirm that client updates are paused', 'manually confirm that client updates work again'),
            ('zh_CN.UTF-8', '实际更新行为需手动确认', '重新启动 Steam', '无需更改',
             '手动确认更新限制是否生效', '手动确认更新功能是否恢复正常'),
        ]:
            self.env['LANG'] = lang
            for action, expected in [('block', paused), ('unblock', resumed)]:
                with self.subTest(lang=lang, action=action):
                    result = self.run_tool(action).stdout
                    self.assertIn(restart, result)
                    self.assertIn(expected, result)
                    repeated = self.run_tool(action).stdout
                    self.assertIn(unchanged, repeated)
                    status = self.run_tool('status').stdout
                    self.assertNotIn(unchanged, status)
                    for message in (repeated, status):
                        self.assertIn(status_note, message)
                        self.assertNotIn(restart, message)

    def test_preserves_unrelated_bytes_and_permissions(self):
        before = b'\xef\xbb\xbf# BootStrapperInhibitAll=enable\r\n\r\nOther=\xff\r\nLast=keep'
        self.cfg.write_bytes(before)
        self.cfg.chmod(0o640)
        self.run_tool('block')
        self.assertEqual(self.cfg.read_bytes(), before[:3] + FLAGS.replace(b'\n', b'\r\n') + before[3:])
        self.run_tool('unblock')
        self.assertEqual(self.cfg.read_bytes(), before)
        self.assertEqual(stat.S_IMODE(self.cfg.stat().st_mode), 0o640)

    def test_partial_and_legacy(self):
        legacy = self.steam / 'Steam.cfg'
        legacy.write_bytes(b'  bootstrapperinhibitall = ENABLE\nOther=keep\n')
        self.assertIn('Partial', self.run_tool('status').stdout)
        self.run_tool('block')
        self.assertFalse(self.cfg.exists())
        self.assertEqual(legacy.read_bytes().lower().count(b'bootstrapperinhibitall'), 1)
        self.run_tool('unblock')
        self.assertEqual(legacy.read_bytes(), b'Other=keep\n')

    def test_refuses_conflicting_keys_and_duplicate_files(self):
        for before in (b'BootStrapperInhibitAll=disable\n', b'\0Binary',
                       FLAGS + b'BootStrapperForceSelfUpdate=enable\n'):
            self.cfg.write_bytes(before)
            for action in ('block', 'unblock'):
                self.run_tool(action, success=False)
                self.assertEqual(self.cfg.read_bytes(), before)
        self.cfg.write_bytes(FLAGS)
        (self.steam / 'Steam.cfg').touch()
        self.run_tool('unblock', success=False)
        self.assertEqual(self.cfg.read_bytes(), FLAGS)

    def test_symlink_hardlink_and_readonly(self):
        target = self.home / 'original'
        target.write_bytes(FLAGS)
        self.cfg.symlink_to(target)
        self.run_tool('unblock', success=False)
        self.assertTrue(self.cfg.is_symlink())
        self.cfg.unlink()
        os.link(target, self.cfg)
        self.run_tool('unblock', success=False)
        self.cfg.unlink()
        self.cfg.write_bytes(FLAGS)
        self.cfg.chmod(0o444)
        self.run_tool('unblock', success=False)
        self.assertEqual(target.read_bytes(), FLAGS)
        self.assertEqual(self.cfg.read_bytes(), FLAGS)

    def test_path_aliases_and_override(self):
        other = self.home / '.steam/root'
        other.parent.mkdir()
        other.symlink_to(self.steam)
        self.run_tool('block')
        self.assertEqual(self.cfg.read_bytes(), FLAGS)
        other.unlink()
        other.mkdir()
        self.run_tool('unblock', success=False)
        self.env['STEAM_DIR'] = str(other)
        self.run_tool('block')
        self.assertEqual((other / 'steam.cfg').read_bytes(), FLAGS)
        self.env['STEAM_DIR'] = str(self.home / 'missing')
        self.run_tool('block', success=False)
        self.assertFalse((self.home / 'missing').exists())

    def test_missing_installation_and_bad_args(self):
        self.run_tool('bad', success=False)
        self.steam.rmdir()
        self.run_tool('block', success=False)
        self.assertFalse(self.steam.exists())

    def test_gui_and_standalone_launcher(self):
        # Feed one menu choice, record the result dialog, then simulate Cancel.
        zenity = self.home / 'zenity'
        zenity.write_text('''#!/bin/bash
case "$1" in
    --list) [[ ! -f "$HOME/dialog" ]] || exit 1; echo "$CHOICE" ;;
    *) printf '%s\\n' "$@" > "$HOME/dialog" ;;
esac
''')
        zenity.chmod(0o700)
        executor = next(x[5:] for x in LAUNCHER.read_text().splitlines() if x.startswith('Exec='))
        desktop = shlex.split(executor)
        payload = executor.split("'")[1]
        self.assertEqual(base64.b64decode(payload), (ROOT / 'steam-client-update-control.py').read_bytes())
        self.env['LANG'] = 'zh_CN.UTF-8'
        log = self.home / 'dialog'
        for program, action, expected in [((GUI,), 'block', '已成功写入暂停更新配置'),
                                          (desktop, 'unblock', '已成功移除暂停更新配置')]:
            self.env['CHOICE'] = action
            self.run_tool(program=program)
            self.assertIn(expected, log.read_text())
            self.assertEqual(self.cfg.exists(), action == 'block')
            log.unlink()
        self.cfg.write_bytes(b'BootStrapperInhibitAll=disable\n')
        self.env['CHOICE'] = 'block'
        self.run_tool(program=desktop)
        self.assertIn('--error', log.read_text())
        self.assertEqual(self.cfg.read_bytes(), b'BootStrapperInhibitAll=disable\n')


if __name__ == '__main__':
    unittest.main()

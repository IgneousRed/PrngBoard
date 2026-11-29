#!/usr/bin/env python3
"""Offline vendoring and PrngBoard-only launcher contracts; no upstream requests."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
FILES = ('scripts/dev', 'scripts/environment-exec.py')


class VendoringTests(unittest.TestCase):
    def test_vendored_bytes_and_modes_match_reviewed_lock(self):
        lock_path = ROOT / 'nix-project-dev.lock.json'
        self.assertTrue(stat.S_ISREG(lock_path.lstat().st_mode))
        lock = json.loads(lock_path.read_text())
        self.assertEqual(set(lock), {'source', 'version', 'revision', 'sha256'})
        self.assertEqual(lock['source'], 'nix-project-dev')
        self.assertRegex(lock['version'], r'\A[0-9]+\.[0-9]+\.[0-9]+\Z')
        self.assertRegex(lock['revision'], r'\A[0-9a-f]{40}\Z')
        self.assertEqual(set(lock['sha256']), set(FILES))
        self.assertFalse((ROOT / 'scripts').is_symlink())
        for name in FILES:
            with self.subTest(path=name):
                path = ROOT / name
                mode = path.lstat().st_mode
                self.assertTrue(stat.S_ISREG(mode))
                self.assertEqual(stat.S_IMODE(mode), 0o755)
                self.assertRegex(lock['sha256'][name], r'\A[0-9a-f]{64}\Z')
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), lock['sha256'][name])


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='prng-board-launcher-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.project = self.directory / 'public source # with spaces'
        for name in ('scripts', 'nix', 'code'):
            (self.project / name).mkdir(parents=True)
        for name in ('dev', 'environment-exec.py', 'retain-nix-environment'):
            shutil.copy2(ROOT / 'scripts' / name, self.project / 'scripts' / name)
        (self.project / 'flake.nix').write_text('{}\n')
        (self.project / 'flake.lock').write_text('{}\n')
        (self.project / 'nix/source-files').write_text('code\n')
        self.environment = self.directory / 'immutable environment'
        (self.environment / 'share').mkdir(parents=True)
        (self.environment / 'share/project-environment.json').write_text(
            json.dumps({'schema': 1, 'variables': {}, 'unset': []}))
        tools = self.directory / 'tools'
        tools.mkdir()
        self.arguments = self.directory / 'nix arguments'
        self.store_arguments = self.directory / 'nix-store arguments'
        nix = tools / 'nix'
        nix.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$TEST_NIX_ARGUMENTS"\nexit 90\n')
        nix.chmod(0o755)
        store = tools / 'nix-store'
        store.write_text('#!/bin/sh\nset -eu\nprintf "%s\\n" "$@" > "$TEST_NIX_STORE_ARGUMENTS"\n'
                         '[ "$1" = --add-root ]\nln -sfn "$5" "$2"\n')
        store.chmod(0o755)
        self.exported = os.environ | {
            'PATH': str(tools) + os.pathsep + os.defpath,
            'TEST_NIX_ARGUMENTS': str(self.arguments),
            'TEST_NIX_STORE_ARGUMENTS': str(self.store_arguments),
        }

    def launch(self, *arguments):
        return subprocess.run([str(self.project / 'scripts/dev'), *arguments],
                              cwd=self.directory, env=self.exported, text=True,
                              capture_output=True, timeout=10)

    def test_project_reserved_inputs_are_rejected_directly_and_when_nested(self):
        for name in ('.private', '.local', '.vendor'):
            with self.subTest(name=name, location='root'):
                (self.project / 'nix/source-files').write_text(name + '\n')
                result = self.launch('unused-command')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.arguments.exists())
            with self.subTest(name=name, location='nested'):
                nested = self.project / 'code' / name
                nested.mkdir()
                (self.project / 'nix/source-files').write_text('code\n')
                result = self.launch('unused-command')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.arguments.exists())
                nested.rmdir()
                self.assertEqual(list((self.project / '.work/nix').glob('stage.*')), [])

    def test_private_instructions_are_rejected_directly_and_when_nested(self):
        for relative, source in (('AGENTS.md', 'AGENTS.md'),
                                 ('code/AGENTS.md', 'code'),
                                 ('nix/AGENTS.md', 'code')):
            with self.subTest(relative=relative):
                instruction = self.project / relative
                instruction.write_text('synthetic private instructions\n')
                self.addCleanup(instruction.unlink, missing_ok=True)
                (self.project / 'nix/source-files').write_text(source + '\n')
                result = self.launch('unused-command')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.arguments.exists())
                self.assertEqual(list((self.project / '.work/nix').glob('stage.*')), [])
                instruction.unlink()

    def test_new_capture_registers_indirect_root_without_replacing_existing_root(self):
        capture = self.directory / 'new capture'
        capture.mkdir()
        link = capture / 'nix-environment'
        command = [str(self.project / 'scripts/retain-nix-environment'), str(link)]
        environment = self.exported | {'PROJECT_NIX_ENVIRONMENT': str(self.environment)}
        result = subprocess.run(command, env=environment, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(link.resolve(), self.environment)
        self.assertEqual(self.store_arguments.read_text().splitlines(),
                         ['--add-root', str(link), '--indirect', '--realise', str(self.environment)])
        result = subprocess.run(command, env=environment, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(link.resolve(), self.environment)

    def test_shell_entry_uses_manifest_shell_or_posix_fallback(self):
        spec = importlib.util.spec_from_file_location('consumer_executor', ROOT / 'scripts/environment-exec.py')
        executor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(executor)
        nix = self.directory / 'tools/nix'
        arguments = ['environment-exec.py', str(self.project), str(self.environment), str(nix)]
        for shell, expected in (('/locked/shell', '/locked/shell'), ('', '/bin/sh')):
            with self.subTest(shell=shell):
                (self.environment / 'share/project-environment.json').write_text(
                    json.dumps({'schema': 1, 'variables': {'SHELL': shell}, 'unset': []}))
                with patch.object(sys, 'argv', arguments), patch.dict(os.environ, {'SHELL': '/ambient/shell'}), \
                     patch.object(executor.os, 'execvpe') as execute, \
                     patch.object(executor.os, 'chdir'), patch.object(executor.signal, 'signal'):
                    executor.main()
                self.assertEqual(execute.call_args.args[:2], (expected, [expected]))


if __name__ == '__main__':
    unittest.main()

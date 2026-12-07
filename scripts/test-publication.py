#!/usr/bin/env python3
"""Synthetic Git fixtures for staged and historical publication boundaries."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('publication', SCRIPTS / 'check-publication.py')
PUBLICATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PUBLICATION)


class PublicationBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='publication-instructions-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.public = self.directory / 'public'
        self.private = self.public / '.private'
        for root in (self.public, self.private):
            root.mkdir(parents=True)
            self.git(root, 'init', '--quiet', '--initial-branch=main')
        (self.public / 'scripts').mkdir()
        (self.public / 'scripts/publication-deny.sha256').write_text('')

    def git(self, root, *arguments, data=None):
        result = subprocess.run(['git', '-C', str(root), *arguments], input=data,
                                text=True, capture_output=True, check=True,
                                env=os.environ | {'GIT_AUTHOR_NAME': 'Fixture',
                                    'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
                                    'GIT_COMMITTER_NAME': 'Fixture',
                                    'GIT_COMMITTER_EMAIL': 'fixture@example.invalid'})
        return result.stdout.strip()

    def stage(self, root, path, content='synthetic private instructions\n'):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        self.git(root, 'add', '--', path)

    def commit(self, root, parent=None):
        tree = self.git(root, 'write-tree')
        arguments = ('-p', parent) if parent else ()
        commit = self.git(root, 'commit-tree', tree, *arguments, data='fixture\n')
        self.git(root, 'update-ref', 'refs/heads/main', commit)
        return commit

    def test_public_staging_rejects_root_and_nested_instructions(self):
        for path in ('AGENTS.md', 'lib/AGENTS.md', 'docs/nested/AGENTS.md'):
            with self.subTest(path=path):
                self.stage(self.public, path)
                with self.assertRaisesRegex(SystemExit, 'reserved path: ' + path):
                    PUBLICATION.check(self.public, PUBLICATION.PUBLIC_ROOTS)
                self.git(self.public, 'rm', '--cached', '--', path)

    def test_public_policy_does_not_depend_on_checkout_name(self):
        renamed = self.directory / '.private'
        self.public.rename(renamed)
        content = 'synthetic reclassified content\n'
        (renamed / 'scripts/publication-deny.sha256').write_text(
            hashlib.sha256(content.encode()).hexdigest() + '\n')
        for path, data, message in (
                ('lib/AGENTS.md', 'synthetic instructions\n', 'reserved path'),
                ('README.md', content, 'reclassified staged content')):
            with self.subTest(path=path):
                self.stage(renamed, path, data)
                with self.assertRaisesRegex(SystemExit, message):
                    PUBLICATION.check(renamed, PUBLICATION.PUBLIC_ROOTS)
                self.git(renamed, 'rm', '--cached', '--', path)

    def test_private_policy_does_not_depend_on_checkout_name(self):
        renamed = self.directory / 'private companion'
        self.private.rename(renamed)
        self.stage(renamed, 'instructions/AGENTS.md', 'Policy: refs/t3/*\n')
        PUBLICATION.check(renamed, PUBLICATION.PRIVATE_ROOTS)
        self.stage(renamed, 'instructions/AGENTS.md', 'refs/t3/checkpoints/synthetic\n')
        with self.assertRaisesRegex(SystemExit, 'machine-only app ref details'):
            PUBLICATION.check(renamed, PUBLICATION.PRIVATE_ROOTS)

    def test_public_staging_rejects_reclassified_record_paths(self):
        for path in ('FSR/results.txt', 'MWC/nested/run.txt'):
            with self.subTest(path=path):
                self.stage(self.public, path, 'new synthetic record, not a denied blob\n')
                with self.assertRaisesRegex(SystemExit, 'reclassified.*path'):
                    PUBLICATION.check(self.public, PUBLICATION.PUBLIC_ROOTS)
                self.git(self.public, 'rm', '--cached', '--', path)

    def test_staging_rejects_unmerged_index_entries(self):
        records = []
        for stage, content in enumerate(('base\n', 'ours\n', 'theirs\n'), start=1):
            oid = self.git(self.public, 'hash-object', '-w', '--stdin', data=content)
            records.append(f'100644 {oid} {stage}\tREADME.md\n')
        self.git(self.public, 'update-index', '--index-info', data=''.join(records))
        with self.assertRaisesRegex(SystemExit, 'unmerged index entry: README.md'):
            PUBLICATION.check(self.public, PUBLICATION.PUBLIC_ROOTS)

    def test_public_history_rejects_removed_nested_instructions(self):
        self.stage(self.public, 'lib/AGENTS.md')
        parent = self.commit(self.public)
        self.git(self.public, 'rm', '--', 'lib/AGENTS.md')
        self.stage(self.public, 'README.md', 'synthetic public documentation\n')
        self.commit(self.public, parent)
        with self.assertRaisesRegex(SystemExit, 'historical path'):
            PUBLICATION.check_history(self.public, False, ['refs/heads/main'])

    def test_private_instruction_copy_is_allowed_in_staging_and_history(self):
        self.stage(self.private, 'instructions/AGENTS.md',
                   'Policy only: never upload `refs/t3/*`.\n')
        PUBLICATION.check(self.private, PUBLICATION.PRIVATE_ROOTS)
        self.commit(self.private)
        PUBLICATION.check_history(self.private, True, ['refs/heads/main'])

    def test_private_instructions_cannot_include_actual_machine_ref_details(self):
        self.stage(self.private, 'instructions/AGENTS.md',
                   'Policy: refs/t3/*; synthetic ref: refs/t3/checkpoints/example\n')
        with self.assertRaisesRegex(SystemExit, 'machine-only app ref details'):
            PUBLICATION.check(self.private, PUBLICATION.PRIVATE_ROOTS)
        self.commit(self.private)
        with self.assertRaisesRegex(SystemExit, 'machine-only app ref details'):
            PUBLICATION.check_history(self.private, True, ['refs/heads/main'])

    def test_public_ignore_and_archive_rules_cover_nested_instructions(self):
        for name in ('.gitignore', '.gitattributes'):
            self.stage(self.public, name, (SCRIPTS.parent / name).read_text())
        for path in ('AGENTS.md', 'lib/AGENTS.md'):
            with self.subTest(path=path):
                self.assertEqual(self.git(self.public, 'check-ignore', '--', path), path)
                self.assertEqual(self.git(self.public, 'check-attr', 'export-ignore', '--', path),
                                 path + ': export-ignore: set')

    def test_cli_accepts_a_public_linked_worktree(self):
        self.stage(self.public, 'scripts/check-publication.py',
                   (SCRIPTS / 'check-publication.py').read_text())
        self.stage(self.public, 'scripts/publication-deny.sha256', '')
        self.commit(self.public)
        linked = self.directory / 'linked public checkout'
        self.git(self.public, 'worktree', 'add', '--quiet', '--detach', str(linked), 'HEAD')
        result = subprocess.run([sys.executable, '-B', str(linked / 'scripts/check-publication.py')],
                                text=True, capture_output=True, timeout=10)
        self.assertTrue((linked / '.git').is_file())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Publication boundary passed', result.stdout)

    def test_cli_still_rejects_a_linked_private_companion(self):
        self.stage(self.public, 'scripts/check-publication.py',
                   (SCRIPTS / 'check-publication.py').read_text())
        self.stage(self.private, 'README.md', 'synthetic private records\n')
        self.commit(self.private)
        origin = self.directory / 'private origin'
        self.private.rename(origin)
        self.git(origin, 'worktree', 'add', '--quiet', '--detach', str(self.private), 'HEAD')
        result = subprocess.run([sys.executable, '-B', str(self.public / 'scripts/check-publication.py'),
                                 '--private'], text=True, capture_output=True, timeout=10)
        self.assertTrue((self.private / '.git').is_file())
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('expected independent Git repository', result.stderr)


if __name__ == '__main__':
    unittest.main()

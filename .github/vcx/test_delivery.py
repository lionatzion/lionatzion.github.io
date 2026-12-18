import subprocess
import unittest
from unittest.mock import patch, MagicMock, call
import urllib.error

import publication as p
import refresh as r


class Delivery(unittest.TestCase):
    def setUp(self):
        def mock(obj, attr):
            m = patch.object(obj, attr)
            self.addCleanup(m.stop)
            return m.start()
        self.addCleanup(setattr, r, 'RETRY_BUDGET', r.RETRY_BUDGET)
        self.api = mock(p, 'api')
        self.live = mock(p, 'live')
        self.sleep = mock(p.time, 'sleep')
        self.urlopen = mock(r.urllib.request, 'urlopen')
        self.live.return_value = b'old'
        self.head = 'abc'
        self.api.side_effect = lambda path, *args: {'sha':self.head} if path == '/commits/main' else []

    def deliver(self):
        return p.ensure_publication('abc', b'new')

    def posts(self):
        return [c for c in self.api.call_args_list if 'POST' in c.args]

    def test_already_live(self):
        self.live.return_value = b'new'
        self.deliver()
        self.api.assert_not_called()

    def test_branch_build_catches_up(self):
        self.live.side_effect = [b'old', b'old', b'new']
        self.deliver()
        self.assertFalse(self.posts())

    def test_active_or_late_build(self):
        for builds in ([[{'status':'queued'}]], [[],[],[],[],{'sha':'abc'},[{'status':'building'}]]):
            self.api.side_effect = builds
            self.deliver()
            self.assertFalse(self.posts())

    def test_recovery_once(self):
        self.deliver()
        self.assertEqual(self.posts(), [call('/pages/builds','--method','POST')])
        self.assertEqual(sum(c.args[0] for c in self.sleep.call_args_list),60)

    def test_branch_moved(self):
        self.head = 'newer'
        with self.assertRaises(RuntimeError):
            self.deliver()
        self.assertFalse(self.posts())

    def test_network_failure_does_not_trigger_a_build(self):
        self.live.side_effect = subprocess.CalledProcessError(28, 'curl')
        with self.assertRaises(subprocess.CalledProcessError):
            self.deliver()
        self.assertFalse(self.posts())

    def error(self, code, after='3'):
        return urllib.error.HTTPError('https://example.org',code,'test',{'Retry-After':after},None)

    def test_limit_then_recovery(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'recovered'
        self.urlopen.side_effect = [self.error(429),response]
        self.assertEqual(r.get('https://example.org'),'recovered')
        self.sleep.assert_called_once_with(3)

    def test_transient_limit_stays_visible(self):
        self.urlopen.side_effect = self.error(503)
        with self.assertRaises(urllib.error.HTTPError):
            r.get('https://example.org')
        self.assertEqual(self.urlopen.call_count,3)

    def test_permanent_error_or_long_wait(self):
        for error in (self.error(404),self.error(429, '90')):
            self.urlopen.side_effect = error
            with self.assertRaises(urllib.error.HTTPError):
                r.get('https://example.org')
        self.sleep.assert_not_called()

    def test_timeout_exhausts_shared_budget(self):
        r.RETRY_BUDGET = 20
        self.urlopen.side_effect = urllib.error.URLError(TimeoutError())
        with self.assertRaisesRegex(TimeoutError, 'budget exhausted'):
            r.get('https://example.org')
        self.assertEqual(self.urlopen.call_count, 2)
        self.sleep.assert_called_once_with(2)

    def test_built_commit_waits_for_cdn(self):
        build = dict(status='built', commit='abc', updated_at=p.datetime.now(p.timezone.utc).isoformat())
        self.api.side_effect = lambda path,*args: {'sha':'abc'} if path == '/commits/main' else [build]
        self.deliver()
        self.assertFalse(self.posts())

    def test_stale_build_can_recover(self):
        build = dict(status='built', commit='abc', updated_at='2020-01-01T00:00:00Z')
        self.api.side_effect = lambda path,*args: {'sha':'abc'} if path == '/commits/main' else [build]
        self.deliver()
        self.assertEqual(len(self.posts()), 1)

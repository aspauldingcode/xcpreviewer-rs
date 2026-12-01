import unittest
from unittest.mock import Mock
from wait_for_artifact import wait_for_artifact

class Tests(unittest.TestCase):
    def test_eventual_visibility_ignores_prior_attempt(self):
        old={'id':1,'name':'github-pages-1'};current={'id':2,'name':'github-pages-2'}
        fetch=Mock(side_effect=[{'artifacts':[old]},{'artifacts':[old,current]}]);pause=Mock()
        self.assertEqual(wait_for_artifact(fetch,'github-pages-2',pause=pause),2);pause.assert_called_once_with(2)
    def test_timeout_has_bounded_queries(self):
        fetch=Mock(return_value={'artifacts':[]});pause=Mock()
        with self.assertRaises(TimeoutError):wait_for_artifact(fetch,'github-pages-1',attempts=2,pause=pause)
        self.assertEqual(fetch.call_count,2);pause.assert_called_once_with(2)
    def test_duplicate_current_attempt_fails_without_deploying(self):
        fetch=Mock(return_value={'artifacts':[{'id':1,'name':'current'},{'id':2,'name':'current'}]});pause=Mock()
        with self.assertRaises(RuntimeError):wait_for_artifact(fetch,'current',pause=pause)
        pause.assert_not_called()
    def test_expired_artifact_not_admitted(self):
        fetch=Mock(return_value={'artifacts':[{'id':1,'name':'current','expired':True}]})
        with self.assertRaises(TimeoutError):wait_for_artifact(fetch,'current',attempts=1,pause=Mock())

"""Run python -m unittest in the project folder. Uses a temporary database."""
import unittest
import tempfile
from pathlib import Path
import sqlite3
import app

class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        original = app.db
        self.addCleanup(setattr, app, 'db', original)
        app.db = Path(temp.name)/'test.db'
        with sqlite3.connect(original) as source, app.connect() as db:
            for sql, in source.execute("SELECT sql FROM sqlite_master WHERE type='table'"):
                db.execute(sql)
        self.client = app.app.test_client()
        self.login('Student')

    def login(self, name):
        return self.post('register', name=name, password='local-test-123')

    def post(self, action, **data):
        return self.client.post('/api/'+action, json=data)

    def test_separation(self):
        task=dict(id='a'*32, title='Essay', date='2026-12-30',priority='High',done=False,steps=[])
        args=dict(rev=0, changes=[['tasks',task]])
        self.assertEqual(self.post('save',**args).json['state']['tasks'],[task])
        self.assertIn('error',self.post('save',**args).json)
        self.post('logout')
        self.assertTrue(self.post('load').json['guest'])
        self.assertEqual(self.login('Teacher').json['state']['tasks'],[])
        self.assertEqual(self.post('admin').status_code,403)
        with app.connect() as c:
            c.execute("UPDATE users SET admin=1 WHERE name='Teacher'")
        self.assertEqual(self.post('admin').json['tasks'],1)

    def test_model(self):
        a=[8,5,1,5]
        self.assertEqual(self.post('predict', start=a,values=[2,8,3,4]).status_code,400)
        result=self.post('predict',start=a,values=[4,8,3,2]).json
        self.assertGreater(result['a'],result['b'])

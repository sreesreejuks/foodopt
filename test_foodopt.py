import unittest
import foodopt as f

class TestFood(unittest.TestCase):
    def test_counts(self):
        items=f.DEMO_ITEMS
        self.assertEqual([len(f.splits(items,n)) for n in (3,6)],[122,203])
        self.assertEqual(len(f.splits(['ghee']*3,3)),3)

    def test_quotes(self):
        q=f.json.loads(f.Path('demo.json').read_text())
        best=f.compare(f.splits(f.DEMO_ITEMS,6),q)
        self.assertEqual([best[i][0] for i in (1,2,3)],[58251,46921,46486])
        self.assertEqual((f.pick(best,1500),f.pick(best,0)),(2,3))

    def test_reuse(self):
        plans=f.splits(['masala']*2,2)
        q={'masala':[80,'X']}
        self.assertFalse(f.compare(plans,q))
        self.assertEqual(f.compare(plans,q,True)[2][0],16000)

    def test_aliases(self):
        self.assertEqual(f.normalize_quotes({'shake+single':[100,None]}),
                         {'poori1+vshake':[100,None]})

    def test_shakes(self):
        import subprocess, sys
        def run(*args):
            return subprocess.run([sys.executable, 'foodopt.py', *args],
                                  capture_output=True, text=True)
        self.assertEqual(f.MENU['kshake'], 150)
        default = run('kshake')
        self.assertEqual(default.returncode, 0)
        self.assertEqual(default.stdout, run('kshake','--price','kshake=150').stdout)
        self.assertNotEqual(default.stdout, run('kshake','--price','kshake=160').stdout)
        self.assertEqual(run('kshake','--price','kshake=0').returncode, 2)
        result = run('kshake','vshake','--price','kshake=150')
        self.assertEqual(result.returncode, 0)
        self.assertIn('kshake+vshake', result.stdout)
        self.assertEqual(run('single','shake','--price','shake=140').stdout,
                         run('poori1','vshake','--price','vshake=140').stdout)

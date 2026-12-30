"""Cross-worker isolation, no lost/duplicated papers and evidence retries."""
import unittest
from unittest.mock import patch
from collections import Counter
from datetime import timedelta
import tempfile
from pathlib import Path
import ccn_review_pool as pool
import ccn_fulltext as q
import ccn_fulltext_sources as fs
from test_ccn_cloud_fulltext_queue import MONTH, TODAY, PDF, OfflineEngine, state, month, paper


class PoolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.batch=q.inventory(self.root,month(*(paper(i,vision=i%2==0) for i in range(41))),{})
        self.base=state()
        self.parts=pool.plan(self.batch,self.base,TODAY)
        self.delta=[]
        for i,chunk in enumerate(self.parts):
            result=q.process(chunk[0],{},PDF,OfflineEngine(),float('inf'),TODAY)
            self.delta.append(dict(binding=pool.binding(MONTH,TODAY,self.parts),lane=i,
                                   records={pool.key(chunk[0]):result}))

    def test_exactly_once_and_partial_worker_recovery(self):
        self.assertEqual(len(self.parts),pool.MAX_READERS)
        self.assertEqual(Counter(pool.key(r) for p in self.parts for r in p),
                         Counter(map(pool.key,self.batch)))
        changed,lost=pool.combine(self.base,TODAY,self.parts,self.delta[:-1])
        self.assertEqual(lost,[pool.MAX_READERS-1])
        self.assertEqual(len(changed),pool.MAX_READERS-1)
        nxt=[pool.key(r) for part in pool.plan(self.batch,self.base,TODAY) for r in part if not r.get('_focus')]
        self.assertEqual(len(nxt),len(self.batch)-len(changed))
        self.assertIn(pool.key(self.parts[-1][0]),nxt)
        self.assertFalse(set(nxt)&set(changed))

    def test_never_merge_wrong_day_duplicate_unassigned_or_invalid_record(self):
        a,b=self.delta[:2]
        k,v=next(iter(a['records'].items()))
        for bad in ([a,a], [dict(a,lane=1)], [dict(a,records=b['records'])],
                    [dict(a,binding='wrong')],[dict(a,records={k:dict(v,checked_chunks=0)})],
                    [dict(a,records={k:dict(v,checked=(TODAY-timedelta(days=1)).isoformat())})], []):
            with self.assertRaises(ValueError):
                pool.combine(self.base,TODAY,self.parts,bad)
            self.assertFalse(self.base['records'])

    def test_no_idle_workers(self):
        self.assertEqual(pool.plan([],self.base,TODAY),[])
        self.assertEqual(len(pool.plan(self.batch[:2],self.base,TODAY)),2)
        with self.assertRaises(ValueError):
            pool.plan(self.batch*2,self.base,TODAY)

    def test_rate_slots(self):
        for width in range(1,pool.MAX_READERS+pool.MAX_FOCUS+1):
            for t in (0,1.3,25.5,179.1):
                times=sorted(t+fs.slot_delay(t,i,width) for i in range(width))
                self.assertTrue(all(b-a>=4.99 for a,b in zip(times,times[1:])))

    def test_second_pass_uses_all_roles_but_rechecks_claims(self):
        r=self.batch[0]
        with patch('ccn_fulltext_reader._verify',return_value=None):
            pending=q.process(r,{},PDF,OfflineEngine(),float('inf'),TODAY)
        self.assertEqual(pending['status'],'pending')
        self.assertEqual(len(pending['roles']),pending['chunks'])
        for cached,skip in [(pending,True),(dict(pending,sha256='0'*64),False),
                            (dict(pending,parser='1'*64),False)]:
            model=OfflineEngine()
            reviewed=q.process(r,cached,PDF,model,float('inf'),TODAY)
            self.assertEqual(reviewed['status'],'complete')
            self.assertEqual(reviewed['chunks'],reviewed['checked_chunks'])
            self.assertNotIn('roles',reviewed)
            self.assertGreater(len(model.calls),0)
            self.assertEqual(any('Classify this paper passage' in str(x) for x in model.calls),not skip)

    def test_frozen_plan_covers_all_monthly_candidates(self):
        from ccn_cloud_render import reviewed_index
        d=q.read_month(q.ROOT,MONTH)
        rows=q.inventory(q.ROOT,d,reviewed_index(q.ROOT))
        frozen=pool.plan(rows,state(),TODAY)
        self.assertEqual(sum(map(len,frozen)),len(rows))
        self.assertEqual(len({pool.key(r) for p in frozen for r in p}),len(rows))
        self.assertTrue(all(p[0]['tier']==0 for p in frozen))

if __name__=='__main__':
    unittest.main()

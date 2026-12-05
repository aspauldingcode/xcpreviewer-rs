"""Assertions over actual native reentrant traces; no simulated dispatch."""
EXPECTED={'reentrant-add':['a','late','b'],'reentrant-invalidate':['a','b'],'wrong-uuid':[]}
def verify(rows,mode):
 if mode=='wrong-uuid':
  assert len(rows)==1 and rows[0]['event']=='guard-rejected' and rows[0]['reason']=='uuid' and rows[0]['handle_constructor_calls']==0
  return dict(callbacks=0,probe_fds_closed=0)
 assert rows[-1]==dict(event='pass',mode=mode,callbacks=EXPECTED[mode])
 assert [r['name'] for r in rows if r['event']=='callback']==EXPECTED[mode]
 assert all(r['trace_argument_nonnull'] for r in rows if r['event']=='callback')
 def pos(event,name=None):return [i for i,r in enumerate(rows) if r['event']==event and (name is None or r.get('name')==name)]
 begin,end=pos('reentry-begin'),pos('reentry-end');assert len(begin)==len(end)==1
 assert pos('invalidate-begin')[0]<pos('callback','a')[0]<begin[0]<end[0]<pos('callback','b')[0]
 if mode=='reentrant-add':
  assert begin[0]<pos('callback','late')[0]<pos('registered','late')[0]<pos('probe-deinit','late')[0]<pos('inline-late-cleaned')[0]<end[0]
  assert not rows[pos('registered','late')[0]]['has_token']
  assert len(pos('invalidate-begin'))==len(pos('invalidate-end'))==2
 else:
  assert len(pos('invalidate-begin'))==len(pos('invalidate-end'))==3
  assert begin[0]<pos('invalidate-begin')[1]<pos('invalidate-end')[0]<pos('nested-invalidation-returned')[0]<end[0]
 creates=[(r['name'],r['fd']) for r in rows if r['event']=='probe-created'];drops=[(r['name'],r['fd']) for r in rows if r['event']=='probe-deinit']
 assert sorted(creates)==sorted(drops) and len(creates)==(3 if mode=='reentrant-add' else 2)
 assert all(r['close_result']==0 for r in rows if r['event']=='probe-deinit')
 assert pos('callback','b')[0]<min(pos('probe-deinit','a')[0],pos('probe-deinit','b')[0])
 assert any(r.get('fds_closed') for r in rows if r['event']=='contexts-cleaned')
 assert any(r.get('weak_zero') for r in rows if r['event']=='handle-release-end')
 return dict(callbacks=len(EXPECTED[mode]),probe_fds_closed=len(drops))

"""Assertions over real native cancellation/callback synchronization traces."""
EXPECTED={'cancel-inflight':['p'],'cancel-before':[],'wrong-uuid':[]}
def verify(rows,mode):
 if mode=='wrong-uuid':
  assert len(rows)==1 and rows[0]['event']=='guard-rejected' and rows[0]['reason']=='uuid' and rows[0]['handle_constructor_calls']==0
  return dict(callbacks=0,probe_fds_closed=0)
 assert rows[-1]==dict(event='pass',mode=mode,callbacks=EXPECTED[mode])
 assert [r['name'] for r in rows if r['event']=='callback']==EXPECTED[mode]
 def pos(event):return [i for i,r in enumerate(rows) if r['event']==event]
 creates=[r for r in rows if r['event']=='probe-created'];drops=[r for r in rows if r['event']=='probe-deinit']
 assert len(creates)==len(drops)==1 and creates[0]['fd']==drops[0]['fd'] and drops[0]['close_result']==0
 assert any(r.get('weak_zero') for r in rows if r['event']=='handle-release-end')
 assert any(r.get('fds_closed') for r in rows if r['event']=='contexts-cleaned')
 assert len(pos('cancel-begin'))==len(pos('cancel-end'))==2
 if mode=='cancel-inflight':
  order=['invalidate-begin','callback','callback-entered','main-observed-callback-entered','cancel-begin','cancel-end','cancel-returned-while-callback-blocked','callback-release-gate','callback-resumed','probe-deinit','invalidate-end','invalidation-worker-joined']
  indices=[pos(e)[0] for e in order];assert indices==sorted(set(indices))
  assert rows[pos('cancel-returned-while-callback-blocked')[0]]==dict(event='cancel-returned-while-callback-blocked',original_probe_live=True,fd_open=True)
  assert len(pos('callback-entered'))==len(pos('callback-resumed'))==1
 else:
  assert pos('cancel-begin')[0]<pos('probe-deinit')[0]<pos('cancel-end')[0]<pos('invalidate-begin')[0]
  assert not pos('callback-entered') and not pos('callback-resumed')
 return dict(callbacks=len(EXPECTED[mode]),probe_fds_closed=1)

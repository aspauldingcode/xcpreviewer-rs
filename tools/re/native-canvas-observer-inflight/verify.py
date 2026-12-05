"""Assertions over real native cancellation/callback synchronization traces."""
EXPECTED={'cancel-inflight':['p'],'cancel-before':[],'cancel-pending-after-drain':['a','b'],'cancel-pending-before-drain':['a'],'wrong-uuid':[]}
def verify(rows,mode):
 if mode=='wrong-uuid':
  assert len(rows)==1 and rows[0]['event']=='guard-rejected' and rows[0]['reason']=='uuid' and rows[0]['handle_constructor_calls']==0
  return dict(callbacks=0,probe_fds_closed=0)
 assert rows[-1]==dict(event='pass',mode=mode,callbacks=EXPECTED[mode])
 assert [r['name'] for r in rows if r['event']=='callback']==EXPECTED[mode]
 def pos(event):return [i for i,r in enumerate(rows) if r['event']==event]
 creates=[r for r in rows if r['event']=='probe-created'];drops=[r for r in rows if r['event']=='probe-deinit']
 expected_fds=2 if mode.startswith('cancel-pending-') else 1
 assert len(creates)==len(drops)==expected_fds
 assert sorted((r['name'],r['fd']) for r in creates)==sorted((r['name'],r['fd']) for r in drops)
 assert all(r['close_result']==0 for r in drops)
 assert any(r.get('weak_zero') for r in rows if r['event']=='handle-release-end')
 assert any(r.get('fds_closed') for r in rows if r['event']=='contexts-cleaned')
 assert len(pos('cancel-begin'))==len(pos('cancel-end'))==2
 if mode=='cancel-pending-after-drain':
  order=['invalidate-begin','callback','callback-entered','main-observed-callback-entered','cancel-begin','cancel-end','pending-cancel-returned','callback-release-gate','callback-resumed']
  indices=[pos(e)[0] for e in order];assert indices==sorted(set(indices))
  callbacks=pos('callback');assert len(callbacks)==2 and indices[-1]<callbacks[1]<min(pos('probe-deinit'))
  assert max(pos('probe-deinit'))<pos('invalidate-end')[0]<pos('invalidation-worker-joined')[0]
  assert rows[pos('pending-cancel-returned')[0]]==dict(event='pending-cancel-returned',pending_observer_live=True,pending_fd_open=True,pending_callback_not_entered=True)
  assert len(pos('callback-entered'))==len(pos('callback-resumed'))==1
 elif mode=='cancel-pending-before-drain':
  pending_drop=next(i for i,r in enumerate(rows) if r['event']=='probe-deinit' and r['name']=='b')
  assert pos('cancel-begin')[0]<pending_drop<pos('cancel-end')[0]<pos('pending-before-drain-cleaned')[0]<pos('invalidate-begin')[0]<pos('callback')[0]
  assert not pos('callback-entered') and not pos('callback-resumed')
 elif mode=='cancel-inflight':
  order=['invalidate-begin','callback','callback-entered','main-observed-callback-entered','cancel-begin','cancel-end','cancel-returned-while-callback-blocked','callback-release-gate','callback-resumed','probe-deinit','invalidate-end','invalidation-worker-joined']
  indices=[pos(e)[0] for e in order];assert indices==sorted(set(indices))
  assert rows[pos('cancel-returned-while-callback-blocked')[0]]==dict(event='cancel-returned-while-callback-blocked',original_probe_live=True,fd_open=True)
  assert len(pos('callback-entered'))==len(pos('callback-resumed'))==1
 else:
  assert pos('cancel-begin')[0]<pos('probe-deinit')[0]<pos('cancel-end')[0]<pos('invalidate-begin')[0]
  assert not pos('callback-entered') and not pos('callback-resumed')
 return dict(callbacks=len(EXPECTED[mode]),probe_fds_closed=expected_fds)

"""Assertions over actual native trace rows; no simulated framework execution."""
EXPECTED={'invalidate':['a','b','late'],'cancel':[],'drop-token':['p'],'owner-loss':[],'ordering':['a','c']}
def verify(rows,mode):
 assert rows[-1]==dict(event='pass',mode=mode,callbacks=EXPECTED[mode])
 callbacks=[r for r in rows if r['event']=='callback'];assert [r['name'] for r in callbacks]==EXPECTED[mode]
 assert all(r['trace_argument_nonnull'] is True for r in callbacks)
 creates=[r for r in rows if r['event']=='probe-created'];drops=[r for r in rows if r['event']=='probe-deinit']
 assert len(creates)==(3 if mode in ['invalidate','ordering'] else 1)
 assert sorted((r['name'],r['fd']) for r in creates)==sorted((r['name'],r['fd']) for r in drops)
 assert all(r['close_result']==0 for r in drops)
 assert any(r['event']=='contexts-cleaned' and r['fds_closed'] is True for r in rows)
 assert any(r['event']=='handle-release-end' and r['weak_zero'] is True for r in rows)
 def positions(event,name=None):return [i for i,r in enumerate(rows) if r['event']==event and (name is None or r.get('name')==name)]
 if mode=='invalidate':
  begin,end=positions('invalidate-begin')[0],positions('invalidate-end')[0]
  drops=[positions('probe-deinit','a')[0],positions('probe-deinit','b')[0]]
  assert begin<positions('callback','a')[0]<positions('callback','b')[0]<min(drops) and max(drops)<end
  assert len(positions('invalidate-begin'))==2 and len(positions('invalidate-end'))==2
  late=positions('registered','late')[0];assert positions('callback','late')[0]<late<positions('probe-deinit','late')[0]
  assert rows[late]['has_token'] is False
 elif mode=='cancel':assert positions('cancel-begin')[0]<positions('probe-deinit','p')[0]<positions('cancel-end')[0]<positions('invalidate-begin')[0]
 elif mode=='drop-token':assert positions('token-drop-end')[0]<positions('token-dropped-observer-live')[0]<positions('invalidate-begin')[0]<positions('callback','p')[0]<positions('probe-deinit','p')[0]<positions('invalidate-end')[0]
 elif mode=='owner-loss':assert positions('handle-release-begin')[0]<positions('probe-deinit','p')[0]<positions('handle-release-end')[0]<positions('cancel-begin')[0]
 else:
  assert positions('cancel-begin')[0]<positions('probe-deinit','b')[0]<positions('cancel-end')[0]<positions('invalidate-begin')[0]<positions('callback','a')[0]<positions('callback','c')[0]<positions('invalidate-end')[0]
  assert positions('callback','c')[0]<min(positions('probe-deinit','a')[0],positions('probe-deinit','c')[0]) and max(positions('probe-deinit','a')[0],positions('probe-deinit','c')[0])<positions('invalidate-end')[0]
 return dict(callbacks=len(callbacks),probe_fds=len(creates),probe_fds_closed=len(drops))

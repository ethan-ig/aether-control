"""Verify the native updater in an actual browser, using the loopback fixture."""
import os
import qt
import slicer

w = slicer.qSlicerWebWidget()
w.javaScriptConsoleMessageLoggingEnabled = True
w.show()
for child in w.findChildren(qt.QWidget):
    if child.inherits("QWebEngineView"):
        child.setFixedSize(800, 480)
    if child.inherits("QProgressBar"):
        child.hide()
w.setFixedSize(800, 480)
script = r"""(async()=>{
 const el=id=>document.getElementById(id);
 const assert=(ok, why)=>{if(!ok)throw Error(why)};
 const until=async(fn)=>{for(let n=0;n<70;n++){if(fn())return true;await new Promise(r=>setTimeout(r,50));}return false};
 const close=()=>el('update-close').click();
 try{
  assert(innerWidth===800&&innerHeight===480,'viewport');
  assert(await until(()=>el('health-state').textContent==='Critical'),'a 96% media volume beats normal CPU, RAM and boot disk');
  assert(el('health-score').textContent==='30'&&document.documentElement.scrollHeight<=innerHeight,'hero fits');
  const arc=el('gauge-arc').getBoundingClientRect(), bounds=el('health-home').getBoundingClientRect();
  assert(arc.width>=bounds.width*.82 && arc.left>bounds.left && arc.right<bounds.right,'gauge fills the card without clipping');
  el('health-open').click();assert(!el('health-details').hidden&&el('health-readings').textContent.includes('96.0% used'),'details name real reading');
  assert(document.documentElement.scrollHeight<=innerHeight,'details fit');
  el('health-back').click();
  console.log('AETHER_HEALTH_PREVIEW');
  await new Promise(r=>setTimeout(r,500));
  const good=snapshot;
  snapshot={...good,overworld:{state:'unconfigured'}};paintHealth();
  assert(el('health-score').textContent==='—','missing Proxmox does not look healthy');
  snapshot=null;monitorFailed=true;paintHealth();
  assert(el('health-state').textContent==='Critical','lost Pi has no stale readings');
  let rings=0;const originalRing=ring;ring=()=>{rings++};
  snapshot=good;monitorFailed=false;paintHealth();paintHealth();
  assert(rings===1,'new rack fault rings once, not on every repaint');
  setFault('update-check',true);setFault('update-check',true);
  assert(rings===2,'a distinct error rings once');
  setFault('update-check',false);setFault('update-check',true);
  assert(rings===3,'a resolved then recurring problem can ring again');
  setFault('update-check',false);ring=originalRing;
  document.querySelector('nav [data-page=system]').click();
  el('audio-open').click();
  assert(!el('audio-dialog').hidden&&el('audio-message').textContent.includes('Built-in'),'sound options');
  el('bell-mute').click();assert(el('bell-mute').getAttribute('aria-pressed')==='true','mute persists');
  el('audio-close').click();
  assert(document.documentElement.scrollHeight<=innerHeight,'System fits');
  assert(!el('updater-link').hidden,'native button visible');
  el('updater-link').click();
  assert(await until(()=>!el('update-install').hidden),'update and rollback discovered');
  assert(!el('update-rollback').hidden&&el('update-changes').textContent.includes('Fixture update'),'version state rendered');
  assert(location.pathname==='/'&&document.documentElement.scrollHeight<=innerHeight,'no legacy view or overflow');
  el('update-install').click();el('update-cancel').click();
  const calls=async()=>await (await fetch('/fixture-calls')).json();
  let count=await calls();assert(count.install===0&&count.rollback===0,'cancel is read-only');
  el('update-install').click();el('update-apply').click();el('update-apply').click();
  assert(await until(()=>el('update-status').textContent.includes('No reboot')),'install completes');
  count=await calls();assert(count.install===1&&count.rollback===0,'install sent once');
  el('update-refresh').click();
  assert(await until(()=>!el('update-rollback').hidden),'rollback offered again');
  el('update-rollback').click();el('update-apply').click();
  assert(await until(()=>el('update-status').textContent.includes('will reboot')),'rollback schedules reboot');
  count=await calls();assert(count.rollback===1,'rollback sent once');
  close();
  assert(el('update-dialog').hidden,'close stays on v2');
  console.log('NATIVE_UPDATER_RESULT PASS');
 }catch(error){console.log('NATIVE_UPDATER_RESULT FAIL',String(error))}
})();"""
def loaded(ok):
    if not ok:
        return slicer.app.exit(2)
    w.evalJS(script)
    if os.getenv("AETHER_HEALTH_CAPTURE"):
        qt.QTimer.singleShot(320, lambda: w.grab().save(os.environ["AETHER_HEALTH_CAPTURE"]))
    qt.QTimer.singleShot(5500, lambda:slicer.app.exit(0))

w.connect("loadFinished(bool)", loaded)
w.setUrl(os.environ["TEST_URL"])
qt.QTimer.singleShot(15000, lambda:slicer.app.exit(3))

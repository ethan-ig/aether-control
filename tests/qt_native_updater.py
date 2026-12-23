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
  document.querySelector('nav [data-page=system]').click();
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
    qt.QTimer.singleShot(5500, lambda:slicer.app.exit(0))

w.connect("loadFinished(bool)", loaded)
w.setUrl(os.environ["TEST_URL"])
qt.QTimer.singleShot(15000, lambda:slicer.app.exit(3))

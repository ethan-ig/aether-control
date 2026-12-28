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
  assert(document.querySelectorAll('nav .nav-icon').length===6&&el('main-instrument').querySelector('circle.bezel'),'instrument theme across the navigation and main dial');
  assert(document.body.dataset.alarm==='critical'&&!el('red-alert').hidden,'major fault switches the full console to red');
  assert(flightRecords.length===1&&flightRecords[0].frames[0].volume.use===96,'recorder saves the trigger readings');
  const capturedAt=flightRecords[0].at;
  const mounted=JSON.parse(localStorage.getItem(flightKey));
  assert(mounted[0].at===capturedAt,'recorder persists locally');
  document.querySelector('nav [data-page=activity]').click();el('flight-open').click();
  assert(!el('flight-view').hidden&&el('flight-cause').textContent.includes('96.0%')&&el('flight-phase').textContent.includes('Fault detected'),'incident can be replayed');
  assert(document.documentElement.scrollHeight<=innerHeight,'flight recorder fits the Pi');
  el('flight-back').click();document.querySelector('nav [data-page=rack]').click();
  const redSnapshot=snapshot;
  const activeRing=ring;let bellAttempts=0;ring=()=>{bellAttempts++};
  snapshot={...redSnapshot,overworld:{...redSnapshot.overworld,storage:[{name:'Media volume',used:90}]}};
  paintHealth();assert(document.body.dataset.alarm==='normal'&&el('red-alert').hidden,'a warning rings without red lighting');
  snapshot={...redSnapshot,overworld:{...redSnapshot.overworld,storage:[{name:'Media volume',used:65}]}};
  paintHealth();assert(el('health-state').textContent==='Healthy'&&document.body.dataset.alarm==='normal','healthy clears the alert');
  bufferFlight(snapshot,capturedAt+1000);paintHealth();
  assert(flightRecords[0].recovered===capturedAt+1000&&flightRecords[0].verified,'healthy sample closes and saves the incident');
  assert(!el('night-view')&&!el('night-toggle'),'No idle dimmer or Night Watch setting');
  const sleepAt=(iso,idle)=>tickScreenSleep(new Date(iso),lastScreenInput+idle);
  const screen=el('screen-sleep'), rackButton=document.querySelector('nav [data-page=rack]');
  const utc=(day,hhmm)=>'2026-12-'+day+'T'+hhmm+':00Z';
  sleepAt(utc('28','00:59'),61_000);
  assert(screen.hidden,'7:59 PM Eastern is outside the schedule');
  sleepAt(utc('28','01:00'),61_000);
  assert(screen.hidden,'no pre-8 PM idle counted for first minute');
  sleepAt(utc('28','01:01'),59_999);
  assert(screen.hidden,'do not blank before 60 seconds of inactivity');
  rackButton.focus();
  sleepAt(utc('28','01:01'),60_000);
  assert(!screen.hidden&&document.elementFromPoint(400,240)===screen&&getComputedStyle(screen).backgroundColor==='rgb(0, 0, 0)','full black touch target at 8:01 PM '+JSON.stringify({hidden:screen.hidden,top:document.elementFromPoint(400,240)?.outerHTML.slice(0,160),bg:getComputedStyle(screen).backgroundColor,clock:overnightClock(new Date(utc('28','01:01'))),vis:document.visibilityState}));
  assert(!globeVisible()&&document.visibilityState==='visible','kiosk stays alive but globe stops painting');
  document.elementFromPoint(400,240).click();
  assert(screen.hidden&&document.activeElement===rackButton&&currentPage==='rack','wake tap restores focus but never activates underlying control');
  sleepAt(utc('28','12:59'),59_999);
  assert(screen.hidden,'wake tap starts a fresh minute');
  sleepAt(utc('28','12:59'),60_000);
  assert(!screen.hidden,'7:59 AM Eastern still permits blanking');
  sleepAt(utc('28','13:00'),60_000);
  assert(screen.hidden,'wakes automatically at 8 AM');
  assert(overnightClock(new Date('2026-07-01T00:00:00Z')).inWindow&&
   !overnightClock(new Date('2026-07-01T12:00:00Z')).inWindow,'summer DST boundaries follow Eastern time');
  sleepAt(utc('28','09:00'),61_000);
  const press=(type,repeat=false)=>window.dispatchEvent(new KeyboardEvent(type,{key:'Enter',code:'Enter',repeat,cancelable:true}));
  assert(!screen.hidden&&!press('keydown')&&screen.hidden&&!press('keydown',true)&&!press('keyup'),'wake key and its repeats are consumed');

  muted=true;
  bufferFlight({...redSnapshot,overworld:{...redSnapshot.overworld,storage:[{name:'Media volume',used:60}]}},capturedAt+2000);
  bufferFlight(redSnapshot,capturedAt+3000);
  snapshot=redSnapshot;paintHealth();paintHealth();
  assert(document.body.dataset.alarm==='critical'&&bellAttempts===2,'new warning/critical rings once each; repaint does not replay');
  assert(flightRecords.length===2&&flightRecords[0].trigger>=1&&flightRecords[0].frames[flightRecords[0].frames.length-2].volume.use===60,'second incident holds the readings leading up to the fault');
  muted=false;
  const rotorLamp=()=>el('health-gauge').querySelector('.rotor-light');
  const isOrbiting=()=>getComputedStyle(rotorLamp()).animationName==='migration-rotor'&&getComputedStyle(rotorLamp()).animationIterationCount==='infinite';
  snapshot={...redSnapshot,overworld:{...redSnapshot.overworld,storage:[{name:'Media volume',used:65}]}};
  migration={phase:'copying',percentage:2.8,copied_bytes:108000000000,total_bytes:3880000000000,bytes_per_second:50e6,eta_seconds:75000};
  paintHealth();
  assert(el('health-score').textContent==='2.8%'&&el('health-state').textContent==='Data transfer','transfer repurposes existing dial');
  assert(el('health-summary').textContent.includes('108.0 GB / 3.88 TB')&&el('health-summary').textContent.includes('50.0 MB/s'),'live size and speed fit');
  assert(document.documentElement.scrollHeight<=innerHeight,'migration dial fits the Pi');
  assert(isOrbiting()&&el('health-transfer-note').textContent.includes('Rack health: 100/100'),'lamp orbits and rack health stays visible during transfer');
  el('rotor-test').click();
  assert(getComputedStyle(rotorLamp()).animationName==='rotor-traverse','manual lamp test stays intact');
  stopRotor();assert(isOrbiting(),'continuous lamp resumes after lamp test');
  migrationLost=true;paintHealth();
  assert(!isOrbiting(),'stale progress pauses orbit');
  assert(el('health-score').textContent==='100'&&el('health-transfer-note').textContent.includes('2.8% last saved'),'lost connection restores rack health and retains last sample in the note');
  migrationLost=false;
  migration={phase:'copying',percentage:null,run_bytes:9000000000,bytes_per_second:50e6,eta_seconds:null};
  paintHealth();
  assert(el('health-score').textContent==='—'&&isOrbiting(),'resumed transfer keeps the lamp moving without guessing the percentage');
  assert(el('health-summary').textContent==='9.0 GB this run · 50.0 MB/s · Overall % unknown','resumed transfer shows live bytes and speed but no estimate');
  assert(document.documentElement.scrollHeight<=innerHeight,'resumed dial fits the Pi');
  migrationLost=false;migration={phase:'verifying',percentage:42.5};paintHealth();
  assert(el('health-state').textContent==='Data verification'&&el('health-score').textContent==='42.5%','verification replaces transfer progress');
  assert(isOrbiting(),'lamp orbits during verification');
  snapshot=redSnapshot;paintHealth();
  assert(document.body.dataset.alarm==='critical'&&el('health-state').textContent==='Data verification'&&!isOrbiting(),'rack alarm takes over from the migration lamp');
  el('migration-toggle').click();assert(el('dial-kicker').textContent==='Overall rack health','toggle restores the health dial');
  el('migration-toggle').click();
  migration={phase:'failed',percentage:42.5};paintHealth();
  assert(el('health-state').textContent==='Critical'&&el('health-transfer-note').textContent.includes('Migration needs attention'),'failure shown without covering rack health');
  migration={phase:'complete',percentage:100,completed_seconds_ago:5};paintHealth();
  assert(el('health-score').textContent==='30'&&el('health-transfer-note').textContent.includes('verified · 100%')&&!isOrbiting(),'success shown below restored rack health');
  migration.completed_seconds_ago=46;paintHealth();
  assert(el('dial-kicker').textContent==='Overall rack health'&&el('health-transfer-note').hidden,'verification banner clears after success');
  migration=null;
  snapshot={...redSnapshot,overworld:{...redSnapshot.overworld,storage:[{name:'Media volume',used:65}]}};
  sasBackup={kind:'sas',phase:'copying',percentage:46.2,copied_bytes:462e9,total_bytes:1e12};
  paintHealth();
  assert(el('dial-kicker').textContent==='HDD → SAS backup'&&el('health-score').textContent==='46.2%'&&el('health-transfer-note').textContent.includes('Rack health: 100/100')&&isOrbiting(),'SAS percent owns the large dial while rack health stays visible');
  sasBackup={...sasBackup,phase:'paused',stale:true};paintHealth();
  assert(el('health-score').textContent==='100'&&el('dial-kicker').textContent==='Overall rack health'&&el('health-transfer-note').textContent.includes('46.2% last saved')&&!isOrbiting(),'SAS checkpoint stays visible overnight below rack health');
  sasBackup={...sasBackup,phase:'copying',stale:false,percentage:48.5};paintHealth();
  assert(el('health-score').textContent==='48.5%'&&isOrbiting(),'SAS percent moves again after resume');
  assert(document.documentElement.scrollHeight<=innerHeight,'SAS transfer fits the Pi');
  sasBackup={kind:'sas',phase:'scanning',percentage:48.5};paintHealth();
  assert(el('health-score').textContent==='100'&&el('health-transfer-note').textContent.includes('checking files'),'preflight does not take over the health dial');
  sasBackup={kind:'sas',phase:'verifying',percentage:99.9};paintHealth();
  assert(el('health-score').textContent==='99.9%'&&el('health-state').textContent==='Verifying backup','SAS verification keeps the dial live but does not promise 100%');
  sasBackup={kind:'sas',phase:'complete',percentage:100,completed_seconds_ago:5};paintHealth();
  assert(el('health-score').textContent==='100'&&el('health-transfer-note').textContent==='SAS backup verified · 100%','verified SAS backup returns the dial to health immediately');
  sasBackup={kind:'sas',phase:'waiting'};paintHealth();
  assert(el('health-transfer-note').hidden&&el('health-score').textContent==='100','idle shows just rack health');
  sasBackup=null;snapshot=redSnapshot;
  migration=null;paintHealth();
  pulseTelemetry();
  ring=activeRing;
  const art=el('health-home').querySelector('.console-glyphs');
  assert(art.getAttribute('aria-hidden')==='true'&&getComputedStyle(art).pointerEvents==='none'&&art.querySelectorAll('.oracle-ring .glyph-motion').length===8,'decorative Gallifreyan scanner never catches controls');
  const dial=el('health-gauge').getBoundingClientRect();
  assert(el('health-overworld').getBoundingClientRect().right<dial.left&&el('health-aether').getBoundingClientRect().left>dial.right,'readouts flank the gauge');
  assert(el('health-overworld').textContent.includes('96.0%')&&el('health-aether').textContent.includes('iMessage bridge'),'Overworld metrics and the correct right-hand machine');
  assert(el('main-instrument').querySelectorAll('.needle').length===1&&el('main-instrument').querySelectorAll('.scale').length===6,'tick dial includes a needle and calibrated scale');
  assert(el('aether-outlet').textContent==='Not checked','Aether is not presumed online');
  switchRows=[{id:'aether',on:true}];switchReadAt=Date.now();paintAetherOutlet();
  assert(el('aether-outlet').textContent==='Powered','right side labels fresh outlet power only');
  paintAetherOutlet(switchReadAt+60000);
  assert(el('aether-outlet').textContent==='Not checked','stale outlet data is not shown');
  switchRows=[];switchReadAt=0;paintAetherOutlet();
  assert(el('health-overworld').textContent.includes('TARDIS')&&!el('health-overworld').textContent.includes('Overworld'),'server display is renamed');
  assert(el('health-home').dataset.link==='live'&&el('telemetry-link').textContent==='TARDIS signal','lamp tracks actual telemetry');
  assert(el('health-overworld').querySelector('.trace-last')&&el('health-overworld').textContent.includes('1 sample'),'CPU trace contains the received reading');
  assert(document.querySelector('aside').getBoundingClientRect().top>el('health-home').getBoundingClientRect().bottom,'controls dock below the console');
  assert(el('health-home').classList.contains('rotor-running')&&el('main-instrument').querySelectorAll('.rotor-rivet').length===4,'fresh data starts the time rotor');
  const settledScore=el('health-score').textContent;
  el('rotor-test').click();
  assert(el('rotor-test').dataset.testing==='true'&&el('health-score').textContent===settledScore,'lamp test does not change the reading');
  stopRotor();
  const face=el('main-instrument').firstChild;
  assert(document.querySelector('.mark .glass'),'police-box window emblem is shown');
  await new Promise(r=>setTimeout(r,500));
  assert(face.querySelector('.rack-hand').getAttribute('transform')==='rotate(-52.80 110 88)','needle settles at the measured score');
  paintHealth();assert(el('main-instrument').firstChild===face,'unchanged readings do not rebuild or restart the dial');
  el('health-open').click();assert(!el('health-details').hidden&&el('health-readings').textContent.includes('96.0% used'),'details name real reading');
  assert(document.documentElement.scrollHeight<=innerHeight,'details fit');
  assert(el('health-readings').querySelectorAll('.metric-dial .needle').length===7,'detail usage dials share the needle design');
  assert(el('health-readings').textContent.includes('Raspberry Pi')&&el('health-readings').textContent.includes('14.0%'),'Pi readings remain in details');
  const details=el('health-readings'), oldDetailsSnapshot=snapshot;
  const hiddenGlobe=el('world-meridians').getAttribute('d');
  assert(!globeFrame,'globe does not redraw under details');
  snapshot={...snapshot,overworld:{...snapshot.overworld,storage:Array.from({length:12},(_,i)=>({name:'Bench disk '+i,used:60}))}};
  paintHealth();
  const kept=details.firstChild, firstRow=kept.querySelector('.line');
  details.scrollTop=103;
  const scrollBefore=details.scrollTop;
  assert(scrollBefore>0&&getComputedStyle(details).overflowY==='auto','long health details use a native scroll surface');
  snapshot={...snapshot,overworld:{...snapshot.overworld,cpu:25}};
  paintHealth();
  assert(details.firstChild===kept&&kept.querySelector('.line')===firstRow&&details.scrollTop===scrollBefore&&details.textContent.includes('25.0% used'),'new values do not rebuild rows or move scroll position');
  assert(el('world-meridians').getAttribute('d')===hiddenGlobe,'details keep the hidden globe still');
  snapshot=oldDetailsSnapshot;paintHealth();
  el('health-back').click();
  assert(await until(()=>el('world-meridians').getAttribute('d')!==hiddenGlobe),'the globe surface spins, not just the outer rings');
  assert(el('world-latitudes').getAttribute('d').length>100&&el('world-beacons').childElementCount===10,'latitudes and moving surface markers');
  const good=snapshot;
  snapshot={...good,overworld:{state:'unconfigured'}};paintHealth();
  assert(el('health-score').textContent==='—'&&!el('main-instrument').querySelector('.needle'),'missing Proxmox has no fabricated needle');
  assert(el('health-overworld').textContent.includes('Telemetry not configured')&&!el('health-overworld').textContent.includes('96.0%'),'quick readings clear stale values');
  sweepRotor();snapshot=null;monitorFailed=true;paintHealth();
  assert(!el('health-home').classList.contains('rotor-running'),'lost signal cancels automatic sweep');
  assert(el('health-state').textContent==='Critical','lost Pi has no stale readings');
  assert(el('health-home').dataset.link==='lost'&&el('telemetry-link').textContent==='Signal lost'&&!el('health-home').classList.contains('received'),'stale console settles without flashing');
  recordTelemetry(null);recordTelemetry(35);paintHealth();
  assert((el('health-overworld').querySelector('.trace-line').getAttribute('d').match(/M/g)||[]).length===2,'missing interval is a gap, not a connected or replayed measurement');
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
  document.querySelector('nav [data-page=night-shift]').click();
  assert(await until(()=>!el('night-shift-early').disabled),'Night Shift reads live timer status');
  assert(el('title').textContent==='Night Shift'&&document.documentElement.scrollHeight<=innerHeight,'Night Shift tab fits');
  assert(el('night-shift-on').textContent.includes('08:00')&&el('night-shift-off').textContent.includes('23:00'),'both real scheduled times present');
  const earlyCalls=async()=> (await (await fetch('/fixture-calls')).json()).night;
  el('night-shift-early').click();
  assert(!el('night-shift-dialog').hidden,'power action needs confirmation');
  el('night-shift-cancel').click();assert((await earlyCalls())===0,'cancel leaves power alone');
  el('night-shift-early').click();el('night-shift-confirm').click();el('night-shift-confirm').click();
  assert(await until(()=>el('night-shift-status').textContent.includes('Request accepted'))&&(await earlyCalls())===1,'confirm sends a single graceful request');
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
    if os.getenv("AETHER_HEALTH_CAPTURE"):
        qt.QTimer.singleShot(320, lambda: w.grab().save(os.environ["AETHER_HEALTH_CAPTURE"]))
    qt.QTimer.singleShot(5500, lambda:slicer.app.exit(0))

w.connect("loadFinished(bool)", loaded)
w.setUrl(os.environ["TEST_URL"])
qt.QTimer.singleShot(15000, lambda:slicer.app.exit(3))

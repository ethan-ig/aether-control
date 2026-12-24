import os
from pathlib import Path
import qt
import slicer

width, height = int(os.environ["TEST_WIDTH"]), int(os.environ["TEST_HEIGHT"])
w = slicer.qSlicerWebWidget()
w.javaScriptConsoleMessageLoggingEnabled = True
w.show()
for child in w.findChildren(qt.QWidget):
    if child.inherits("QWebEngineView"):
        child.setFixedSize(width, height)
    if child.inherits("QProgressBar"):
        child.hide()
w.setFixedSize(width, height)

script = r"""(async()=>{
 let checks=0;
 const by=id=>document.getElementById(id);
 const check=(label,ok)=>{if(!ok)throw Error(label);checks++};
 const nav=page=>document.querySelector('nav [data-page='+page+']').click();
 const wait=(ms)=>new Promise(resolve=>setTimeout(resolve,ms));
 const fit=()=>document.documentElement.scrollHeight<=innerHeight &&
  document.documentElement.scrollWidth<=innerWidth &&
  [...document.querySelectorAll('button')].filter(b=>b.getClientRects().length)
     .every(b=>b.getBoundingClientRect().height>=48 && b.getBoundingClientRect().width>=48);
 try{
   check('exact viewport',innerWidth===WIDTH&&innerHeight===HEIGHT);
   check('rack fits',fit()&&by('title').textContent==='Rack overview');
   const tracks=[...document.querySelectorAll('.phase-track')];
   check('phase array is decorative and counter-rotates',tracks.length===2 &&
      tracks[0].closest('svg').getAttribute('aria-hidden')==='true' &&
      getComputedStyle(tracks[0]).animationDirection==='normal' &&
      getComputedStyle(tracks[1]).animationDirection==='reverse');
   const normalPhosphor=getComputedStyle(by('health-home')).getPropertyValue('--phosphor').trim();
   document.body.dataset.alarm='critical';
   check('critical phase array is scarlet and stops rotating',
      getComputedStyle(by('health-home')).getPropertyValue('--phosphor').trim()==='#ff7956' &&
      tracks.every(track=>getComputedStyle(track).animationPlayState==='paused'));
   document.body.dataset.alarm='normal';
   check('phase array returns to blue',normalPhosphor==='#70dbff' &&
      getComputedStyle(by('health-home')).getPropertyValue('--phosphor').trim()===normalPhosphor &&
      tracks.every(track=>getComputedStyle(track).animationPlayState==='running'));
   const main=document.querySelector('main');
   const emit=(name,x,y,target=main)=>{const e=new Event(name,{bubbles:true});Object.assign(e,{isPrimary:true,button:0,pointerId:9,clientX:x,clientY:y});target.dispatchEvent(e)};
   emit('pointerdown',400,210);emit('pointerup',280,215);
   check('left swipe navigates right',by('title').textContent==='Services');
   const stage=by('page-stage'), rack=by('rack'), services=by('services');
   check('left swipe starts both animations',stage.dataset.slide==='next' &&
     !rack.hidden&&!services.hidden && getComputedStyle(rack).animationName==='swipe-out' &&
     getComputedStyle(services).animationName==='swipe-in' &&
     getComputedStyle(services).getPropertyValue('--slide-from').trim()==='100%');
   check('outgoing page cannot receive input',rack.getAttribute('aria-hidden')==='true' &&
     rack.hasAttribute('inert') && getComputedStyle(rack).pointerEvents==='none');
   check('animation stage prevents horizontal overflow',document.documentElement.scrollWidth<=innerWidth);
   await wait(400);
   check('completed swipe cleans up the old page',rack.hidden&&!rack.hasAttribute('inert') &&
     !stage.dataset.slide&&!services.hidden&&fit());
   emit('pointerdown',270,210);emit('pointerup',405,213);
   check('right swipe navigates left',by('title').textContent==='Rack overview');
   check('reverse swipe uses the opposite direction',stage.dataset.slide==='previous' &&
     getComputedStyle(rack).getPropertyValue('--slide-from').trim()==='-100%');
   emit('pointerdown',400,210);emit('pointerup',280,215);
   check('rapid reverse leaves exactly one departing page',stage.dataset.slide==='next' &&
     stage.querySelectorAll('.swipe-out').length===1&&!services.hasAttribute('inert'));
   nav('rack');
   check('direct navigation interrupts without leaving an overlay',!stage.dataset.slide &&
     services.hidden&&!rack.hasAttribute('inert')&&fit());
   Object.defineProperty(reduceMotion,'matches',{configurable:true,value:true});
   emit('pointerdown',400,210);emit('pointerup',280,215);
   check('reduced motion switches without animating',rack.hidden&&!services.hidden&&!stage.dataset.slide);
   delete reduceMotion.matches;
   nav('rack');
   const localX=stage.clientWidth;
   const rackLeft=()=>rack.getBoundingClientRect().left-stage.getBoundingClientRect().left;
   emit('pointerdown',500,220);emit('pointermove',455,221);
   check('drag reveals the next page without selecting it',stage.dataset.phase==='drag' &&
     by('title').textContent==='Rack overview'&& !services.hidden&&services.hasAttribute('inert') &&
     Math.abs(rackLeft()+45)<1);
   emit('pointermove',405,221);
   check('drag follows the new finger position one-to-one '+rackLeft()+' / '+(services.getBoundingClientRect().left-stage.getBoundingClientRect().left)+' / '+services.getBoundingClientRect().width,Math.abs(rackLeft()+95)<1 &&
     Math.abs(services.getBoundingClientRect().left-stage.getBoundingClientRect().left-(localX-95))<1);
   await wait(125);
   emit('pointerup',405,221);
   check('short held drag starts a return',stage.dataset.phase==='return'&&by('title').textContent==='Rack overview');
   await wait(265);
   check('return hides the unselected page',services.hidden&&!stage.dataset.phase&&Math.abs(rackLeft())<1);
   emit('pointerdown',520,220);emit('pointermove',475,222);emit('pointerup',475,222);
   check('a quick short flick commits',stage.dataset.phase==='commit'&&by('title').textContent==='Services');
   nav('rack');
   emit('pointerdown',650,220);emit('pointermove',650-localX*.35,221);
   await wait(120);
   emit('pointerup',650-localX*.35,221);
   const slowTime=parseInt(stage.style.getPropertyValue('--slide-time'),10);
   check('a long slow drag still commits',stage.dataset.phase==='commit'&&slowTime>0);
   nav('rack');
   emit('pointerdown',650,220);emit('pointermove',650-localX*.35,221);emit('pointerup',650-localX*.35,221);
   const fastTime=parseInt(stage.style.getPropertyValue('--slide-time'),10);
   check('faster release settles sooner from the same distance',fastTime<slowTime&&fastTime>=105);
   nav('rack');
   emit('pointerdown',500,220);emit('pointermove',400,221);emit('pointercancel',400,221);
   check('cancelling a tracked drag never navigates',stage.dataset.phase==='return'&&by('title').textContent==='Rack overview');
   nav('rack');
   emit('pointerdown',400,120);emit('pointerup',390,220);
   check('vertical drag does not navigate',by('title').textContent==='Rack overview');
   emit('pointerdown',400,120);emit('pointermove',406,157);emit('pointerup',275,165);
   check('a vertical scroll stays vertical even if the finger drifts',by('title').textContent==='Rack overview');
   emit('pointerdown',400,210);emit('pointercancel',330,214);emit('pointerup',280,215);
   check('cancelled swipe does not navigate',by('title').textContent==='Rack overview');
   nav('system');by('flip-display').click();
   check('rotation applies',document.body.classList.contains('panel-flipped')&&fit());
   nav('activity');
   emit('pointerdown',260,210);emit('pointerup',390,210);
   check('flipped visual left swipe advances',by('title').textContent==='System'&&stage.dataset.slide==='next');
   emit('pointerdown',400,210);emit('pointerup',270,210);
   check('flipped visual right swipe moves back',by('title').textContent==='Activity');
   nav('system');by('flip-display').click();nav('rack');
   check('rotation resets',!document.body.classList.contains('panel-flipped')&&fit());
   by('next-view').click();by('next-view').click();
   check('switches tab fits',fit()&&by('title').textContent==='Smart switches');
   check('rack power is read only',by('toggle-server-rack').textContent==='Read-only');
   const tv=by('toggle-tv');
   emit('pointerdown',450,220,tv);emit('pointerup',330,220,tv);
   tv.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,detail:1}));
   check('swipe from outlet button does not activate',by('title').textContent==='Activity'&&by('switch-confirm').hidden);
   nav('switches');
   by('toggle-tv').click();check('switch asks confirmation',!by('switch-confirm').hidden&&fit());
   by('switch-cancel').click();check('cancel leaves TV off',by('toggle-tv').textContent==='Turn on');
   by('toggle-tv').click();by('switch-apply').click();
   check('confirmed demo TV turns on',by('toggle-tv').textContent==='Turn off');
   nav('services');check('services fit',fit()&&!by('start').disabled);
   by('start').click();check('request visible',by('mc').textContent.includes('Starting'));
   await wait(800);check('VM before world',by('mc').textContent.includes('Running')&&by('mc').textContent.includes('Loading'));
   await wait(1300);check('world before join',by('mc').textContent.includes('Ready')&&by('join').textContent!=='Ready*');
   await wait(850);check('join ready',by('join').textContent==='Ready*');
   nav('system');check('system fits',fit());
   by('tunnel').click();nav('services');check('lost tunnel leaves world up',by('mc').textContent.includes('World: Ready')&&by('join').textContent==='Tunnel unavailable');
   by('request-stop').click();check('confirm fits',fit()&&!by('confirm').hidden);
   by('cancel-stop').click();check('cancel keeps world up',by('mc').textContent.includes('Ready'));
   nav('system');by('link-control').click();nav('services');
   check('loss locks controls',by('start').disabled&&by('request-stop').disabled);
   nav('system');by('link-control').click();nav('services');check('reconnect waits for fresh state',by('request-stop').disabled);
   await wait(820);check('fresh snapshot unlocks stop',!by('request-stop').disabled);
   by('request-stop').click();by('stop').click();check('graceful shutdown pending',by('mc').textContent.includes('Stopping'));
   await wait(1000);check('off observed',by('mc').textContent.includes('VM: Off'));
   nav('activity');check('history fits',fit()&&by('event-list').textContent.includes('VM observed off'));
   nav('switches');
   check('fixed viewport remained',innerWidth===WIDTH&&innerHeight===HEIGHT&&fit());
   console.log('AETHER_V2_RESULT',innerWidth,innerHeight,'PASS',checks);
 }catch(err){console.log('AETHER_V2_RESULT',innerWidth,innerHeight,'FAIL',String(err));}
})();"""
script = script.replace("WIDTH", str(width)).replace("HEIGHT", str(height))

def loaded(ok):
    if not ok:
        return slicer.app.exit(2)
    w.evalJS(script)
    def finish():
        print("CAPTURE", w.grab().save(os.environ["TEST_SCREENSHOT"]), flush=True)
        slicer.app.exit(0)
    qt.QTimer.singleShot(8150, finish)

w.connect("loadFinished(bool)", loaded)
w.setUrl(Path("panels/Aether-Control-v2-Preview.html").resolve().as_uri())
qt.QTimer.singleShot(15000, lambda:slicer.app.exit(3))

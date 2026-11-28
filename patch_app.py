#!/usr/bin/env python3
# IBRA 4FILL - build-time patcher (used by .github/workflows/build-apk.yml)
#   python3 patch_app.py web www/index.html
#   python3 patch_app.py native android
import re, sys, os

def die(m):
    sys.exit("PATCH ERROR: " + m)

EXPORT_JS = r'''async function exportBackup(){const data=JSON.stringify({txs,custs,bgImg:bgImgData||"",themeMode},null,2),name="IBRA_4FILL_Backup_"+getNowDateStr()+".json",P=window.Capacitor&&window.Capacitor.Plugins;if(P&&P.Filesystem&&P.Share){try{const r=await P.Filesystem.writeFile({path:name,data:data,directory:"CACHE",encoding:"utf8"});await P.Share.share({title:"IBRA 4FILL Backup",url:r.uri,dialogTitle:"حفظ النسخة الاحتياطية"});return;}catch(e){if(/cancel/i.test(String((e&&e.message)||e)))return;alert("تعذر التصدير: "+((e&&e.message)||e));return;}}const a=document.createElement("a");a.href="data:text/json;charset=utf-8,"+encodeURIComponent(data);a.download=name;a.click();}'''

EXTRAS_JS = r'''(function(){
"use strict";
var d=document,root=d.documentElement;
function $(id){return d.getElementById(id);}
var LS={g:function(k){try{return localStorage.getItem(k);}catch(e){return null;}},s:function(k,v){try{localStorage.setItem(k,v);}catch(e){}},r:function(k){try{localStorage.removeItem(k);}catch(e){}}};
function msgOf(e){return String((e&&e.message)||e||"");}
function plug(n){try{var C=window.Capacitor;if(!C)return null;if(C.Plugins&&C.Plugins[n])return C.Plugins[n];if(typeof C.registerPlugin==="function")return C.registerPlugin(n);}catch(e){}return null;}
function sleep(ms){return new Promise(function(r){setTimeout(r,ms);});}

/* ================= PDF ================= */
function b64ToBytes(b64){var bin=atob(b64),u=new Uint8Array(bin.length);for(var i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);return u;}
function bytesToB64(u){var s="",ch=0x8000;for(var i=0;i<u.length;i+=ch)s+=String.fromCharCode.apply(null,u.subarray(i,i+ch));return btoa(s);}
function buildPdf(jpg,w,h){
  var enc=new TextEncoder(),parts=[],len=0,offs=[];
  function push(b){if(typeof b==="string")b=enc.encode(b);parts.push(b);len+=b.length;}
  var PW=595.28,PH=841.89;
  push("%PDF-1.4\n");
  offs[1]=len;push("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");
  offs[2]=len;push("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n");
  offs[3]=len;push("3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 "+PW+" "+PH+"] /Resources << /XObject << /Im0 5 0 R >> >> /Contents 4 0 R >>\nendobj\n");
  var cs="q "+PW+" 0 0 "+PH+" 0 0 cm /Im0 Do Q";
  offs[4]=len;push("4 0 obj\n<< /Length "+cs.length+" >>\nstream\n"+cs+"\nendstream\nendobj\n");
  offs[5]=len;push("5 0 obj\n<< /Type /XObject /Subtype /Image /Width "+w+" /Height "+h+" /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length "+jpg.length+" >>\nstream\n");
  push(jpg);push("\nendstream\nendobj\n");
  var xr=len,x="xref\n0 6\n0000000000 65535 f \n";
  for(var i=1;i<=5;i++)x+=String(offs[i]).padStart(10,"0")+" 00000 n \n";
  x+="trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"+xr+"\n%%EOF\n";
  push(x);
  var out=new Uint8Array(len),p=0;
  parts.forEach(function(b){out.set(b,p);p+=b.length;});
  return out;
}
function rr(x,a,b,w,h,r){x.beginPath();x.moveTo(a+r,b);x.arcTo(a+w,b,a+w,b+h,r);x.arcTo(a+w,b+h,a,b+h,r);x.arcTo(a,b+h,a,b,r);x.arcTo(a,b,a+w,b,r);x.closePath();}
async function shareReportPDF(){
  try{
    if(typeof renderRep==="function")renderRep();
    function g(id){var e=$(id);return e?String(e.innerText||e.textContent||"").trim():"";}
    var sub=g("r-sub");
    var rows=[["المدخول العام:",g("r-inc")],["المدفوع نقداً:",g("r-cash")],["كريدي مسجل:",g("r-cr")],["استخلاص ديون سابقة:",g("r-old")],["حصتي (50%):",g("r-sh")],["مصروف عبد القيوم:",g("r-wd")]];
    var net=g("r-net");
    var F='"Almarai","Noto Sans Arabic","Noto Naskh Arabic","Segoe UI",Arial,sans-serif';
    try{await d.fonts.load("800 40px Almarai");await d.fonts.load("700 40px Almarai");await d.fonts.load("400 30px Almarai");}catch(e){}
    var W=1240,H=1754,c=d.createElement("canvas");c.width=W;c.height=H;
    var x=c.getContext("2d");
    x.fillStyle="#FFFFFF";x.fillRect(0,0,W,H);
    x.fillStyle="#101720";x.fillRect(0,0,W,270);
    x.fillStyle="#FFD000";x.fillRect(0,270,W,12);
    x.textBaseline="middle";
    x.direction="rtl";x.textAlign="center";
    x.fillStyle="#FFD000";x.font="800 74px "+F;x.fillText("تقرير IBRA 4FILL",W/2,115);
    x.fillStyle="#FFFFFF";x.font="400 40px "+F;x.fillText(sub,W/2,205);
    var y=400;
    rows.forEach(function(r){
      x.fillStyle="#101720";x.font="700 44px "+F;x.direction="rtl";x.textAlign="right";x.fillText(r[0],W-100,y);
      x.font="800 46px "+F;x.direction="ltr";x.textAlign="left";x.fillText(r[1],100,y);
      x.fillStyle="#E5E7EB";x.fillRect(100,y+55,W-200,3);
      y+=130;
    });
    y+=30;
    x.fillStyle="#FFD000";rr(x,100,y-70,W-200,140,28);x.fill();
    x.fillStyle="#101720";x.font="800 54px "+F;x.direction="rtl";x.textAlign="right";x.fillText("الصافي المتبقي لي:",W-140,y);
    x.font="800 58px "+F;x.direction="ltr";x.textAlign="left";x.fillText(net,140,y);
    x.fillStyle="#6B7280";x.font="400 30px "+F;x.direction="rtl";x.textAlign="center";
    x.fillText("تم الإنشاء: "+new Date().toLocaleString("en-GB"),W/2,H-110);
    x.fillText("IBRA 4FILL",W/2,H-65);
    var jpgB64=c.toDataURL("image/jpeg",0.92).split(",")[1];
    var pdf=buildPdf(b64ToBytes(jpgB64),W,H);
    var refd=($("ref-dt")&&$("ref-dt").value)||"report";
    var name="IBRA4FILL_Report_"+refd+".pdf";
    var FS=plug("Filesystem"),SH=plug("Share");
    if(FS&&SH&&window.Capacitor&&window.Capacitor.isNativePlatform&&window.Capacitor.isNativePlatform()){
      var res=await FS.writeFile({path:name,data:bytesToB64(pdf),directory:"CACHE"});
      try{await SH.share({title:"تقرير IBRA 4FILL",url:res.uri,dialogTitle:"مشاركة التقرير"});}
      catch(e){if(/cancel/i.test(msgOf(e)))return;throw e;}
      return;
    }
    var blob=new Blob([pdf],{type:"application/pdf"});
    try{
      var file=new File([blob],name,{type:"application/pdf"});
      if(navigator.canShare&&navigator.canShare({files:[file]})){await navigator.share({files:[file],title:"تقرير IBRA 4FILL"});return;}
    }catch(e){if(/abort|cancel/i.test(msgOf(e)))return;}
    var a=d.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;d.body.appendChild(a);a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},4000);
  }catch(err){alert("تعذر إنشاء التقرير: "+msgOf(err));}
}
window.shareReportPDF=shareReportPDF;

/* ================= LOCK (PIN + biometric) ================= */
var cur="",resolver=null,lopts={},fails=0,lockedUntil=0,unlocking=false,hiddenAt=0;
function lockEnabled(){return !!LS.g("ibra_pin_hash");}
function bioOn(){return LS.g("ibra_bio")==="1";}
async function sha(s){
  if(window.crypto&&crypto.subtle&&window.TextEncoder){
    var b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s));
    return Array.prototype.map.call(new Uint8Array(b),function(v){return v.toString(16).padStart(2,"0");}).join("");
  }
  var h=5381;for(var i=0;i<s.length;i++)h=((h<<5)+h+s.charCodeAt(i))|0;return "f"+h;
}
function randSalt(){var a=new Uint8Array(16);if(window.crypto&&crypto.getRandomValues)crypto.getRandomValues(a);else for(var i=0;i<16;i++)a[i]=Math.floor(Math.random()*256);return Array.prototype.map.call(a,function(v){return v.toString(16).padStart(2,"0");}).join("");}
async function verifyPin(pin){return (await sha((LS.g("ibra_pin_salt")||"")+pin))===LS.g("ibra_pin_hash");}
async function storePin(pin){var s=randSalt();LS.s("ibra_pin_salt",s);LS.s("ibra_pin_hash",await sha(s+pin));}
function renderDots(){var k=$("lk-dots");if(!k)return;for(var i=0;i<k.children.length;i++)k.children[i].className=i<cur.length?"on":"";}
function finish(r){var f=resolver;resolver=null;if(f)f(r);}
function press(dg){if(!resolver||cur.length>=4)return;cur+=dg;renderDots();if(cur.length===4){var v=cur;setTimeout(function(){finish({pin:v});},120);}}
function back(){cur=cur.slice(0,-1);renderDots();}
function shake(){var b=d.querySelector(".lk-box");if(!b)return;b.classList.remove("lk-shake");void b.offsetWidth;b.classList.add("lk-shake");}
function showLock(title,o){
  o=o||{};
  return new Promise(function(res){
    cur="";resolver=res;lopts=o;
    $("lk-title").textContent=title;
    $("lk-msg").textContent=o.msg||"";
    $("lk-cancel").style.display=o.cancelable?"inline-block":"none";
    $("lk-bio").style.visibility=o.bio?"visible":"hidden";
    renderDots();root.classList.add("lk-open");
    if(o.bio&&o.autoBio)setTimeout(bioPress,400);
  });
}
function hideLock(){root.classList.remove("lk-open");}
async function bioAvailable(){var p=plug("IbraBio");if(!p)return false;try{var r=await p.isAvailable();return !!(r&&r.available);}catch(e){return false;}}
async function bioAuth(){var p=plug("IbraBio");if(!p)throw new Error("no_bio");await p.authenticate({title:"IBRA 4FILL",cancel:"إلغاء"});}
async function bioPress(){
  if(!resolver||!lopts.bio)return;
  try{await bioAuth();finish({bio:true});}
  catch(e){var m=$("lk-msg");if(m)m.textContent="تعذر التحقق بالبصمة، أدخل الرمز";}
}
async function unlockFlow(){
  if(unlocking)return;unlocking=true;
  root.classList.add("locked");
  var msg="",first=true;
  try{
    for(;;){
      var wait=lockedUntil-Date.now();
      if(wait>0)msg="محاولات كثيرة، انتظر "+Math.ceil(wait/1000)+" ثانية";
      var r=await showLock("أدخل رمز القفل",{bio:bioOn(),autoBio:first,cancelable:false,msg:msg});
      first=false;
      if(r.bio)break;
      if(Date.now()<lockedUntil){msg="محاولات كثيرة، انتظر قليلاً";shake();continue;}
      if(await verifyPin(r.pin)){fails=0;break;}
      fails++;if(fails>=5){lockedUntil=Date.now()+30000;fails=0;}
      msg="الرمز غير صحيح";shake();
    }
  }finally{unlocking=false;}
  root.classList.remove("locked");hideLock();
  afterUnlock();
}
async function setPinFlow(){
  var a=await showLock("اختر رمزاً من 4 أرقام",{cancelable:true});
  if(!a.pin){hideLock();return false;}
  var b=await showLock("أعد إدخال الرمز للتأكيد",{cancelable:true});
  if(!b.pin){hideLock();return false;}
  hideLock();
  if(a.pin!==b.pin){alert("الرمزان غير متطابقين، حاول من جديد");return false;}
  await storePin(a.pin);return true;
}
async function askCurrentPin(){
  var msg="";
  for(;;){
    var r=await showLock("أدخل الرمز الحالي",{cancelable:true,msg:msg});
    if(!r.pin){hideLock();return false;}
    if(await verifyPin(r.pin)){hideLock();return true;}
    msg="الرمز غير صحيح";shake();
  }
}
async function onLockSet(){
  if(lockEnabled()){if(!(await askCurrentPin()))return;}
  var ok=await setPinFlow();
  if(ok)alert(lockEnabled()?"تم حفظ رمز القفل ✓":"");
  refreshSettings();
}
async function onLockOff(){
  if(!lockEnabled())return;
  if(!(await askCurrentPin()))return;
  LS.r("ibra_pin_hash");LS.r("ibra_pin_salt");LS.r("ibra_bio");
  alert("تم إيقاف قفل التطبيق");refreshSettings();
}
async function onBioToggle(){
  if(!lockEnabled())return;
  if(bioOn()){LS.r("ibra_bio");refreshSettings();return;}
  if(!(await bioAvailable())){alert("البصمة غير متاحة، تأكد من تسجيل بصمة في إعدادات الهاتف");return;}
  try{await bioAuth();LS.s("ibra_bio","1");}catch(e){alert("لم يتم التحقق من البصمة");}
  refreshSettings();
}

/* ================= GOOGLE DRIVE ================= */
var FILE="ibra4fill_backup.json",API="https://www.googleapis.com",bTimer=null,bBusy=false;
function driveLinked(){return LS.g("ibra_drive")==="1";}
function setDriveStatus(t){var e=$("drive-status");if(e)e.textContent=t;}
function updateDriveUI(extra){
  var linked=driveLinked(),last=LS.g("ibra_drive_last");
  setDriveStatus(extra||(linked?("مرتبط ✓"+(last?" — آخر نسخة: "+last:"")):"غير مرتبط"));
  var l=$("btn-drive-link"),n=$("btn-drive-now"),r=$("btn-drive-restore"),u=$("btn-drive-off");
  if(l)l.style.display=linked?"none":"inline-flex";
  if(n)n.style.display=linked?"inline-flex":"none";
  if(r)r.style.display=linked?"inline-flex":"none";
  if(u)u.style.display=linked?"inline-flex":"none";
}
function friendly(e){
  var m=msgOf(e),raw=m?("\n\n[تفاصيل: "+m.slice(0,160)+"]"):"";
  if(/needs_consent/.test(m))return "أعد ربط الحساب"+raw;
  if(/not implemented|native_missing/i.test(m))return "الميزة تعمل داخل تطبيق APK فقط";
  if(/\b10\b|developer/i.test(m))return "إعداد Google Cloud غير مكتمل: تأكد من اسم الحزمة com.ibra.fill وبصمة SHA-1 في عميل Android"+raw;
  if(/cancel/i.test(m))return "أُغلقت شاشة Google قبل إكمال الموافقة. إن لم تظهر لك شاشة اختيار الحساب أصلاً أو ظهرت رسالة حجب، فالإعداد في Google Cloud ناقص (أضف حسابك في Test users أو انشر التطبيق)"+raw;
  if(/HTTP 403/.test(m))return "فعّل Google Drive API في Google Cloud"+raw;
  if(/HTTP 401/.test(m))return "انتهت الصلاحية، أعد الربط"+raw;
  if(/failed to fetch|network/i.test(m))return "لا يوجد اتصال بالإنترنت";
  return (m||"خطأ غير معروف");
}
async function getToken(interactive){
  var g=plug("IbraGoogle");if(!g)throw new Error("native_missing");
  var r=await g.getToken({interactive:!!interactive});
  if(!r||!r.accessToken)throw new Error("no_token");
  return r.accessToken;
}
async function dFetch(token,url,opt){
  opt=opt||{};opt.headers=Object.assign({Authorization:"Bearer "+token},opt.headers||{});
  var r=await fetch(url,opt);
  if(!r.ok)throw new Error("HTTP "+r.status);
  return r;
}
async function findFile(token){
  var q=encodeURIComponent("name='"+FILE+"'");
  var r=await dFetch(token,API+"/drive/v3/files?spaces=appDataFolder&q="+q+"&fields="+encodeURIComponent("files(id,modifiedTime)")+"&pageSize=1");
  var j=await r.json();return (j.files&&j.files[0])||null;
}
function snapshot(){return JSON.stringify({app:"IBRA4FILL",v:1,savedAt:new Date().toISOString(),txs:txs,custs:custs,bgImg:bgImgData||"",themeMode:themeMode});}
async function uploadSnap(token){
  var body=snapshot(),f=await findFile(token);
  if(f){
    await dFetch(token,API+"/upload/drive/v3/files/"+f.id+"?uploadType=media",{method:"PATCH",headers:{"Content-Type":"application/json"},body:body});
  }else{
    var bd="ibra"+Date.now(),meta=JSON.stringify({name:FILE,parents:["appDataFolder"],mimeType:"application/json"});
    var mp="--"+bd+"\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"+meta+"\r\n--"+bd+"\r\nContent-Type: application/json\r\n\r\n"+body+"\r\n--"+bd+"--";
    await dFetch(token,API+"/upload/drive/v3/files?uploadType=multipart",{method:"POST",headers:{"Content-Type":"multipart/related; boundary="+bd},body:mp});
  }
  LS.s("ibra_drive_last",new Date().toLocaleString("en-GB"));
}
function hasLocal(){return (txs&&txs.length)||(custs&&custs.length);}
async function applyBackup(p){
  if(!p||!Array.isArray(p.txs))throw new Error("ملف النسخة غير صالح");
  txs=p.txs;
  if(Array.isArray(p.custs))custs=p.custs;
  if(typeof p.bgImg==="string")applyBackgroundImage(p.bgImg);
  if(p.themeMode==="day"||p.themeMode==="night"){themeMode=p.themeMode;syncSettingsUI();}
  syncAutoCustomers();
  await persistAll();
  refresh();
}
async function restoreFrom(token,f){
  var r=await dFetch(token,API+"/drive/v3/files/"+f.id+"?alt=media");
  var p=await r.json();
  await applyBackup(p);
}
function scheduleBackup(){
  if(!driveLinked())return;
  clearTimeout(bTimer);bTimer=setTimeout(function(){backupNow(false);},12000);
}
async function backupNow(manual){
  if(bBusy)return;
  if(!driveLinked())return;
  if(!hasLocal()){if(manual)alert("لا توجد بيانات لحفظها بعد");return;}
  bBusy=true;
  if(manual)setDriveStatus("جارٍ النسخ…");
  try{
    var t=await getToken(false);
    await uploadSnap(t);
    updateDriveUI();
    if(manual)alert("تم النسخ إلى Google Drive ✓");
  }catch(e){
    updateDriveUI("فشل النسخ: "+friendly(e));
    if(manual)alert("فشل النسخ: "+friendly(e));
  }finally{bBusy=false;}
}
async function linkDrive(){
  try{
    setDriveStatus("جارٍ الربط…");
    var t=await getToken(true);
    var f=await findFile(t),loc=hasLocal();
    LS.s("ibra_drive","1");
    if(f&&!loc){
      if(confirm("وُجدت نسخة احتياطية في حسابك. هل تريد استعادتها الآن؟"))await restoreFrom(t,f);
    }else if(f&&loc){
      if(confirm("وُجدت نسخة قديمة في Drive.\nموافق = استعادة النسخة (تستبدل بيانات هذا الهاتف).\nإلغاء = حفظ بيانات هذا الهاتف مكانها."))await restoreFrom(t,f);
      else await uploadSnap(t);
    }else if(!f&&loc){
      await uploadSnap(t);
    }
    updateDriveUI();
    alert("تم ربط حساب Google ✓ — سيتم النسخ تلقائياً بعد كل تغيير");
  }catch(e){
    updateDriveUI();
    setDriveStatus("فشل الربط: "+friendly(e));
    alert("فشل الربط: "+friendly(e));
  }
}
async function restoreNow(){
  try{
    setDriveStatus("جارٍ البحث عن نسخة…");
    var t=await getToken(false),f=await findFile(t);
    if(!f){updateDriveUI();alert("لا توجد نسخة احتياطية في حسابك");return;}
    if(!confirm("سيتم استبدال بيانات هذا الهاتف بالنسخة المحفوظة في Drive. متابعة؟")){updateDriveUI();return;}
    await restoreFrom(t,f);updateDriveUI();alert("تمت الاستعادة ✓");
  }catch(e){updateDriveUI();alert("فشلت الاستعادة: "+friendly(e));}
}
function unlinkDrive(){
  if(!confirm("إيقاف النسخ التلقائي؟ (نسختك الحالية تبقى في Drive).\nلإلغاء صلاحية الوصول نهائياً: myaccount.google.com/permissions"))return;
  LS.r("ibra_drive");LS.r("ibra_drive_last");updateDriveUI();
}

/* ================= SETTINGS WIRING ================= */
async function updateLockUI(){
  var on=lockEnabled(),st=$("lock-status"),s=$("btn-lock-set"),o=$("btn-lock-off"),b=$("btn-bio");
  if(st)st.textContent=on?("مفعّل ✓"+(bioOn()?" + بصمة":"")):"غير مفعّل";
  if(s)s.textContent=on?"تغيير الرمز":"تفعيل";
  if(o)o.style.display=on?"inline-flex":"none";
  if(b){
    if(on&&(await bioAvailable())){b.style.display="inline-flex";b.textContent=bioOn()?"إيقاف البصمة":"تفعيل البصمة";}
    else b.style.display="none";
  }
}
function refreshSettings(){updateLockUI();updateDriveUI();}
function bind(id,fn){var e=$(id);if(e)e.addEventListener("click",function(){try{var r=fn();if(r&&r.catch)r.catch(function(e2){alert("خطأ: "+msgOf(e2));});}catch(e3){alert("خطأ: "+msgOf(e3));}});}
function wireSettings(){
  bind("btn-lock-set",onLockSet);bind("btn-lock-off",onLockOff);bind("btn-bio",onBioToggle);
  bind("btn-drive-link",linkDrive);bind("btn-drive-now",function(){return backupNow(true);});bind("btn-drive-restore",restoreNow);bind("btn-drive-off",unlinkDrive);
  var o=window.openSettingsModal;
  if(typeof o==="function")window.openSettingsModal=function(){var r=o.apply(this,arguments);refreshSettings();return r;};
  var p=window.persistAll;
  if(typeof p==="function")window.persistAll=async function(){var r=await p.apply(this,arguments);scheduleBackup();return r;};
}
var ICO_BIO='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a7 7 0 0 0-7 7v2"/><path d="M12 6.5a3.5 3.5 0 0 0-3.5 3.5v3c0 2 .6 3.7 1.7 5"/><path d="M12 10v3c0 2.2.8 4.2 2.2 5.8"/><path d="M19 10a7 7 0 0 0-3.2-5.9"/><path d="M19 12.5c0 2.3-.5 4.3-1.6 6"/><path d="M15.5 10a3.5 3.5 0 0 0-1.2-2.6"/></svg>';
var ICO_DEL='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 5H9l-6 7 6 7h12a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1z"/><path d="M13 9l4 6M17 9l-4 6"/></svg>';
function buildLockBg(){
  var host=$("lk-bg");if(!host)return;
  var syms=["+","−","×","÷","=","∑","∞","%","√","π","Δ","≈"],shapes=["lk-circle","lk-diamond","lk-tri"];
  var pal=[["#FFD000","rgba(255,208,0,0.72)"],["#FF0022","rgba(255,0,34,0.68)"],["#FFFFFF","rgba(255,255,255,0.62)"]];
  var frag=d.createDocumentFragment();
  for(var i=0;i<34;i++){
    var isSym=i%4!==3,col=pal[i%3],n=d.createElement("span");
    n.className="lk-f "+(isSym?"lk-sym":"lk-shape "+shapes[i%3]);
    if(isSym)n.textContent=syms[i%syms.length];
    var px=((i*29+11)%92)+4,py=((i*43+7)%90)+5,sz=isSym?(16+(i%5)*4):(10+(i%4)*3),dur=12+(i%9)*2.2,delay=-((i*2.7)%16),dx=(i%2===0?1:-1)*(12+(i%4)*6),dy=-18-(i%5)*7,rot=(i%2===0?1:-1)*(22+(i%4)*14),op=(0.38+(i%4)*0.1).toFixed(2);
    n.style.cssText="--x:"+px+"%;--y:"+py+"%;--sz:"+sz+"px;--nc:"+col[0]+";--ng:"+col[1]+";--dur:"+dur+"s;--delay:"+delay+"s;--dx:"+dx+"px;--dy:"+dy+"px;--rot:"+rot+"deg;--op:"+op;
    frag.appendChild(n);
  }
  host.innerHTML="";host.appendChild(frag);
}
function buildLock(){
  var pad=$("lk-pad"),dots=$("lk-dots");
  if(!pad||!dots)throw new Error("lock_dom");
  try{buildLockBg();}catch(e){}
  dots.innerHTML="<i></i><i></i><i></i><i></i>";pad.innerHTML="";
  function mk(t,fn,id,html){var b=d.createElement("button");b.type="button";if(html)b.innerHTML=html;else b.textContent=t;if(id)b.id=id;b.addEventListener("click",fn);pad.appendChild(b);return b;}
  for(var i=1;i<=9;i++)(function(n){mk(String(n),function(){press(String(n));});})(i);
  mk("",bioPress,"lk-bio",ICO_BIO);
  mk("0",function(){press("0");});
  mk("",back,"lk-del",ICO_DEL);
  $("lk-cancel").addEventListener("click",function(){finish({cancel:true});});
}
function afterUnlock(){setTimeout(function(){if(driveLinked())scheduleBackup();},4000);}
d.addEventListener("visibilitychange",function(){
  if(d.hidden){hiddenAt=Date.now();return;}
  if(lockEnabled()&&hiddenAt&&Date.now()-hiddenAt>60000&&!unlocking&&!resolver){unlockFlow().catch(function(){});}
  hiddenAt=0;
});
try{
  buildLock();wireSettings();window.__ibraLockReady=true;
  if(lockEnabled()){unlockFlow().catch(function(){root.classList.remove("locked","lk-open");});}
  else{root.classList.remove("locked");afterUnlock();}
}catch(e){
  root.classList.remove("locked","lk-open");window.__ibraLockReady=true;
  if(window.console)console.error(e);
}
})();'''

EXTRAS_CSS = r'''#lock-screen{display:none;position:fixed;inset:0;z-index:10000;color:#fff;align-items:center;justify-content:center;padding:18px;overflow:hidden;background:radial-gradient(120% 70% at 50% 0%,rgba(255,208,0,0.13) 0%,rgba(255,208,0,0) 60%),linear-gradient(155deg,#101720 0%,#0B111A 48%,#131D2B 100%)}
html.locked #lock-screen,html.lk-open #lock-screen{display:flex;animation:lkFade .28s ease-out}
@keyframes lkFade{from{opacity:0}to{opacity:1}}
#lk-bg{position:absolute;inset:0;overflow:hidden;pointer-events:none}
.lk-f{position:absolute;left:var(--x,50%);top:var(--y,50%);opacity:0;pointer-events:none;user-select:none;will-change:transform,opacity;animation:lkDrift var(--dur,18s) ease-in-out var(--delay,0s) infinite}
.lk-sym{font-size:var(--sz,20px);font-weight:800;line-height:1;color:var(--nc,#FFD000);text-shadow:0 0 8px var(--ng),0 0 18px var(--ng)}
.lk-shape{width:var(--sz,14px);height:var(--sz,14px);border:2px solid var(--nc,#FF0022);box-shadow:0 0 8px var(--ng),inset 0 0 6px var(--ng)}
.lk-circle{border-radius:50%}
.lk-diamond{border-radius:3px}
.lk-tri{width:0;height:0;border:none;box-shadow:none;border-left:calc(var(--sz,14px)*0.58) solid transparent;border-right:calc(var(--sz,14px)*0.58) solid transparent;border-bottom:var(--sz,14px) solid var(--nc,#FFD000);filter:drop-shadow(0 0 8px var(--ng))}
@keyframes lkDrift{0%{opacity:0;transform:translate3d(0,18px,0) rotate(0deg) scale(0.92)}20%{opacity:var(--op,0.58)}50%{opacity:var(--op,0.68);transform:translate3d(var(--dx,16px),var(--dy,-24px),0) rotate(var(--rot,28deg)) scale(1.04)}82%{opacity:var(--op,0.52)}100%{opacity:0;transform:translate3d(calc(var(--dx,16px)*-0.5),calc(var(--dy,-24px)*-1.15),0) rotate(calc(var(--rot,28deg)*1.6)) scale(0.95)}}
.lk-box{position:relative;z-index:2;width:100%;max-width:340px;margin-top:38px;padding:0 22px 22px;text-align:center;border-radius:30px;background:rgba(22,30,42,0.58);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);border:1px solid rgba(255,255,255,0.18);box-shadow:0 22px 54px rgba(0,0,0,0.5),inset 0 1px 0 rgba(255,255,255,0.14)}
html.locked .lk-box,html.lk-open .lk-box{animation:lkRise .38s ease-out}
@keyframes lkRise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
.lk-badge{width:76px;height:76px;margin:-38px auto 12px;border-radius:50%;background:#FFD000;color:#101720;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 7px rgba(255,208,0,0.16),0 12px 28px rgba(255,208,0,0.45);animation:lkPulse 2.8s ease-in-out infinite}
.lk-badge svg{width:36px;height:36px}
@keyframes lkPulse{0%,100%{box-shadow:0 0 0 7px rgba(255,208,0,0.16),0 12px 28px rgba(255,208,0,0.4)}50%{box-shadow:0 0 0 13px rgba(255,208,0,0.07),0 12px 34px rgba(255,208,0,0.6)}}
.lk-logo{font-size:27px;font-weight:800;letter-spacing:2px;color:#fff;direction:ltr}
.lk-logo span{color:#FFD000}
.lk-title{font-size:13.5px;font-weight:700;margin:6px 0 20px;color:#E4E4E7}
.lk-dots{display:flex;gap:16px;justify-content:center;margin-bottom:8px;direction:ltr}
.lk-dots i{width:14px;height:14px;border-radius:50%;border:2px solid #FFD000;display:block;transition:transform .15s,background .15s,box-shadow .15s}
.lk-dots i.on{background:#FFD000;transform:scale(1.18);box-shadow:0 0 12px rgba(255,208,0,0.85)}
.lk-msg{min-height:22px;font-size:12.5px;font-weight:800;color:#FF5A70;margin-bottom:12px}
.lk-pad{display:grid;grid-template-columns:repeat(3,68px);justify-content:center;gap:14px;direction:ltr;margin:0 auto}
.lk-pad button{width:68px;height:68px;border-radius:50%;padding:0;font-size:24px;font-weight:800;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,0.08);color:#fff;border:1px solid rgba(255,255,255,0.2);cursor:pointer;transition:transform .1s,background .15s,box-shadow .15s;-webkit-tap-highlight-color:transparent}
.lk-pad button svg{width:26px;height:26px}
.lk-pad button:active{background:#FFD000;color:#101720;transform:scale(0.93);box-shadow:0 0 18px rgba(255,208,0,0.6)}
.lk-link{margin-top:18px;background:none;border:none;color:#E4E4E7;font-size:13px;font-weight:700;cursor:pointer;padding:8px 14px}
@keyframes lkShake{0%,100%{transform:translateX(0)}20%{transform:translateX(-10px)}40%{transform:translateX(10px)}60%{transform:translateX(-7px)}80%{transform:translateX(7px)}}
.lk-box.lk-shake{animation:lkShake .35s!important}
@media (prefers-reduced-motion:reduce){.lk-f{animation:none;opacity:0.35}.lk-badge{animation:none}}
.xrow{flex-direction:column;align-items:stretch}
.xrow .set-row-actions{justify-content:flex-start}'''

LOCK_HTML = r'''<div id="lock-screen" dir="rtl"><div id="lk-bg" aria-hidden="true"></div><div class="lk-box"><div class="lk-badge"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="10" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg></div><div class="lk-logo">IBRA <span>4FILL</span></div><div class="lk-title" id="lk-title">أدخل الرمز</div><div class="lk-dots" id="lk-dots"></div><div class="lk-msg" id="lk-msg"></div><div class="lk-pad" id="lk-pad"></div><button type="button" class="lk-link" id="lk-cancel" style="display:none">إلغاء</button></div></div>'''

SETTINGS_HTML = r'''<div class="set-row xrow"><div><b style="font-size:13px">قفل التطبيق (بصمة / رمز PIN)</b><br><small id="lock-status" style="color:var(--mut);font-size:11px">غير مفعّل</small></div><div class="set-row-actions"><button type="button" class="btn gold sm" id="btn-lock-set">تفعيل</button><button type="button" class="btn gray sm" id="btn-bio" style="display:none">تفعيل البصمة</button><button type="button" class="btn gray sm" id="btn-lock-off" style="display:none">إيقاف القفل</button></div></div>
<div class="set-row xrow"><div><b style="font-size:13px">حساب Google والنسخ التلقائي على Drive</b><br><small id="drive-status" style="color:var(--mut);font-size:11px">غير مرتبط</small></div><div class="set-row-actions"><button type="button" class="btn gold sm" id="btn-drive-link">ربط حساب Google</button><button type="button" class="btn gold sm" id="btn-drive-now" style="display:none">نسخ الآن</button><button type="button" class="btn gray sm" id="btn-drive-restore" style="display:none">استعادة من Drive</button><button type="button" class="btn gray sm" id="btn-drive-off" style="display:none">إيقاف الربط</button></div></div>'''

HEAD_SNIPPET = r'''<script>try{if(localStorage.getItem("ibra_pin_hash"))document.documentElement.classList.add("locked")}catch(e){}setTimeout(function(){if(!window.__ibraLockReady)document.documentElement.classList.remove("locked","lk-open")},5000);</script>'''

JAVA_MAIN = r'''package com.ibra.fill;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(IbraBioPlugin.class);
        registerPlugin(IbraGoogleAuthPlugin.class);
        super.onCreate(savedInstanceState);
    }
}'''

JAVA_BIO = r'''package com.ibra.fill;

import androidx.annotation.NonNull;
import androidx.biometric.BiometricManager;
import androidx.biometric.BiometricPrompt;
import androidx.core.content.ContextCompat;
import androidx.fragment.app.FragmentActivity;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.util.concurrent.Executor;

@CapacitorPlugin(name = "IbraBio")
public class IbraBioPlugin extends Plugin {

    private static final int AUTH =
        BiometricManager.Authenticators.BIOMETRIC_STRONG | BiometricManager.Authenticators.BIOMETRIC_WEAK;

    @PluginMethod
    public void isAvailable(PluginCall call) {
        boolean ok = false;
        try {
            ok = BiometricManager.from(getContext()).canAuthenticate(AUTH) == BiometricManager.BIOMETRIC_SUCCESS;
        } catch (Exception e) {
            ok = false;
        }
        JSObject ret = new JSObject();
        ret.put("available", ok);
        call.resolve(ret);
    }

    @PluginMethod
    public void authenticate(final PluginCall call) {
        final FragmentActivity activity = getActivity();
        if (activity == null) {
            call.reject("no_activity");
            return;
        }
        final String title = call.getString("title", "IBRA 4FILL");
        final String cancel = call.getString("cancel", "Cancel");
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    Executor executor = ContextCompat.getMainExecutor(activity);
                    BiometricPrompt prompt = new BiometricPrompt(activity, executor, new BiometricPrompt.AuthenticationCallback() {
                        @Override
                        public void onAuthenticationSucceeded(@NonNull BiometricPrompt.AuthenticationResult result) {
                            call.resolve();
                        }

                        @Override
                        public void onAuthenticationError(int errorCode, @NonNull CharSequence errString) {
                            call.reject(String.valueOf(errString));
                        }
                    });
                    BiometricPrompt.PromptInfo info = new BiometricPrompt.PromptInfo.Builder()
                        .setTitle(title)
                        .setAllowedAuthenticators(AUTH)
                        .setNegativeButtonText(cancel)
                        .build();
                    prompt.authenticate(info);
                } catch (Exception e) {
                    call.reject(String.valueOf(e.getMessage()));
                }
            }
        });
    }
}'''

JAVA_GOOGLE = r'''package com.ibra.fill;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.IntentSender;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.common.api.Scope;
import java.util.ArrayList;
import java.util.List;

@CapacitorPlugin(name = "IbraGoogle", requestCodes = { 9317 })
public class IbraGoogleAuthPlugin extends Plugin {

    private static final int REQ = 9317;
    private static final String SCOPE = "https://www.googleapis.com/auth/drive.appdata";

    @PluginMethod
    public void getToken(final PluginCall call) {
        final boolean interactive = Boolean.TRUE.equals(call.getBoolean("interactive", false));
        try {
            List<Scope> scopes = new ArrayList<>();
            scopes.add(new Scope(SCOPE));
            AuthorizationRequest request = AuthorizationRequest.builder().setRequestedScopes(scopes).build();
            Identity.getAuthorizationClient(getActivity())
                .authorize(request)
                .addOnSuccessListener(result -> {
                    if (result.hasResolution()) {
                        if (!interactive) {
                            call.reject("needs_consent");
                            return;
                        }
                        PendingIntent pi = result.getPendingIntent();
                        if (pi == null) {
                            call.reject("no_resolution");
                            return;
                        }
                        saveCall(call);
                        try {
                            getActivity().startIntentSenderForResult(pi.getIntentSender(), REQ, null, 0, 0, 0, null);
                        } catch (IntentSender.SendIntentException ex) {
                            freeSavedCall();
                            call.reject("send_failed");
                        }
                    } else {
                        resolveToken(call, result);
                    }
                })
                .addOnFailureListener(e -> {
                    String m = String.valueOf(e.getMessage());
                    if (e instanceof ApiException) {
                        m = "code " + ((ApiException) e).getStatusCode() + ": " + m;
                    }
                    call.reject(m);
                });
        } catch (Exception e) {
            call.reject(String.valueOf(e.getMessage()));
        }
    }

    @Override
    protected void handleOnActivityResult(int requestCode, int resultCode, Intent data) {
        super.handleOnActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ) {
            return;
        }
        PluginCall call = getSavedCall();
        if (call == null) {
            return;
        }
        try {
            if (data != null) {
                AuthorizationResult result = Identity.getAuthorizationClient(getActivity()).getAuthorizationResultFromIntent(data);
                freeSavedCall();
                if (result != null && result.getAccessToken() != null) {
                    resolveToken(call, result);
                    return;
                }
            } else {
                freeSavedCall();
            }
            call.reject("cancelled (resultCode=" + resultCode + ", data=" + (data != null) + ")");
        } catch (Exception e) {
            freeSavedCall();
            String m = String.valueOf(e.getMessage());
            if (e instanceof ApiException) {
                m = "code " + ((ApiException) e).getStatusCode() + ": " + m;
            }
            call.reject(m + " (resultCode=" + resultCode + ")");
        }
    }

    private void resolveToken(PluginCall call, AuthorizationResult result) {
        String token = result.getAccessToken();
        if (token == null) {
            call.reject("no_token");
            return;
        }
        JSObject ret = new JSObject();
        ret.put("accessToken", token);
        call.resolve(ret);
    }
}'''

GRADLE_DEPS = """

dependencies {
    implementation "androidx.biometric:biometric:1.1.0"
    implementation "com.google.android.gms:play-services-auth:21.2.0"
}
"""

def patch_web(path):
    s = open(path, encoding="utf-8").read()

    s, n = re.subn(r"function exportBackup\(\)\{.*?a\.click\(\);\}", lambda m: EXPORT_JS, s, count=1, flags=re.S)
    if n != 1: die("exportBackup not found")

    s, n = re.subn(r'<button[^>]*id="shot-mode-btn"[^>]*>.*?</button>',
        lambda m: '<button type="button" class="btn gold" id="shot-mode-btn" onclick="shareReportPDF()">مشاركة التقرير PDF</button>', s, count=1, flags=re.S)
    if n != 1: die("shot-mode-btn not found")

    s, n = re.subn(r'<div class="shot-tip">.*?</div>',
        lambda m: '<div class="shot-tip">يُنشأ ملف PDF للتقرير الظاهر أعلاه ويمكنك مشاركته مباشرة.</div>', s, count=1, flags=re.S)
    if n != 1: die("shot-tip not found")

    s, n = re.subn(r'<button[^>]*onclick="closeSettingsModal\(\)"[^>]*>', lambda m: SETTINGS_HTML + m.group(0), s, count=1)
    if n != 1: die("close settings button not found")

    s, n = re.subn(r"<body[^>]*>", lambda m: m.group(0) + LOCK_HTML, s, count=1)
    if n != 1: die("body tag not found")

    if "</style>" not in s: die("</style> not found")
    s = s.replace("</style>", EXTRAS_CSS + "\n</style>", 1)

    if "</head>" not in s: die("</head> not found")
    s = s.replace("</head>", HEAD_SNIPPET + "\n</head>", 1)

    i = s.rfind("</body>")
    if i < 0: die("</body> not found")
    s = s[:i] + "<script>\n" + EXTRAS_JS + "\n</script>\n" + s[i:]

    open(path, "w", encoding="utf-8").write(s)
    print("web patched OK")

def patch_native(root):
    jdir = os.path.join(root, "app", "src", "main", "java", "com", "ibra", "fill")
    if not os.path.isdir(jdir): die("java dir not found: " + jdir)
    for name, code in (("MainActivity.java", JAVA_MAIN), ("IbraBioPlugin.java", JAVA_BIO), ("IbraGoogleAuthPlugin.java", JAVA_GOOGLE)):
        open(os.path.join(jdir, name), "w", encoding="utf-8").write(code)
    g = os.path.join(root, "app", "build.gradle")
    if not os.path.isfile(g): die("app/build.gradle not found")
    t = open(g, encoding="utf-8").read()
    if "androidx.biometric" not in t:
        open(g, "a", encoding="utf-8").write(GRADLE_DEPS)
    print("native patched OK")

if __name__ == "__main__":
    if len(sys.argv) != 3: die("usage: patch_app.py web|native PATH")
    if sys.argv[1] == "web": patch_web(sys.argv[2])
    elif sys.argv[1] == "native": patch_native(sys.argv[2])
    else: die("unknown mode")

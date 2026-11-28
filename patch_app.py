#!/usr/bin/env python3
# IBRA 4FILL - build-time patcher (used by .github/workflows/build-apk.yml)
#   python3 patch_app.py web www/index.html
#   python3 patch_app.py native android
import re, sys, os, base64, json

def die(m):
    sys.exit("PATCH ERROR: " + m)

def warn(m):
    print("PATCH WARNING: " + m)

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
var PFX="ibra4fill_backup_",KEEP=7,API="https://www.googleapis.com",bTimer=null,bBusy=false,changeSeq=0;
function driveLinked(){return LS.g("ibra_drive")==="1";}
function isDirty(){return LS.g("ibra_drive_dirty")==="1";}
function setDirty(v){if(v)LS.s("ibra_drive_dirty","1");else LS.r("ibra_drive_dirty");}
function setDriveStatus(t){var e=$("drive-status");if(e)e.textContent=t;}
function updateDriveUI(extra){
  var linked=driveLinked(),last=LS.g("ibra_drive_last");
  setDriveStatus(extra||(linked?("مرتبط ✓"+(last?" — آخر نسخة: "+last:"")):"غير مرتبط"));
  var l=$("btn-drive-link"),n=$("btn-drive-now"),r=$("btn-drive-restore"),u=$("btn-drive-off"),cb=$("btn-cloud-bar");
  if(l)l.style.display=linked?"none":"inline-flex";
  if(n)n.style.display=linked?"inline-flex":"none";
  if(r)r.style.display=linked?"inline-flex":"none";
  if(u)u.style.display=linked?"inline-flex":"none";
  if(cb)cb.textContent=linked?"☁ مرتبط ✓":"☁ ربط Google";
}
function friendly(e){
  var m=msgOf(e),raw=m?("\n\n[تفاصيل: "+m.slice(0,160)+"]"):"";
  if(/needs_consent/.test(m))return "أعد ربط الحساب"+raw;
  if(/not implemented|native_missing/i.test(m))return "الميزة تعمل داخل تطبيق APK فقط";
  if(/timeout/.test(m))return "انتهت مهلة الاتصال، ستُعاد المحاولة تلقائياً";
  if(/\b10\b|developer/i.test(m))return "إعداد Google Cloud غير مكتمل: تأكد من اسم الحزمة com.ibra.fill وبصمة SHA-1 في عميل Android"+raw;
  if(/cancel/i.test(m))return "أُغلقت شاشة Google قبل إكمال الموافقة. إن ظهرت رسالة حجب فالإعداد في Google Cloud ناقص (انشر التطبيق Publish app)"+raw;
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
async function dFetch(token,url,opt,ms){
  opt=opt||{};opt.headers=Object.assign({Authorization:"Bearer "+token},opt.headers||{});
  var ctl=window.AbortController?new AbortController():null,tm=null;
  if(ctl){opt.signal=ctl.signal;tm=setTimeout(function(){ctl.abort();},ms||60000);}
  try{
    var r=await fetch(url,opt);
    if(!r.ok)throw new Error("HTTP "+r.status);
    return r;
  }catch(e){
    if(e&&e.name==="AbortError")throw new Error("timeout");
    throw e;
  }finally{if(tm)clearTimeout(tm);}
}
async function withToken(interactive,fn){
  var t=await getToken(interactive);
  try{return await fn(t);}
  catch(e){
    if(/HTTP 401/.test(msgOf(e))){t=await getToken(false);return await fn(t);}
    throw e;
  }
}
async function listBackups(t){
  var r=await dFetch(t,API+"/drive/v3/files?spaces=appDataFolder&pageSize=100&fields="+encodeURIComponent("files(id,name,size)"));
  var j=await r.json(),a=(j.files||[]).filter(function(f){return /^ibra4fill_backup/.test(f.name||"");});
  a.sort(function(x,y){return x.name<y.name?1:(x.name>y.name?-1:0);});
  return a;
}
function snapshot(){return JSON.stringify({app:"IBRA4FILL",v:2,savedAt:new Date().toISOString(),n:{tx:txs.length,c:custs.length},txs:txs,custs:custs,bgImg:bgImgData||"",themeMode:themeMode});}
function todayName(){return PFX+getNowDateStr()+".json";}
async function uploadSnap(t){
  var seq=changeSeq,body=snapshot(),name=todayName(),list=await listBackups(t),f=null,created=false;
  for(var i=0;i<list.length;i++){if(list[i].name===name){f=list[i];break;}}
  if(!f){
    var r=await dFetch(t,API+"/drive/v3/files?fields=id",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:name,parents:["appDataFolder"],mimeType:"application/json"})});
    f=await r.json();created=true;
  }
  try{
    await dFetch(t,API+"/upload/drive/v3/files/"+f.id+"?uploadType=media",{method:"PATCH",headers:{"Content-Type":"application/json"},body:body},120000);
  }catch(e){
    if(created){try{await dFetch(t,API+"/drive/v3/files/"+f.id,{method:"DELETE"});}catch(e2){}}
    throw e;
  }
  try{
    var all=await listBackups(t);
    for(var k=KEEP;k<all.length;k++){try{await dFetch(t,API+"/drive/v3/files/"+all[k].id,{method:"DELETE"});}catch(e3){}}
  }catch(e4){}
  LS.s("ibra_drive_last",new Date().toLocaleString("en-GB"));
  if(seq===changeSeq)setDirty(false);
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
async function fetchBackup(t,f){
  var r=await dFetch(t,API+"/drive/v3/files/"+f.id+"?alt=media",null,120000);
  return await r.json();
}
async function restoreFlow(t,list){
  for(var i=0;i<list.length&&i<KEEP;i++){
    var f=list[i];
    if(f.size!==undefined&&Number(f.size)<50)continue;
    var p=null;
    try{p=await fetchBackup(t,f);}catch(e){continue;}
    if(!p||!Array.isArray(p.txs))continue;
    var m=(f.name||"").match(/(\d{4}-\d{2}-\d{2})/),date=m?m[1]:"";
    var q="نسخة "+(date?("بتاريخ "+date+" "):"")+"تحتوي "+p.txs.length+" عملية و"+(Array.isArray(p.custs)?p.custs.length:0)+" كليان.\nموافق = استعادتها الآن.\nإلغاء = "+(i<list.length-1?"عرض نسخة أقدم":"إغلاق");
    if(confirm(q)){await applyBackup(p);return true;}
  }
  return false;
}
function scheduleBackup(){
  if(!driveLinked())return;
  clearTimeout(bTimer);bTimer=setTimeout(function(){backupNow(false);},12000);
}
async function backupNow(manual){
  if(!driveLinked())return;
  if(bBusy){if(!manual)scheduleBackup();return;}
  if(!hasLocal()){if(manual)alert("لا توجد بيانات لحفظها بعد");return;}
  if(!manual&&navigator.onLine===false)return;
  bBusy=true;
  if(manual)setDriveStatus("جارٍ النسخ…");
  try{
    await withToken(false,function(t){return uploadSnap(t);});
    updateDriveUI();
    if(manual)alert("تم النسخ إلى Google Drive ✓");
  }catch(e){
    updateDriveUI("تعذر النسخ: "+friendly(e).split("\n")[0]);
    if(manual)alert("تعذر النسخ: "+friendly(e));
  }finally{bBusy=false;}
}
async function linkDrive(){
  try{
    setDriveStatus("جارٍ الربط…");
    var t=await getToken(true),list=await listBackups(t),loc=hasLocal();
    LS.s("ibra_drive","1");
    if(list.length){
      if(!loc){await restoreFlow(t,list);}
      else if(confirm("وُجدت نسخ احتياطية سابقة في حسابك.\nموافق = اختيار نسخة لاستعادتها (تستبدل بيانات هذا الهاتف).\nإلغاء = إبقاء بيانات هذا الهاتف وحفظها كنسخة جديدة.")){await restoreFlow(t,list);}
      else{await uploadSnap(t);}
    }else if(loc){
      await uploadSnap(t);
    }
    updateDriveUI();
    alert("تم ربط حساب Google ✓ — سيتم النسخ تلقائياً بعد كل تغيير");
  }catch(e){
    updateDriveUI();
    setDriveStatus("فشل الربط: "+friendly(e).split("\n")[0]);
    alert("فشل الربط: "+friendly(e));
  }
}
async function restoreNow(){
  try{
    setDriveStatus("جارٍ البحث عن نسخة…");
    var t=await getToken(false),list=await listBackups(t);
    if(!list.length){updateDriveUI();alert("لا توجد نسخة احتياطية في حسابك");return;}
    var ok=await restoreFlow(t,list);
    updateDriveUI();
    if(ok)alert("تمت الاستعادة ✓");
  }catch(e){updateDriveUI();alert("فشلت الاستعادة: "+friendly(e));}
}
function unlinkDrive(){
  if(!confirm("إيقاف النسخ التلقائي؟ (نسخك الحالية تبقى في Drive).\nلإلغاء صلاحية الوصول نهائياً: myaccount.google.com/permissions"))return;
  LS.r("ibra_drive");LS.r("ibra_drive_last");setDirty(false);updateDriveUI();
}
function cloudBar(){if(driveLinked())return backupNow(true);return linkDrive();}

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
  bind("btn-cloud-bar",cloudBar);bind("btn-drive-link",linkDrive);bind("btn-drive-now",function(){return backupNow(true);});bind("btn-drive-restore",restoreNow);bind("btn-drive-off",unlinkDrive);
  var o=window.openSettingsModal;
  if(typeof o==="function")window.openSettingsModal=function(){var r=o.apply(this,arguments);refreshSettings();return r;};
  var p=window.persistAll;
  if(typeof p==="function")window.persistAll=async function(){var r=await p.apply(this,arguments);if(driveLinked()){changeSeq++;setDirty(true);scheduleBackup();}return r;};
  updateDriveUI();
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
function afterUnlock(){setTimeout(function(){if(driveLinked()&&isDirty())scheduleBackup();},4000);}
d.addEventListener("visibilitychange",function(){
  if(d.hidden){hiddenAt=Date.now();if(driveLinked()&&isDirty())backupNow(false);return;}
  if(lockEnabled()&&hiddenAt&&Date.now()-hiddenAt>60000&&!unlocking&&!resolver){unlockFlow().catch(function(){});}
  hiddenAt=0;
  if(driveLinked()&&isDirty())scheduleBackup();
});
window.addEventListener("online",function(){if(driveLinked()&&isDirty())scheduleBackup();});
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

ICONS_JSON = r'''{"mipmap-mdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAkFBMVEUQFyD+0wD5ywAAAAATGR4kJh0ABiPIpweHdBD/4QBQSRf6ACJwYhK1mAkPFxwQFR8PFiAQFyBbUhZpXRTbtQQKFB4PFx8LFiEQFyAeIR6GCCMyFCBcHB5XIh17DiKYgQ6iiAzKCCXnvgM2NRtBPBnAnwj/9gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADzyZ+rAAAAMHRSTlP+//8A/f///////////zCaMpj///8Z0hfN//////////////////8AAAAAAAAAAABCIyStAAABxklEQVR42pWW6XaDIBCFB8IiqFGjWZs0S5f3f8TOCLaNgpH7w+PR+zEMDoOw6lU3B5jVoamdE+iybWCBmu0ArGGh1g6oAcQSO5pqAvaQoD0C1bLxXYxqBWtI0hqq8Fio4IsKdmkRdsEEpM1QVoJfP/G0VBN3oTljxjDGdSHR8X56m4vZopvxXnTTinue53FCloY5q8MYP6M/P8VWXmozuAfkQsB71M/+24lg2SnP77EApRn5SdnlHKuF1vt9vl4YZRMmJGeBAIwQGSyswvu5/qIvoUtN6ogogiFcxpxdlRIPxqwChSoI0PEZcdbhYEe82yhhrf28RedkfQALVjlAYoEYN4oNpJC5VzeVXZV0AGZRUlz8GpMkEDD9O5AsU/JBQJ9DSQ9NHLDQfWc+AuVgdRyg7Dr4wI2gRKHNpseGAgmsq+0BmoUCoQpjCXClGEraLyvvtxochwjeH1xWGErVZEpw+nDiF9Dx0qBq60rtr0MK4dL4m8F4T4RnFChvD5gWUjYQN2W8BejpjsCMJcwQz00A52Xm/IE2Y0r5onmOG9nrdjtqlaGDaK4ZT+3J7T75QEk+spIPxfRjN/lgT/91SP85Sfr9+QEpGBKitN8GvgAAAABJRU5ErkJggg==", "mipmap-mdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAAkFBMVEUQFyAAAAD+0wD5ywASGB4kJh0ABiPIpwcPFiCHdBD/4QBQSRcQFh/6ACIQFyBwYhK1mAkAADQTEx0NFx4LFyMPFSIPFyBbUhZpXRTbtQQPGB4QFh8QFx8OFyAeIR6GCCMyFCBcHB5XIh17DiKYgQ6iiAzKCCXnvgM2NRtBPBnAnwj/9gAAAAAAAAAAAAAAAACapxMXAAAAMHRSTlP+AP//+////2z////H/5v//wUaJRUpw////1R7m1b//////////////////wAAAABXSuALAAACH0lEQVR42p2W6XajMAyFHe/YEMgemrbp3s7M+7/fSNjgJYSG6EcOwfezLFuSIYvcdnpZks7Kpd5dDJP071bvSWJ7vZ0A1ksyYsv1NUDDKM/l+EKPArv9iNwj+10OrBZPV+QeeQJJ4kGTX0ynHnI9BxsnHPBAbrCHAGyyIWELMCv6XfPONj2wKhN1rRilxlDKVC1A/H5+8Se/8sAp3p8jqCnrDB+O/Kuqqhfn5+SAdTx9Y6iTOoyyV9BXZz/jugMegwOhTK/ukTcE3v1xPCKwjeZXNJYjQYtzVX0NM24B0MFBYzI9WvH22is4HAZZhC06er2P1xt4OQxzlgsSzkAwOuKAIiIG0YboIcFqr2fqL56EahRai0Q9uNAk1IyLmNEPKfk3pVYSCVYjoEI1kTJdEaMtTPYMTwfJrbV/PtM1lWGLrHdgiZUOEJAgxs1i4wL0D4Ub+pTFhxQOgCga9AuncVFdAJhujAhaSPGNQBdDgy/NdcCS9l/hPWAMVl0HMLqW/EAhSF4rc+iwPkHixYegAcBVSMJlbSwCLhWToNNtZV2pkefeg9fH25ofHBRbITnDg+MDEB9clhqYbW2j/G8fQpwal8mXZ2CWfFPp7QFzHCTlDQXETBO2SP9Wol3EYUFdiU41AViXCXrfBKbbjGmi+X2bmW5kcfacbmmVkQ2tcqoZx7a5v93Pv1DmX1nzL8W51+49F/sdnw7zP05u+fz5D1ZfG3GM+wySAAAAAElFTkSuQmCC", "mipmap-hdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAkFBMVEUQFyD+0QD4ygAAAAASGR4jJR37ACIdIR5MRhfJqAeLdg//4AABCiI3NRoPFh0SFCQQFyAPFyBDPRloWhTlvAMPFSEQFyB1ZhK1mQnYtgSkiQybgw0JHR0PFh4QFh4PFx8QGCEpFCBcVRXRAyKJCCSBbRHBnwhgEiS8CCMwDiFCCCJUEiJrACS8oAkAAAAAAADwOAISAAAAMHRSTlP+//8A/P///////////zATmc////8pZv//////GpWt0qn/////////////////AADoe0wWAAAC1klEQVR42q2Y64KqIBSFgYEARc1LaTUzzVTTnOv7v94BNMWOAhbrT3nhc7HZXMFLr2z7kWPgLZx/bLOhNLj9SdfgAa3TO1D2EEajMhOU5tLqIxhZKE8HUPogpkOlN9DmCY4uumlBWf4MR5HyTIPenuMo0psCbUAAbSRo/awhZWn9Al5xCEf4FWxBEG3Bu/trSq6X3sHRkSMzF/c6uiJNi1MkVTLiTEuLkpojCGMpCBGP2O3+57L4sQYpQCcoxWv5Yfx9Xp0v/jmTNFBTYCcNizkD3yuliy+oRialh0FEzhq08qzeQZaC/0uBWs7qtw+G/IVoigOXOmriSYwmnf5ozg/sVa85jrKUXBTHx085z9Ek9vnrp0/rE2QDqWe7Zld6kBqDc8vEPi1VAqhk31F3Pg+c2YgjFEcLDCHYdw5kqH1UuaqW9BGSPwwTqm8gQkkrXHQke5Qw+IoHQ5FQ44gG9YUE6UCNwxEfDPGhEZGKLR05QvYBihptXwhCDBDdDTFSJGYP0WAoEmLPhAFC43SqrUE6dSBVMcFgYnF0sIAwiPpYF4JWI1AbIxBBZIbQAdIVk313BGpbbRFIvoVlxaDV0dULxATlMh4KVKHpGNkdtUOIAmH9fZVImMNqotX2Hl0WyVAP90QPGgxBFH9Zm78djFS2kQlHyHRkT0jcdZGup/cxIncDnquL4FujdEqEAKp8Bbo/A4g7Om1hOoI1Yyfd/ExqDKpdgy23jtieNdNziDmnjcbsBY1vhtthKAFLRv9ZkEwiD0UxchnifosaR+V8It2ld2WftGHhu1orkG0ZAUv/dR/h8cwCSSXnkoUo3cOJtZZeRSZgmcpdPF5F6gsULd+60Gg866uLfQIeES0b0xGvCbBOQdaos/rAr1e+jxx7CGzd1GD/bx6d26xuh+WK8Xu4jV+wrWiwzXG47XqwA4RwRxrBDlnCHfuEO4gKdzQW7rDu+ePDf/MBIReui3ceAAAAAElFTkSuQmCC", "mipmap-hdpi/ic_launcher_round.png": "iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAkFBMVEVZDCOBbRHBnwi8CCMwDiG8oAkQFyAAAAD+0QD4ygASGR4jJR37ACIdIR4QFiBMRhfJqAeLdg//4AABCiIQFh4QFh4QFyA3NRoAADgQGhoPFh8NFCAQFyAQFiBDPRloWhTlvAMQFh4PFh4OFCMPFiB1ZhK1mQnYtgSkiQybgw0PFx8RIiIpFCBcVRXRAyKJCCRFMUqsAAAAMHRSTlP////////+AP//+////23//////zHOzP8ED4krkrj///9PaBJS//////+wD/////+4PF4VAAADgElEQVR42q2YaXujIBCAaXfXcETBI5qrOZqYpEfa///vFtAqjKCmj/OlVeHNzDAMM6CZX1ZZtM3zQEueb6Ns1TMY+T5k0UvQkZcoewx0OjsoNet8Gg06rdUM6sLol+vTKNAyCgYlWg6DzrlHGUut/DwE2gYjZdsL2uTBaMk3flA2aJVlX+YGLWfRAxw9NJotXRpFwcMSuTR6DX4hr11Q5rdBie9jBkFZ4A1k50OH9ANaeH4x3N1jKXvOPAMWNsgdh0UpCMaJFIyJiPnP+09HZFagowvDL0QBasFSRCnNo+hr/vVtGHo0QA7DigvWFFyLhiWCB2iu5JsC45Bn5UtiUhoYJuxLg+afIAYUaNXlvMlZuCsKVHHmyBi9qkFruLLsHyYuDnZqRIN1BVp1AuSSODGadK989MecRKVKaCmXjEK7fBylUvGtOHakHmdLqRHM83s/R5P4J/oLfvtFmbYBHEb6QOrb9XLdA9JGgiLw7mJwfiKxCUsVACrYr6FtWyRB7yCeW47X44QksT3rfYY+gKdbhQhuNgcxpPp0sKfRDwRcVDQekn84ZaF+QVjIKqG7mgS8tEGRbexT0ioUpyqPaFAzKWU16AKSLlrbL0SrkGgXkSjfhpZGxE5Qa2Rv/NBY+13KmAEKr62PFInb+Q2AilahOE1vPDVAxA6n0nLSAtmW3WuQMizluOjR6M32NrJ9HTe+3qXhwQJVPgpiTEwXDoC0YXLvWqBq1R4CyVFUGoZ7NXoeBeJpKKQ/FOhA3D7q16hKIQpE9e+rQKICHxyrdgOghWPLEunq9l3agFqFMEmewPIvHMlIRRtzaERMjWBA2luE1luk3umNjxhIeI4tAjZtbGWhIk0DNf8Q1P+0IAE3LUgjO1MjXHJ+18vPpdigEqYRmNhEb8b2WSYTG0y1e/NMs3J23+K/d5M/HaES0ZsHJn94HPERIBlEQec46hyQcUKGFBLAsS/uI3vAuK6n6yO7U0SwQ/+hjXewZl15ypod6Ssj4EnUlDWOQouJxFMgqeDsDF/5S7/whh21lq4iC3f57y1G99fEriL1A4mpp9L2l8dhbJ/66uFWOAYeBwv2cH8xNRIlc/UR21EtBOPlm3h+FrfY10MsxjQ1tPfR3dR426y6w6Jj26zpGr/pWtHpmuOp2vUpLxCmu9KY8JJlumuf6S6iJrwam/Cy7hfXh/8ButmozrMqM0EAAAAASUVORK5CYII=", "mipmap-xhdpi/ic_launcher.png": "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAMAAADVRocKAAAAkFBMVEUQFyD+0QD6zAAAAAATGR4BCSKJdQ/8ACHZtAXHpgclJx21lwr/4gAQFh0QFyBMRhccIR42NRoTGRkQFyB2ZxJmWRQPFSAQFyDkuwOkiQwPFh/AnggsFSJzDSGAbRHHBiEPFx8QFx8QGCBCPBlcUhaXCSGbgg26ByEpCiJCCiJLEiJrECK3oAsAAAAAAAAAAABVtRT6AAAAMHRSTlP+//8A/f//////////Lov///8O2///Nrn//6z//////4Dcf/////////////8AAACiGKreAAAD80lEQVR42r1a6ZqjIBAERol4azTRXDOZY2ev93++5dAIagwQ2fqTL5pU0QdNC4IXBeUu3W+BNbb7dFeqjED+kqRPkN9E0uSOQJKClSBLDAJv9I63Bj0jeZsIlPuV6DuJfakKJNv16IXENpEFErAuP6dLBoFyuzY/t6G8CeyBE+x7gff1xy9seBcCO+AMOy5wcGMAM+HABBLgEAkVSF0ZwExIX0DpubTAK8EOOMUOpG4FUnAwsNdTP3VwAFf9Grx8YR5X/bHkHxVuyfFIIlxl4dquLKoIQRhDDvqBCM7sTJp1z2eEGKkEpkKqUNCezt+vXyd7/jqAnB1KECIIe1ThtOE4W9pQRBP2mwiEQdbzbza/rfgrQTQPegfl517g28KEkA0f3geCBLz2AhtzgYLEaImfChz9QeBkKvCBFofPBRrvq+d/NbUgfMjPFLKfvcDZ1P/kMT8Lgt9F+cs0AFH8mJ8ptP6vb+qfP6YOqrT4mUJU+BTGCQShngD9GTri6m9taEGky98PBJkV2Fqfv6uC8IdR/QzgpLYNBQmp6M0oDASyEb+OiyA2iIIaATpfMUdHhWVcuunCJrV+CqGRQMYS0ffYZQQDXwG+mVBr92PqHKDx8z0KUTuogCchB4NAZOchxigVp/7rjAVNrts/IFUg82cE6lEM+A+1Z7HCj30PfOYjAZ/E4xxDsNLKI0+ZZZSPsmXB2AI/gkidHazuacYYKzFmDmqmAoMF8vqphxYixUE+jsndGGA0zYZHIJJbCXMQhORuFg0ZgbQL3nH4Cyx8VphmBLp5IE1KKwHuoN67q1lAblOHOeiTRjMWQZY9PRcDXYFoKJB0CvCWvRVtGCFoKYv0pvKQpkIASCuuH7J+VJ0HxmlKa51sQR9McauQBabLv+FywwR6CANYSBcELppLTt/SUZsvXSQrXgRFSO8L6BY7b0ijDnEjsiiGci2atC8hMC1Gt3pGxIKDbgsOmBEgtms+70DHS+aMQKW/6pNxV9GMF/1LMBmEfus1JOpS3zIxoDXoiyaPBjONl3UOcWCT1tG0p5jrHTUa4MJIYJJIjwRibPqA0MYm/TUMclMBEyfRlCiAMQqk/Yyj35YqkyGDCOnxx9hmI4Q1YDo2UP7WdrOo1noUhxhYwgMfwSM30SHUANgrhFG8JIFov1E8uXNco3s7Rrwe4fzpnenwB5zZ8xIXogI8DTq+AjeTh1d2IcrAWsjrqBlZwPccVzxSAnlWtSRgg29IhA12Zq9mAcnz0DPZiL0abI57Nru8B/fb+84PKJwfsTg/JHJ/zOX8oM79UaPzw1L3x73uD6ydH7m7f2nA/WsP7l/c+A+vnrh/ecbN6z//AJAfMe/I7HfXAAAAAElFTkSuQmCC", "mipmap-xhdpi/ic_launcher_round.png": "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", "mipmap-xxhdpi/ic_launcher.png": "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", "mipmap-xxhdpi/ic_launcher_round.png": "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", "mipmap-xxxhdpi/ic_launcher.png": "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", "mipmap-xxxhdpi/ic_launcher_round.png": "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", "mipmap-mdpi/ic_launcher_foreground.png": "iVBORw0KGgoAAAANSUhEUgAAAGwAAABsCAMAAAC4uKf/AAAAkFBMVEWmjAvetwQUDydpYBP/0gAGFyAdDSFOFiGdCiIAGB+BbhDTBCJ2EiH/4wBVVQCZADMAAAD+0QD7zAD//wANFSACCiL7ACGHcw9PSBcVGx//vQAoKRz/0gAeIh41NBr/qQD/4gD/0wD/xwD+zgD/0gD/ywD/0wD/1AD/zgD/zgD9zQD/fwD/AADMqQb/0wApFiL4kNqbAAAAMHRSTlP8/xz+Sl3m/v6e//4HDQMFAP7+Av7+/v///wb/0f//BP+TEGq2LjBtj7HLAgH/EP95ZzasAAADe0lEQVR42u2ZaZOiMBCG8XaO3c2FR0AuERSv///vNgkgBF3IENxP6SosBSrPdOdNp9Njgf9oloEZmIEZmIEZmIEZmIEZmIH9wDAzioVRH78V5tMn9JtgYmScTNNjfDrFxzRNfom74uF4PBsPCPPZlYQuLC1gVzi9MdwF/JkRcicf44FgzAE/FSSEyot9QDdkuO/5fblaLRdkPAiMuTVlKAQRlIz/3OPZfSVs8XEZAIYBjXN/msbuBRlZ5rCvDteUYBQc3Jeo3LkrWRW2mIGxJgyDPYT/QPEHlv2AfejCaCuLPRltvwrYfaYZxna/BG0yz1nL+bceDINDO4tLdLfgvi3JTE/6GEduO0sEcmPP5/Z8prmoMTh1sYTj18nE8sFvLZgPpt2sYgUGR4B1YBd8k4KIECqXG6pbkbwOHTSrU4lITk5twTzpwc6ZLLvKtYZn+Z8StdOs9hlLZJa3cxyyFvl4Qpxdbs52U76w14BhcKyFjgFsQoj9KWAb/j032ytfyc4aMD+TcyAbeWuvK5id2wPGJHLuCTvz5FFPgaQB261zs2AVR9oThuuLjA9vTzy7gm2J86THsHXS2mH7ANWD6CCPSLBi567m9aQBC+UgjmADNqpLn7/l0v6wrBZEYk+g5BmbwFz6xIJqK60dFj9Ya5t46AlWSH8Y2KkqMwi5sqzhvZT+MLCsUiJZ86pUwAIoS//zOggsLEfxCNlw40vN2WxGsJB+IGVoJpAI94YdgwdsS6o5IiUMyWqEMO4tffrYYJBTzE4T1tx1dNZZUsKsIjE5jLVZr9FrGIKpBow2N8y6QF7BDr1h9YVWmGfXthj7KYztCaQL1ih30GJb2zy3ngxD8KixeV5wlDXLKKksaJYhBw1YTY8KhjqE31nw4EiWSKOUa8Cm4izcu0jF6q51V3KdMJ+6ajReo2I9mMIh5mH7LsdUjkx7JcdYpU/1+yCUpWOFILL1jPVhFwrCoLPMd6PWilH5TI39DhpCgRsBhS6WUrcAg7S1XQBDqsJS64NcmCbd4HUnhN9MgUIM1dtJFNDwtVNsd06AYudRuVHGW3Ll+GWq4lc8BUC16ajcAuTCvqWu7JkbJvzE+I7mpug4pmGc8Yly4zBNcHH3HW1bXGzEtyj6lX+j72rbFrwyU/ToSPdqtYvmt/kngoEZmIEZmIEZmIEZmIEZ2A/tL0gg9odfZPXBAAAAAElFTkSuQmCC", "mipmap-hdpi/ic_launcher_foreground.png": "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", "mipmap-xhdpi/ic_launcher_foreground.png": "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", "mipmap-xxhdpi/ic_launcher_foreground.png": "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", "mipmap-xxxhdpi/ic_launcher_foreground.png": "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"}'''

GRADLE_DEPS = """

dependencies {
    implementation "androidx.biometric:biometric:1.1.0"
    implementation "com.google.android.gms:play-services-auth:21.2.0"
}

android {
    lint {
        abortOnError false
        checkReleaseBuilds false
    }
}
"""

GRADLE_SIGNING = """

if (System.getenv("KS_FILE")) {
    android {
        signingConfigs {
            release {
                storeFile file(System.getenv("KS_FILE"))
                storePassword System.getenv("KS_PASS")
                keyAlias "ibra"
                keyPassword System.getenv("KS_PASS")
                storeType "pkcs12"
            }
        }
        buildTypes {
            release {
                signingConfig signingConfigs.release
            }
        }
    }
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

    # optional: cloud button in the top status bar (never fatal)
    s, n = re.subn(r'(<span id="db-status">[^<]*</span>)',
        lambda m: m.group(1) + '<button type="button" class="btn gold sm" id="btn-cloud-bar" style="min-width:0">☁ ربط Google</button>', s, count=1)
    if n != 1: warn("db-status bar not found - cloud shortcut button skipped")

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

    # unique, increasing version for every build (needed so updates install over old versions)
    run = os.environ.get("GITHUB_RUN_NUMBER", "1")
    run = run if run.isdigit() and int(run) > 0 else "1"
    t, n1 = re.subn(r"versionCode\s+\d+", "versionCode " + run, t, count=1)
    t, n2 = re.subn(r'versionName\s+"[^"]*"', 'versionName "1.' + run + '"', t, count=1)
    if n1 != 1 or n2 != 1: warn("versionCode/versionName not updated")

    if "androidx.biometric" not in t:
        t += GRADLE_DEPS
    if "KS_FILE" not in t:
        t += GRADLE_SIGNING
    open(g, "w", encoding="utf-8").write(t)

    # launcher icons (only if the template folders exist)
    res = os.path.join(root, "app", "src", "main", "res")
    icons = json.loads(ICONS_JSON)
    done = 0
    for rel, b64 in icons.items():
        folder = os.path.join(res, os.path.dirname(rel))
        if os.path.isdir(folder):
            open(os.path.join(res, rel), "wb").write(base64.b64decode(b64))
            done += 1
    bg = os.path.join(res, "values", "ic_launcher_background.xml")
    if os.path.isfile(bg):
        x = open(bg, encoding="utf-8").read()
        x2 = re.sub(r'(<color name="ic_launcher_background">)[^<]*(</color>)', r"\g<1>#101720\g<2>", x)
        open(bg, "w", encoding="utf-8").write(x2)
    print("native patched OK (version %s, icons %d/%d)" % (run, done, len(icons)))

if __name__ == "__main__":
    if len(sys.argv) != 3: die("usage: patch_app.py web|native PATH")
    if sys.argv[1] == "web": patch_web(sys.argv[2])
    elif sys.argv[1] == "native": patch_native(sys.argv[2])
    else: die("unknown mode")

/* Gesture-specific, readable front-view hand silhouettes. */
const HAND_STYLES={
  Hello:{symbol:'👋',cue:'Open fingers and wave'},
  'Thank You':{symbol:'✋',cue:'Open palm moves forward'},
  'Good Morning':{symbol:'👋',cue:'Open palm raised upward'},
  Yes:{symbol:'👍',cue:'Thumb up; four fingers closed',angles:{thumb:-72},fold:{index:.34,middle:.34,ring:.34,little:.34}},
  No:{symbol:'✌️',cue:'Index and middle raised; ring and little closed',angles:{index:-19,middle:15},fold:{ring:.34,little:.34}},
  Stop:{symbol:'🖐️',cue:'All five fingers open and flat'},
  'Come Here':{symbol:'☝️',cue:'Index finger bends inward to beckon',angles:{index:56},fold:{index:.58,middle:.4,ring:.4,little:.4}},
  'I Need Water':{symbol:'🤚',cue:'One-hand water sign: three fingers raised, thumb and little folded',angles:{thumb:-48,index:-10,middle:0,ring:10},fold:{thumb:.42,little:.42}},
  'I Need Food':{symbol:'🤏',cue:'One hand eating sign: fingertips folded into the palm',angles:{thumb:-34,index:0,middle:0,ring:0,little:0},fold:{thumb:.6,index:.52,middle:.52,ring:.52,little:.52}},
  'I Need Medicine':{symbol:'👌',cue:'Pinch: thumb and index touch',angles:{thumb:-76,index:62},fold:{thumb:.62,index:.62,middle:.82,ring:.82,little:.82}},
  'I Need Bathroom':{symbol:'✊',cue:'Closed hand; every finger folded',fold:{thumb:.42,index:.38,middle:.38,ring:.38,little:.4}},
  'Call My Parents':{symbol:'🤙',cue:'Phone sign: thumb and little finger open',angles:{thumb:-76,little:40},fold:{index:.34,middle:.34,ring:.34}},
  'Please Help Me':{symbol:'🆘',cue:'Help signal: open palm raised clearly',angles:{thumb:-34,index:0,middle:0,ring:0,little:0}},
  Emergency:{symbol:'✊',cue:'Tight fist; all fingers fully closed',fold:{thumb:.34,index:.3,middle:.3,ring:.3,little:.32}}
};

function applyPose(pose,gesture){
  const ids={thumb:'fingerThumb',index:'fingerIndex',middle:'fingerMiddle',ring:'fingerRing',little:'fingerLittle'};
  // These are the actual knuckle positions. Finger rectangles shrink upward from these points,
  // so a folded finger remains connected to the palm instead of floating beside it.
  const knuckles={thumb:[145,231],index:[160,192],middle:[204,192],ring:[248,192],little:[287,196]};
  const fingerRects={thumb:{base:268,height:112},index:{base:192,height:137},middle:{base:192,height:166},ring:{base:192,height:138},little:{base:196,height:108}};
  const style=HAND_STYLES[gesture]||{symbol:'✋',cue:'Hand gesture active'};
  const detail=POSE_DETAILS[gesture]||['Gesture pose','ACTIVE',0,0,0,'pose-hold'];
  Object.entries(pose).forEach(([finger,bend])=>{
    const [x,y]=knuckles[finger],base=finger==='thumb'?-34:0;
    const angle=style.angles?.[finger]??(base+bend*(finger==='thumb'?.16:.07));
    const fold=style.fold?.[finger]??1;
    const rect=fingerRects[finger],shape=document.querySelector('#'+ids[finger]).querySelector('rect');
    const height=rect.height*fold;
    shape.setAttribute('height',height);
    shape.setAttribute('y',rect.base-height);
    shape.nextElementSibling.style.opacity=fold<.55?'0':'.6';
    document.querySelector('#'+ids[finger]).setAttribute('transform','rotate('+angle+' '+x+' '+y+')');
  });
  document.querySelector('#glovePose').setAttribute('transform','translate('+detail[4]+' 0) rotate('+detail[2]+' 200 240) skewX('+detail[3]+')');
  document.querySelector('#smartGlove').className.baseVal='smart-glove '+detail[5]+(gesture==='Emergency'?' emergency':'');
  document.querySelector('#poseName').textContent=detail[0]+' · '+gesture;
  document.querySelector('#poseMotion').textContent=detail[1];
  document.querySelector('#gestureSymbol').textContent=style.symbol;
  document.querySelector('#poseCue').innerHTML='<i class="bi bi-hand-index-thumb"></i> '+style.cue;
}

// A fist is drawn as one continuous glove form, rather than four floating finger blocks.
const renderFingerPose=applyPose;
applyPose=(pose,gesture)=>{
  renderFingerPose(pose,gesture);
  const closed=['I Need Bathroom','Emergency'].includes(gesture);
  document.querySelector('#smartGlove').classList.toggle('glove-closed',closed);
  document.querySelector('#smartGlove').classList.toggle('glove-call',gesture==='Call My Parents');
};

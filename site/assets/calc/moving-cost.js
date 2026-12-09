// 톤수별 평균 포장이사 비용·사다리차 전국 평균: 전국이사정보센터 이사비용(2026년, 한국교통연구원 자료 기반). 단위 만 원.
// 원룸(1톤) 방식별 금액: 아정당·미소·숨고 공개 가격 평균(원룸 이사 비용 글, 2026-12-06 확인).
const PACK={'2.5':85,'5':110,'6':128,'7.5':160};
const ONE={pack:35.7,half:27.5,normal:11,van:4.5};
const KIND={pack:'포장이사',half:'반포장이사',normal:'일반이사',van:'용달(차량만)'};
const TON={'1':'원룸 1톤','2.5':'2.5톤','5':'5톤','6':'6톤','7.5':'7~7.5톤'};
const FLOOR=['','2~5층','6~10층','11~15층','16~20층','21~24층'];
const LAD={a:[[12,15],[15,18],[18,21],[22,30],[30,50]],b:[[18,20],[20,22],[22,25],[25,33],[33,53]],c:[[21,23],[23,25],[25,28],[28,35],[35,55]]};
function sync(){
  const one=C.radio('ton')==='1';
  document.querySelectorAll('#kindSeg input').forEach(el=>{
    if(el.value!=='pack'){el.disabled=!one;el.parentElement.style.opacity=one?'':'.4'}
    if(!one&&el.value==='pack')el.checked=true;
  });
  C.$('#kindHint').style.display=one?'none':'';
}
document.querySelectorAll('input[name="ton"]').forEach(el=>el.addEventListener('change',sync));
const rng=(a,b)=>a===b?C.won(a):`${C.won(a)} ~ ${C.won(b)}`;
C.onCalc(()=>{
  const ton=C.radio('ton'),one=ton==='1',kind=one?C.radio('kind'):'pack',day=C.radio('day')==='1';
  const base=(one?ONE[kind]:PACK[ton])*1e4;
  const cls=ton==='6'?'b':ton==='7.5'?'c':'a';
  const f=Number(C.$('#from').value),t=Number(C.$('#to').value);
  const lf=f?LAD[cls][f-1]:[0,0],lt=t?LAD[cls][t-1]:[0,0];
  const sLo=day?Math.round(base*.1):0,sHi=day?Math.round(base*.3):0;
  const lo=base+sLo+(lf[0]+lt[0])*1e4,hi=base+sHi+(lf[1]+lt[1])*1e4;
  const rows=[[`${KIND[kind]} 기본 (${TON[ton]} 평균)`,C.won(base)]];
  if(day)rows.push(['날짜 할증 (10~30%)',rng(sLo,sHi)]);
  if(f)rows.push([`출발지 사다리차 (${FLOOR[f]})`,rng(lf[0]*1e4,lf[1]*1e4)]);
  if(t)rows.push([`도착지 사다리차 (${FLOOR[t]})`,rng(lt[0]*1e4,lt[1]*1e4)]);
  rows.push(['합계',rng(lo,hi),'sum']);
  C.show('res',`<div class="big">예상 이사 비용<b>${rng(lo,hi)}</b></div>${C.rows(rows)}
  <p class="how">${one?'원룸(1톤) 금액은 아정당·미소·숨고가 공개한 가격의 평균입니다.':'기본 금액은 전국이사정보센터가 공개한 2026년 톤수별 평균 포장이사 비용입니다.'} 사다리차는 전국 평균 범위이고 부가세는 업체에 따라 따로 붙을 수 있습니다.</p>
  <p class="how">거리, 짐의 양, 에어컨·붙박이장 같은 추가 작업에 따라 실제 견적은 달라집니다. 세 곳 이상에서 방문 견적을 받아 비교해 보세요.</p>`);
});
C.$('#calcForm').addEventListener('reset',()=>setTimeout(sync,0));
sync();

const J=data.junyi,A=data.assist09,sets=[J,A],names=['Junyi','ASSIST09'],ink='#142f45',muted='#52687a',teal='#007e77',blue='#355ca5',gold='#c15c28',colors=[teal,blue],font='Microsoft YaHei';
const num=x=>x.toLocaleString('en-US'),pc=x=>(x*100).toFixed(1)+'%',bins=['1','2–4','5–9','10–19','20–49','50–99','100–199','200–499','500+'],acc=Array.from({length:10},(_,i)=>i*10+'');
const short=[['数一数','数线','用分数表示数量','整除直觉','数线上的加减','读钟表'],['求一个数的百分之几','分数加减','求百分率','分数、小数与百分数互化','两步以内方程','整数加减']];
const figs=[],W=1120,H=495;
function text(x,y,s,z=16,col=muted,b=400){return {type:'text',left:x,top:y,style:{text:s,fill:col,font:b+' '+z+'px "'+font+'"'}}}
const baseAxis={axisLine:{show:false},axisTick:{show:false},axisLabel:{color:muted,fontSize:15,margin:12},splitLine:{show:true,lineStyle:{color:'#e3eaf0'}}}
function cat(labels,rot=0){return {...baseAxis,type:'category',data:labels,splitLine:{show:false},axisLabel:{...baseAxis.axisLabel,interval:0,rotate:rot}}}
function val(max,percent=false){return {...baseAxis,type:'value',min:0,max,axisLabel:{...baseAxis.axisLabel,formatter:v=>percent?Math.round(v*100)+'%':num(v)}}}
function chart(title,desc,note,legend=[]){
 let no=figs.length+1,o={animation:false,backgroundColor:'#fff',textStyle:{fontFamily:font,color:ink},color:[teal,blue,gold],grid:[],xAxis:[],yAxis:[],series:[],tooltip:{confine:true,trigger:'item',renderMode:'richText'},graphic:[text(28,19,String(no).padStart(2,'0'),25,teal,700),text(82,16,title,26,ink,700),text(28,61,desc,17),text(28,456,note,16)]};
 if(legend.length)o.legend={right:25,top:18,data:legend,itemGap:18,textStyle:{color:ink,fontSize:16}};
 figs.push({o,title});return o
}
function panels(o,cb){
 sets.forEach((d,i)=>{
 let left=28+550*i;
 o.graphic.push(text(left,105,names[i],19,colors[i],700));
 let grid={left:left+60,top:147,width:438,height:247};o.grid.push(grid)
 let add=s=>o.series.push({xAxisIndex:i,yAxisIndex:i,...s})
 let [x,y]=cb(d,i,add,grid,left);o.xAxis.push({...x,gridIndex:i});o.yAxis.push({...y,gridIndex:i});
 })
}
function line(name,data,color,dashed=false){return {name,type:'line',data,symbol:dashed?'diamond':'circle',symbolSize:11,lineStyle:{width:3,type:dashed?'dashed':'solid'},itemStyle:{color},tooltip:{formatter:p=>name+'  '+pc(p.value)}}}
let o=chart('练习量集中在哪些学生身上？','横轴为每名学生累计作答次数，纵轴为各组所占比例。','图中按次数分组，组距不等。一次作答只计一次，多技能题不重复计数。',['学生占比','作答占比'])
panels(o,(d,i,add,g)=>{
 for(let [field,name,col] of [['students','学生占比',teal],['events','作答占比',blue]])add({type:'bar',name,itemStyle:{color:col,borderRadius:[3,3,0,0]},data:d.activity.map(r=>r[field]/d.summary[0][field]),tooltip:{formatter:p=>bins[p.dataIndex]+' 次   '+name+'  '+pc(p.value)+'  ('+num(d.activity[p.dataIndex][field])+')'}})
 return [cat(bins,32),val(.7,true)]
})
o=chart('个人正确率分布随记录长度而变','横轴为正确率区间下限（%），纵轴为对应群体内的学生占比。','各组左闭右开，最后一组含 100%。仅有一次作答的学生，个人正确率只能是 0% 或 100%。',['全部学生','至少 20 次'])
panels(o,(d,i,add,g)=>{
 for(let [field,name,col] of [['students','全部学生',teal],['eligible','至少 20 次',blue]])add({name,type:'bar',itemStyle:{color:col,borderRadius:[3,3,0,0]},data:d.accuracy.map(r=>r[field]/d.summary[0][field]),tooltip:{formatter:p=>name+'   '+p.name+'–'+(+p.name+10)+'%   '+pc(p.value)+'   '+num(d.accuracy[p.dataIndex][field])+' 人'}})
 return [cat(acc),val(.45,true)]
})
o=chart('相同练习量下，学生表现有多大差异？','横轴为作答次数，纵轴为个人正确率区间下限（%）。格内数字为该练习量组中的学生百分比。','每列合计约 100%。颜色越深占比越高，最高色阶为 50% 及以上。空格表示占比低于 0.5%。')
panels(o,(d,i,add,g)=>{
 g.height=260;g.top=138;let arr=d.density.map(r=>[r.b,r.a,100*r.students/d.activity[r.b].students,r.students])
 add({type:'heatmap',data:arr.map(v=>({value:v,label:{color:v[2]>29?'white':ink}})),itemStyle:{borderWidth:2,borderColor:'white'},label:{show:true,fontSize:15,formatter:p=>Math.round(p.value[2])||''},tooltip:{formatter:p=>bins[p.value[0]]+' 次   '+p.value[1]*10+'–'+(p.value[1]+1)*10+'%   '+num(p.value[3])+' 人  '+p.value[2].toFixed(2)+'%'}})
 return [cat(bins,32),cat(acc)]
})
o.visualMap={show:false,min:0,max:50,dimension:2,inRange:{color:['#eef6fa','#9fd8d4','#45aaa0','#126d79','#163c57']}}
o=chart('哪些知识点的首次作答最值得关注？','按首次答错人数排序，展示每套数据中人数最多的六项。条末依次为答错人数和错误率。','首次指日志内该生在该知识点的第一次作答。ASSIST09 的多技能题会分别进入相关技能统计。')
panels(o,(d,i,add,g,l)=>{
 g.left=l+(i?193:150);g.width=i?189:229;g.height=266;g.top=139
 add({type:'bar',barWidth:21,data:d.skills.slice(0,6).map(r=>r.errors),itemStyle:{color:colors[i],borderRadius:[0,5,5,0]},label:{show:true,position:'right',fontSize:15,color:ink,formatter:p=>num(p.value)+'  '+pc(d.skills[p.dataIndex].err)},tooltip:{formatter:p=>p.name+'   '+num(d.skills[p.dataIndex].students)+' 人首答'}})
 return [{...val(i?800:20000),interval:i?200:5000},{...cat(short[i]),inverse:true}]
})
o=chart('知识点覆盖人数与首答错误率','每个点代表一个知识点。横轴为首答人数（对数刻度），纵轴为首答错误率，橙色标出图 04 的六项。','完整展示有作答的 722 个 Junyi 节点和 123 个 ASSIST09 技能。样本很少时，错误率容易出现极端值。')
panels(o,(d,i,add,g)=>{
 for(let top of [false,true])add({type:'scatter',symbolSize:top?13:8,itemStyle:{opacity:top?.98:.48,color:top?gold:colors[i]},data:(top?d.skills.slice(0,6):d.skills.slice(6)).map(r=>[r.students,r.err,r.kc,r.errors]),tooltip:{formatter:p=>p.value[2]+'\n'+num(p.value[0])+' 人首答   '+num(p.value[3])+' 人答错   '+pc(p.value[1])}})
 return [{...val(),type:'log',min:1,max:i?10000:100000,axisLabel:{fontSize:14,color:muted,formatter:v=>v>=10000?v/10000+'万':num(v)}},val(1,true)]
})
o=chart('同一知识点前五次作答的正确率','横轴为作答序次，纵轴为正确率。实线仅统计至少练习五次的学生与知识点组合。','虚线随练习次数增加而更换样本。固定样本减少了人员构成变化的影响，仍无法排除题目难度和练习安排差异。',['固定样本','当次全部'])
panels(o,(d,i,add,g,l)=>{
 let t=d.practice
 o.graphic.push(text(l+133,106,'固定样本  '+num(t[0].fixed)+' 组',16))
 add(line('当次全部',t.map(r=>r.rate),gold,true))
 let s=line('固定样本',t.map(r=>r.fixed_rate),teal)
 s.label={show:true,position:'bottom',color:ink,fontSize:15,formatter:p=>pc(p.value)};if(!i)s.label.position='top';add(s)
 return [cat(['第 1 次','第 2 次','第 3 次','第 4 次','第 5 次']),{...val(1,true),min:.4,interval:.1}]
})
o=chart('练习记录充足的学生如何分布？','仅纳入至少作答 20 次的学生。按各自样本的练习量和个人正确率中位数划分，等于中位数归入较高组。','横轴为各组人数占入选学生的比例。橙色组适合优先排查重复错误，分组只反映观察期内的表现。')
panels(o,(d,i,add,g,l)=>{
 let m=d.summary[0];g.left=l+137;g.width=310
 o.graphic.push(text(l+130,107,'分界值  '+m.ncut+' 次  /  '+pc(m.acut),16))
 add({type:'bar',barWidth:28,data:d.groups.map((r,j)=>({value:r.students/m.eligible,itemStyle:{color:j===1?gold:colors[i],borderRadius:[0,4,4,0]}})),label:{show:true,position:'right',fontSize:16,color:ink,formatter:p=>num(d.groups[p.dataIndex].students)+' 人'},tooltip:{formatter:p=>p.name+'  '+pc(p.value)}})
 return [val(.35,true),{...cat(['量高 · 正确率高','量高 · 正确率低','量低 · 正确率高','量低 · 正确率低']),inverse:true}]
})
o=chart('从约分到分数运算的先修关系','Junyi 原始练习目录中的 8 个节点与 8 条直接关系。箭头指向后续知识点。','节点下方为首答错误率。仅展示选定节点之间的直接关系，未列出全部前置要求。')
const nodes=[['greatest_common_divisor','最大公因数',0,130],['equivalent_fractions_2','等值分数 2',0,260],['adding_fractions_with_common_denominators','同分母加法',0,0],['simplifying_fractions','约分',250,130],['adding_fractions','分数加法',485,0],['multiplying_fractions_0.5','分数乘法入门',485,260],['multiplying_fractions','分数乘法',714,260],['dividing_fractions','分数除法',930,260]]
const pos=Object.fromEntries(nodes.map(([k,n,x,y])=>[k,[95+x,151+y]]))
for(const {src,dst} of J.network){
 let [x,y]=pos[src],[u,v]=pos[dst],t=Math.atan2(v-y,u-x),dx=Math.cos(t),dy=Math.sin(t),r=Math.min(76/dx,36/Math.abs(dy)),ex=u-r*dx,ey=v-r*dy
 o.graphic.push({type:'line',shape:{x1:x,y1:y,x2:ex,y2:ey},style:{stroke:'#547c90',lineWidth:3}},{type:'polygon',shape:{points:[[ex,ey],[ex-16*dx+7*dy,ey-16*dy-7*dx],[ex-16*dx-7*dy,ey-16*dy+7*dx]]},style:{fill:'#547c90'}})
}
nodes.forEach(([k,n],i)=>{
 let [x,y]=pos[k],r=J.skills.find(r=>r.kc===k)
 o.graphic.push({type:'rect',shape:{x:x-74,y:y-34,width:148,height:68,r:13},style:{fill:i===3?gold:i<3?blue:teal},tooltip:{formatter:k+'   '+num(r.students)+' 人首答'}},{type:'text',silent:true,style:{x,y,text:n+'\n'+pc(r.err),lineHeight:24,align:'center',verticalAlign:'middle',font:'17px Microsoft YaHei',fill:'white'}})
})
o=chart('约分首答表现与后续首答正确率','按学生第一次接触目标练习之前的约分记录分组。纵轴为目标首答正确率，括号内为人数。','没有更早记录可能源于日志覆盖有限。同一学生可以出现在两个目标中，每个目标内只统计一次。')
panels(o,(d,i,add,g,l)=>{
 o.graphic.pop();o.graphic.push(text(l,104,['分数加法','分数乘法入门'][i],19,ink,700))
 let t=J.prior.slice(i*3,i*3+3)
 add({type:'bar',barWidth:76,data:t.map((r,j)=>({value:r.acc,itemStyle:{color:['#869da9',gold,teal][j],borderRadius:[6,6,0,0]}})),label:{show:true,position:'top',fontSize:18,color:ink,formatter:p=>pc(p.value)},tooltip:{formatter:p=>num(t[p.dataIndex].hits)+' / '+num(t[p.dataIndex].students)}})
 return [cat(t.map((r,j)=>['无更早记录','约分首答错','约分首答对'][j]+'\n('+num(r.students)+')')),val(1,true)]
})
const charts=[]
figs.forEach(({o,title},i)=>{
 let box=document.createElement('section');box.id='f'+(i+1);document.querySelector('main').append(box)
 const c=echarts.init(box,null,{renderer:'svg',width:W,height:H});c.setOption(o);charts.push(c)
 let a=document.createElement('a');a.href='#'+box.id;a.innerText=String(i+1).padStart(2,'0')+' '+['练习量','正确率','分布热图','错题重点','覆盖与难度','练习曲线','学习分组','先修图','前置表现'][i];document.querySelector('nav').append(a)
})
window.charts=charts

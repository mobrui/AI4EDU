const fs=require('fs'), {chromium}=require('playwright-core')
process.chdir(__dirname)
function csv(p){const [head,...rows]=fs.readFileSync(p,'utf8').replace(/^\uFEFF/,'').trim().split(/\r?\n/).map(r=>r.split(','));return rows.map(row=>Object.fromEntries(row.map((v,i)=>[head[i],v])))}
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-gpu']})
 try{
 const p=await b.newPage({viewport:{width:1120,height:365},deviceScaleFactor:2})
 await p.setContent('<body style="margin:0"><div style="height:365px"></div></body>')
 await p.addScriptTag({path:require.resolve('echarts/dist/echarts.min.js')})
 const m=csv('tables/model_metrics.csv').filter(r=>r.group==='all')
 const e=['junyi','assist09'].map(ds=>csv('../improve/long_runs/05/'+ds+'/epochs.csv'))
 for(let mode=0;mode<=1;mode++){
 await p.evaluate(({m,e,mode})=>{
 const c=echarts.init(document.querySelector('div'),null,{renderer:'svg'})
 const series=[],xAxis=[],yAxis=[],title=[]
 for(let j=0;j<2;j++){
 const name=mode?['Junyi','ASSIST09'][j]:['答题预测准确率','实际错答中被识别的比例'][j]
 title.push({text:name,top:4,left:15+j*562,textStyle:{fontSize:24,color:'#16384b'}})
 xAxis.push({gridIndex:j,type:'category',data:mode?e[j].map(r=>r.epoch):['Junyi','ASSIST09'],boundaryGap:!mode,axisLabel:{interval:mode?19:0,fontSize:18,color:'#24435b',margin:14},axisTick:{show:false},axisLine:{lineStyle:{color:'#b2c4cc'}}})
 yAxis.push({gridIndex:j,type:'value',min:mode?[0.10,0.06][j]:0,max:mode?[0.15,0.11][j]:[100,40][j],interval:mode?.01:[20,10][j],axisLabel:{fontSize:17,formatter:mode?v=>v.toFixed(2):'{value}%',color:'#24435b'},splitLine:{lineStyle:{color:'#dce7ee'}}})
 if(mode){
 const best=e[j].reduce((a,b)=>+a.score>+b.score?a:b)
 series.push({type:'line',xAxisIndex:j,yAxisIndex:j,data:e[j].map(x=>+x.score),showSymbol:false,lineStyle:{width:3},markPoint:{symbol:'circle',symbolSize:13,itemStyle:{color:'#b94e1b'},label:{position:'top',fontSize:18,fontWeight:'bold',formatter:'第 '+best.epoch+' 轮',color:'#a74618'},data:[{type:'max'}]}})
 }else for(let z=0;z<2;z++)series.push({type:'bar',name:['技能频率','DKT'][z],barWidth:68,xAxisIndex:j,yAxisIndex:j,data:[0,2].map(k=>100*+m[k+z][j?'error_recall':'accuracy']),label:{show:true,position:'top',fontWeight:'bold',fontSize:19,color:'#14384b',formatter:r=>r.value.toFixed(2)+'%'}})
 }
 c.setOption({animation:false,textStyle:{fontFamily:'Microsoft YaHei'},title,legend:mode?undefined:{top:5,right:18,textStyle:{fontSize:18}},grid:[{left:75,width:445,top:72,bottom:53},{left:637,width:445,top:72,bottom:53}],color:['#31599b','#007f75'],series,xAxis,yAxis})
 },{m,e,mode})
 await p.screenshot({path:'figures/'+(10+mode)+'.png'});await p.evaluate(()=>echarts.dispose(document.querySelector('div')))
 }
 }finally{await b.close()}
})()

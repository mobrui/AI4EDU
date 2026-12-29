const fs=require('fs'),{chromium}=require('playwright-core')
process.chdir(__dirname)
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-gpu']})
 try{
 const p=await b.newPage({viewport:{width:1120,height:380},deviceScaleFactor:2})
 await p.setContent('<body style="margin:0"><main></main><nav></nav></body>')
 await p.addScriptTag({path:require.resolve('echarts/dist/echarts.min.js')})
 const src=fs.readFileSync('charts.js','utf8').split('const charts=[]')[0]
 await p.addScriptTag({content:'const data='+fs.readFileSync('stats.json','utf8')+';'+src+';window.plots=figs'})
 for(let i of [1,6,7,9]){
 await p.evaluate(i=>{
 let o=plots[i-1].o
 o.graphic=o.graphic.slice(4)
 for(let el of o.graphic){el.top-=i===6 || i===1?47:90;el.style.font=el.style.font.replace('16px','18px').replace('19px','22px')}
 if(o.legend){delete o.legend.right;o.legend.left='center';o.legend.top=0;o.legend.textStyle.fontSize=19}
 for(let g of o.grid){g.top=i===6||i===1?106:62;g.height=i===6||i===1?211:251}
 for(let a of [...o.xAxis,...o.yAxis])a.axisLabel.fontSize=i===7?16:17
 for(let s of o.series)if(s.label)s.label.fontSize=18
 const box=document.querySelector('main')
 echarts.dispose(box)
 echarts.init(box,null,{renderer:'svg',width:1120,height:380}).setOption(o)
 },i)
 await p.screenshot({path:'figures/report'+i+'.png'})
 }
 }finally{await b.close()}
})()

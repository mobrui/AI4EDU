const fs=require('fs'),{chromium}=require('playwright-core')
process.chdir(__dirname)
const read=x=>fs.readFileSync(x,'utf8')
fs.writeFileSync('eda.html',`<!doctype html><html lang="zh"><meta charset=utf-8><meta name="viewport" content="width=1160"><title>数学练习中的学习行为</title>
<style>body{background:#edf2f5;color:#142f45;font:16px "Microsoft YaHei";margin:0 auto;width:1120px}header{padding:44px 0 12px}strong{color:#007e77;letter-spacing:2px}h1{font-size:36px;margin:12px 0}p{color:#52687a}nav{background:#edf2f5;position:sticky;top:0;padding:18px 0;z-index:20;display:flex;justify-content:space-between}a{color:#095f62;text-decoration:none;font-weight:bold}a:hover{color:#bf5023}section{background:white;margin:0 0 22px;box-shadow:0 6px 20px #19364b0b;scroll-margin:62px;border-radius:12px}svg{border-radius:10px}@media print{nav{display:none}section{break-inside:avoid}}</style>
<header><strong>教育数据挖掘　 /　 JUNYI　 +　 ASSIST09</strong><h1>数学练习中的学习行为</h1><p>25,924,553 次 Junyi 作答与 283,105 次 ASSIST09 作答　　悬停查看数据，点击图例切换系列。</p></header><nav></nav><main></main>
<script>${read('node_modules/echarts/dist/echarts.min.js')}</script><script>const data=${read('stats.json')};${read('charts.js')}</script></html>`)
;(async()=>{
 let b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-gpu']})
 try{
 let p=await b.newPage({viewport:{width:1200,height:860},deviceScaleFactor:2})
 p.on('pageerror',e=>console.log(e));await p.goto(require('url').pathToFileURL(process.cwd()+'/eda.html').href)
 await p.addStyleTag({content:'nav{position:static}section,svg{border-radius:0}'})
 if(await p.locator('section').count()!=9)throw Error('chart count')
 for(let i=1;i<=9;i++){
 const el=p.locator('#f'+i)
 await el.screenshot({path:'figures/0'+i+'.png'})
 fs.writeFileSync('figures/0'+i+'.svg',await el.locator('svg').evaluate(svg=>new XMLSerializer().serializeToString(svg)))
 }
 }finally{await b.close()}
})()


const {chromium}=require("../analysis/node_modules/playwright-core");
(async()=>{let b=await chromium.launch({executablePath:"C:/Program Files/Google/Chrome/Application/chrome.exe"});try{
let p=await b.newPage({viewport:{width:1366,height:820}});p.setDefaultTimeout(4200);p.on("pageerror",console.error);
await p.goto("http://127.0.0.1:8731");const click=t=>p.getByText(t,{exact:true}).first().click()
await click("知识图谱");
async function check(n){for(let t of ["先修关系","相似关系","全部关系"]){await click(t);await p.waitForTimeout(550);let g=p.locator(".graph");console.log(n,t,await g.locator("svg text").allTextContents());if(!await g.locator("svg text").count()) throw Error("empty");if(n=="avg")await g.screenshot({path:n+t+".png"})}}
await check("assist"); await p.locator(".graph .picker button.input").click();await p.locator(".menu button").filter({hasText:"平均数"}).first().click();await check("avg");await p.getByLabel("数据集").selectOption("junyi");await p.waitForTimeout(800);if(!await p.locator(".graph").count())await click("知识图谱");await check("junyi")
}finally{await b.close()}})()

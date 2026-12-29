const { chromium } = require("../analysis/node_modules/playwright-core");
const assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
    args: ["--disable-gpu"],
  });
  try {
    let p = await b.newPage({ viewport: { width: 1366, height: 768 } }),
      errors = [];
    p.setDefaultTimeout(18000);
    await p.route("**/*", route => {
      const url = new URL(route.request().url());
      if (url.host !== "127.0.0.1:8731" || url.searchParams.has("refresh")) {
        errors.push("意外网络请求 " + url.pathname);
        return route.abort();
      }
      return route.continue();
    });
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("console", (m) => {
      if (["error", "warning"].includes(m.type()))
        console.log(m.text().slice(0, 190));
    });
    const click = (t) => p.getByText(t, { exact: true }).last().click(),
      wait = (t) => p.getByText(t, { exact: false }).first().waitFor(),
      pic = async (n) => {
        await p.waitForTimeout(550);
        await p.screenshot({ path: n + ".png", fullPage: true });
        if (errors.length) throw Error(errors);
      };
    await p.goto("http://127.0.0.1:8731");
    await wait("生成学习路径");
    await pic("home");
    await click("生成学习路径");
    await wait("本机实时推理");
    assert.deepEqual(await p.locator(".filters .tabs button").allTextContents(),["5 步","10 步"]);
    await pic("path");
    await click("DeepSeek 解读");
    await wait("本地缓存");
    await p.locator(".demos button").nth(1).click();
    await wait("第六步实验回放");
    assert.deepEqual(await p.locator(".steps strong").allTextContents(),["求变量","求变量","求变量","代数求解","两步以内方程"]);
    await click("DeepSeek 解读");
    await wait("本地缓存");
    await pic("case");
    await click("查看图谱");
    await pic("graph");
    await click("先修关系");
    await click("复位");
    await click("模拟学习");
    await click("自动播放");
    await p.waitForTimeout(1560);
    await click("暂停");
    await click("下一步");
    await click("人工反馈");
    await click("答错");
    await wait("人工反馈答错");
    await pic("manual");
    await click("应用反馈并重新推荐");
    await wait("已追加 1 次人工反馈");
    await click("恢复原始目标并回放实验");
    await wait("第六步实验回放");
    await click("模拟学习");
    await click("对比路径");
    await wait("平均题目错误率");
    await click("数据分析");
    await click("模型实验");
    assert.equal(await p.locator("main tbody tr").count(),2);
    await pic("stats");
    await click("学生画像");
    await wait("历史作答记录");
    await p.getByLabel("数据集").selectOption("junyi");
    await wait("认识钟表（半小时）");
    await click("生成学习路径");
    await wait("本机实时推理");
    await p.locator(".picker .input").click();
    await p.getByPlaceholder("搜索知识点或编号").fill("192");
    await p.getByPlaceholder("搜索知识点或编号").press("Enter");
    await click("10 步");
    await click("生成路径");
    await wait("10 步学习路径");
    await click("DeepSeek 解读");
    await wait("暂无本地解读");
    assert.equal(await p.locator(".steps button").count(),10);
    await p.setViewportSize({ width: 390, height: 844 });
    await pic("phone");
    await p.locator(".nav").first().click();
    await pic("mobile");
    await p.setViewportSize({width:1366,height:768});
    await click("重置演示");
    await wait("两步以内方程");
    assert.equal(await p.getByLabel("学生").inputValue(),"32");
    assert.equal(await p.getByLabel("数据集").inputValue(),"assist09");
    assert.deepEqual(errors,[]);
    console.log("UI PASS", errors);
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exit(1);
});

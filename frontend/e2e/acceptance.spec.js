const {test, expect} = require("@playwright/test");
const {AxeBuilder} = require("@axe-core/playwright");

async function login(page, admin=false) {
  await page.goto("/login");
  await page.getByLabel("E-mail").fill(admin ? "admin@itucompass.dev" : "can@demo.itucompass.dev");
  await page.getByLabel("Password").fill(admin ? process.env.ADMIN_PASSWORD : "Demo12345");
  await page.keyboard.press(page.context().browser().browserType().name() === "webkit" && process.platform === "darwin" ? "Alt+Tab" : "Tab");
  await expect(page.getByRole("button",{name:"Log in"})).toBeFocused();
  await page.keyboard.press("Enter");
  await page.waitForURL(admin ? "**/admin" : "**/dashboard");
}

for (const width of [375,768,1440]) test("student flow "+width, async ({page})=>{
  await page.setViewportSize({width,height:900});
  await login(page);
  for (const route of ["dashboard","profile","graduation","supervisors","assistant","planner"]) {
    await page.goto("/"+route);
    await page.waitForLoadState("networkidle");
    await expect(page.locator("nav")).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if(route==="supervisors"){
      await page.getByLabel("Research topic").fill("robotics");
      await page.getByText("Search",{exact:true}).click();
      await expect(page.getByText(/Sanem/)).toBeVisible();
      await page.getByLabel("Department").selectOption("YAP");
    }
    if(route==="assistant"){
      await page.getByLabel("Academic question").fill("Toplam zorunlu staj süresi en az kaç iş günüdür?");
      await page.getByText("Send",{exact:true}).click();
      await expect(page.locator('.citations a').first()).toHaveAttribute("href",/#page=3$/);
    }
    if(route==="planner"){
      await page.getByLabel("Check course").selectOption("ISE 304");
      await expect(page.getByText("Eligible",{exact:true})).toBeVisible();
      await page.getByRole("checkbox",{name:"ISE 304"}).check();
      await page.getByText("Save plan",{exact:true}).click();
      await expect(page.getByText("Saved to your dashboard.")).toBeVisible();
    }
  }
  await page.goto("/dashboard");
  await page.getByText("Plan: ISE 304",{exact:true}).first().click();
  await expect(page.getByRole("checkbox",{name:"ISE 304"})).toBeChecked();
  await page.getByLabel("Course code").selectOption("ISE 304");
  await page.getByText("Run scenario",{exact:true}).click();
  await page.getByText("Save scenario",{exact:true}).click();
  await expect(page.getByText("Saved to your dashboard.")).toBeVisible();
  await page.goto("/dashboard");
  await page.getByText("What-if: ISE 304 PASS",{exact:true}).first().click();
  await expect(page.getByLabel("Course code")).toHaveValue("ISE 304");
  await expect(page.getByText(/Newly eligible:.*ISE 401/)).toBeVisible();
});

test("accessibility",async ({page,browserName})=>{
  test.skip(browserName!=="chromium");
  await login(page);
  for(const route of ["dashboard","profile","assistant","planner","graduation","supervisors","login","register","admin"]){
    if(route==="admin") await login(page,true);
    await page.goto("/"+route);
    await page.waitForLoadState("networkidle");
    const {violations}=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
    expect.soft(violations.map(v=>[v.id,v.nodes.map(n=>n.target)]),route).toEqual([]);
  }
});

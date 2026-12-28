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
    for (const tab of route === "admin" ? ["Documents","Curricula","Faculty profiles","Academic events"] : [null]) {
      if(tab) await page.getByRole("button",{name:tab,exact:true}).click();
      await page.setViewportSize({width:375,height:812});
      await page.waitForLoadState("networkidle");
      expect.soft(await page.evaluate(()=>document.documentElement.scrollWidth),tab || route).toBeLessThanOrEqual(375);
      const {violations}=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
    expect.soft(violations.map(v=>[v.id,v.nodes.map(n=>n.target)]),tab || route).toEqual([]);
    }
  }
});

test("SBL partner plan and alternative sequence",async ({page,browserName})=>{
  await page.setViewportSize({width:375,height:812});
  await page.goto("/register");
  await page.getByLabel("Display name").fill("Partner plan test");
  await page.getByLabel("E-mail").fill("plan-"+browserName+Date.now()+"@example.org");
  await page.getByLabel("Password").fill("TestPass123");
  await page.getByRole("button",{name:"Register"}).click();
  await page.waitForURL("**/profile");
  const option=page.locator("option").filter({hasText:"(SBL)"});
  await page.getByLabel("Department").selectOption(await option.getAttribute("value"));
  await page.getByLabel("Entry year").selectOption("2024");
  await page.getByLabel("Class level").selectOption("2");
  await page.getByRole("button",{name:"Save profile"}).click();
  await expect(page.locator(".success").first()).toBeVisible();
  await page.goto("/graduation");
  await page.getByText(/Suggested sequence/).click();
  await page.getByText(/Alternative sequence/).click();
  await expect(page.getByText(/HWS 215/)).toBeVisible();
  await expect(page.getByText(/0 of 62 credits/)).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});
